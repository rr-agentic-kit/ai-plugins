#!/usr/bin/env python3
"""Deterministic JSON probe helper for rr-builder orchestration.

Subcommands:
  cursor           Resolve active task, granularity, and next stage from task files.
  closed-branches  List refs with passing task-validate reports and left-out ancestry.
  stacked-base     Resolve Ship.base prior_open_pr candidate chain from open PRs.

Stdlib-only (Python 3.10+). Emits compact JSON to stdout.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import Any

_TASK_FILE_RE = re.compile(r"^(\d{4})\.md$")
_STEP_SIDECAR_RE = re.compile(
    r"^(\d{4})-(\d+)\.(plan|refactor|review|validate|pr-validate)\.md$"
)
_TASK_VALIDATE_PASS_RE = re.compile(r"^task-validate:\s*PASS\s*$", re.MULTILINE)
_PR_VALIDATE_PASS_RE = re.compile(r"^pr-validate:\s*PASS\s*$", re.MULTILINE)
_DEP_ID_RE = re.compile(r"\b(\d{4})\b")


def _parse_scalar(raw: str) -> Any:
    val = raw.strip()
    if val == "" or val in ("null", "None", "~"):
        return None
    if val == "true":
        return True
    if val == "false":
        return False
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(item) for item in inner.split(",")]
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    return val


def parse_frontmatter(path: Path) -> dict[str, Any]:
    """Parse flat YAML frontmatter delimited by --- lines without external deps."""
    if not path.is_file():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fm: dict[str, Any] = {}
    i = 1
    while i < len(lines):
        line = lines[i]
        if line.strip() == "---":
            break
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if ":" in line and not line.startswith(" "):
            key, rest = line.split(":", 1)
            key = key.strip()
            rest = rest.strip()
            if rest == "":
                items: list[Any] = []
                j = i + 1
                while j < len(lines) and lines[j].startswith("  - "):
                    items.append(_parse_scalar(lines[j][4:]))
                    j += 1
                if items:
                    fm[key] = items
                    i = j
                    continue
                fm[key] = None
            else:
                fm[key] = _parse_scalar(rest)
        i += 1
    return fm


def _is_task_closed(slice_dir: Path, task_id: str, fm: dict[str, Any]) -> bool:
    if str(fm.get("status", "")).lower() == "done":
        return True
    report = slice_dir / f"{task_id}.task-validate.md"
    if report.is_file():
        return bool(_TASK_VALIDATE_PASS_RE.search(report.read_text(encoding="utf-8")))
    return False


def _has_pr_validate_pass(slice_dir: Path, task_id: str) -> bool:
    report = slice_dir / f"{task_id}.pr-validate.md"
    if not report.is_file():
        return False
    return bool(_PR_VALIDATE_PASS_RE.search(report.read_text(encoding="utf-8")))


def _depends_on(fm: dict[str, Any]) -> list[str]:
    raw = fm.get("depends_on")
    if not raw:
        return []
    if isinstance(raw, list):
        return [str(x).zfill(4) for x in raw if str(x).strip()]
    return [m.zfill(4) for m in _DEP_ID_RE.findall(str(raw))]


def _count_build_units(slice_dir: Path, task_id: str) -> int | None:
    plan_path = slice_dir / f"{task_id}.plan.md"
    if not plan_path.is_file():
        return None
    text = plan_path.read_text(encoding="utf-8")
    in_section = False
    count = 0
    for line in text.splitlines():
        stripped = line.strip()
        if re.match(r"^##\s+Build units\b", stripped, re.IGNORECASE):
            in_section = True
            continue
        if in_section and stripped.startswith("## "):
            break
        if in_section and re.match(r"^(###\s+|-\s+\*\*Unit\b|\d+\.\s+)", stripped):
            count += 1
    return count if count > 0 else None


def _detect_granularity(
    slice_dir: Path, task_id: str, fm: dict[str, Any], override: str
) -> str:
    if override in ("task", "step"):
        return override
    declared = str(fm.get("pipeline_granularity", "")).lower()
    if declared in ("task", "step"):
        return declared
    for entry in slice_dir.iterdir():
        m = _STEP_SIDECAR_RE.match(entry.name)
        if m and m.group(1) == task_id:
            return "step"
    return "task"


def _next_stage_task(slice_dir: Path, task_id: str, fm: dict[str, Any]) -> str:
    if fm.get("task_plan_done") is not True:
        return "plan"
    unit_count = _count_build_units(slice_dir, task_id)
    unit_idx = fm.get("build_unit_index")
    if unit_idx is None:
        unit_idx = 0
    if unit_count is not None and isinstance(unit_idx, int) and unit_idx < unit_count:
        return "build"
    if fm.get("task_refactor_done") is not True:
        return "refactor"
    if fm.get("task_review_done") is not True:
        return "review"
    if not _is_task_closed(slice_dir, task_id, fm):
        return "task_validate"
    if fm.get("task_pr_validate_done") is not True and not _has_pr_validate_pass(
        slice_dir, task_id
    ):
        return "pr_validate"
    return "task_done"


def _next_stage_step(fm: dict[str, Any]) -> str:
    stage = str(fm.get("builder_stage", "") or "")
    if stage == "task_validate":
        return "task_validate"
    if stage == "pr_validate" and fm.get("step_pr_validate_done") is not True:
        return "pr_validate"
    if fm.get("step_plan_done") is not True:
        return "plan"
    if fm.get("step_build_done") is not True:
        return "build"
    if fm.get("step_refactor_done") is not True:
        return "refactor"
    if fm.get("step_review_done") is not True:
        return "review"
    return "step_validate"


def probe_cursor(
    slice_dir: Path,
    *,
    requested_task: str | None = None,
    granularity_override: str = "auto",
) -> dict[str, Any]:
    if not slice_dir.is_dir():
        raise FileNotFoundError(f"slice_dir not found: {slice_dir}")

    task_files: dict[str, Path] = {}
    for entry in sorted(slice_dir.iterdir()):
        m = _TASK_FILE_RE.match(entry.name)
        if m:
            task_files[m.group(1)] = entry

    summary_fm = parse_frontmatter(slice_dir / "task-summary.md")
    closed: list[str] = []
    open_tasks: list[str] = []
    fms: dict[str, dict[str, Any]] = {}

    for tid, path in task_files.items():
        fm = parse_frontmatter(path)
        fms[tid] = fm
        if _is_task_closed(slice_dir, tid, fm):
            closed.append(tid)
        else:
            open_tasks.append(tid)

    closed_set = set(closed)

    if requested_task is not None:
        tid = requested_task.zfill(4)
        if tid not in task_files:
            return {
                "error": f"unknown task id: {tid}",
                "closed_tasks": closed,
                "open_tasks": open_tasks,
            }
        fm = fms[tid]
        unmet = [d for d in _depends_on(fm) if d not in closed_set]
        if tid in closed_set:
            return {
                "active_task": tid,
                "granularity": _detect_granularity(
                    slice_dir, tid, fm, granularity_override
                ),
                "next_stage": "already_closed",
                "closed_tasks": closed,
                "open_tasks": open_tasks,
                "unmet_dependencies": [],
                "summary_builder_stage": summary_fm.get("builder_stage"),
            }
        if unmet:
            return {
                "active_task": tid,
                "granularity": _detect_granularity(
                    slice_dir, tid, fm, granularity_override
                ),
                "next_stage": "blocked_dependency",
                "closed_tasks": closed,
                "open_tasks": open_tasks,
                "unmet_dependencies": unmet,
                "summary_builder_stage": summary_fm.get("builder_stage"),
            }
        active_id = tid
    else:
        active_id = None
        for tid in open_tasks:
            unmet = [d for d in _depends_on(fms[tid]) if d not in closed_set]
            if not unmet:
                active_id = tid
                break

    if active_id is None:
        if open_tasks:
            return {
                "active_task": None,
                "granularity": None,
                "next_stage": "blocked_dependency",
                "closed_tasks": closed,
                "open_tasks": open_tasks,
                "unmet_dependencies": sorted(
                    {
                        d
                        for tid in open_tasks
                        for d in _depends_on(fms[tid])
                        if d not in closed_set
                    }
                ),
                "summary_builder_stage": summary_fm.get("builder_stage"),
            }
        summary_stage = str(summary_fm.get("builder_stage", "") or "")
        return {
            "active_task": None,
            "granularity": None,
            "next_stage": (
                "delivered" if summary_stage == "delivered" else "slice_validate"
            ),
            "closed_tasks": closed,
            "open_tasks": open_tasks,
            "unmet_dependencies": [],
            "summary_builder_stage": summary_fm.get("builder_stage"),
        }

    fm = fms[active_id]
    gran = _detect_granularity(slice_dir, active_id, fm, granularity_override)
    next_stage = (
        _next_stage_task(slice_dir, active_id, fm)
        if gran == "task"
        else _next_stage_step(fm)
    )
    cursor_keys = (
        "builder_stage",
        "pipeline_granularity",
        "step_index",
        "build_unit_index",
        "task_plan_done",
        "task_build_base_sha",
        "task_refactor_done",
        "task_review_done",
        "task_ship_done",
        "task_pr_validate_done",
        "step_plan_done",
        "step_build_done",
        "step_build_base_sha",
        "step_refactor_done",
        "step_review_done",
        "step_ship_done",
        "step_pr_validate_done",
    )
    return {
        "active_task": active_id,
        "granularity": gran,
        "next_stage": next_stage,
        "cursor_fields": {k: fm[k] for k in cursor_keys if k in fm},
        "closed_tasks": closed,
        "open_tasks": open_tasks,
        "unmet_dependencies": [],
        "summary_builder_stage": summary_fm.get("builder_stage"),
    }


def _git(
    repo_root: Path, *args: str, check: bool = True
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # nosec B603 B607
        ["git", *args],
        cwd=str(repo_root),
        text=True,
        capture_output=True,
        check=check,
    )


def _rev_list_count(repo_root: Path, *rev_args: str) -> int | None:
    proc = _git(repo_root, "rev-list", "--count", *rev_args, check=False)
    if proc.returncode != 0:
        return None
    text = proc.stdout.strip()
    return int(text) if text.isdigit() else None


def _is_derived_from(
    repo_root: Path,
    branch_ref: str,
    left_out_ref: str,
    start_ref: str,
    default_ref: str,
) -> bool:
    total = _rev_list_count(repo_root, left_out_ref, f"^{start_ref}", f"^{default_ref}")
    without = _rev_list_count(
        repo_root, left_out_ref, f"^{start_ref}", f"^{default_ref}", f"^{branch_ref}"
    )
    if total is None or without is None:
        return False
    return total > without


def probe_closed_branches(
    repo_root: Path,
    *,
    slice_id: str,
    default_branch: str = "main",
    left_out: list[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    refs_proc = _git(
        repo_root,
        "for-each-ref",
        "--format=%(refname)",
        "refs/heads",
        "refs/remotes",
        check=False,
    )
    refs = [line.strip() for line in refs_proc.stdout.splitlines() if line.strip()]
    if not refs:
        return {"slice_id": slice_id, "matches": []}

    pattern = f"docs/rr/tasks/{slice_id}/*.task-validate.md"
    grep_proc = _git(
        repo_root,
        "grep",
        "-l",
        "^task-validate: PASS$",
        *refs,
        "--",
        pattern,
        check=False,
    )
    default_ref = f"origin/{default_branch}"
    if _rev_list_count(repo_root, default_ref) is None:
        default_ref = default_branch

    matches: list[dict[str, Any]] = []
    for line in grep_proc.stdout.splitlines():
        if ":" not in line:
            continue
        ref, rel_path = line.split(":", 1)
        m = re.search(r"/(\d{4})\.task-validate\.md$", rel_path)
        task_id = m.group(1) if m else None
        derived: list[str] = []
        for lo_ref, start_ref in left_out or []:
            if ref != lo_ref and _is_derived_from(
                repo_root, ref, lo_ref, start_ref, default_ref
            ):
                derived.append(lo_ref)
        matches.append(
            {
                "ref": ref,
                "task_id": task_id,
                "path": rel_path,
                "derived_from_left_out": derived,
            }
        )
    return {"slice_id": slice_id, "matches": matches}


def _resolve_ref(repo_root: Path, name: str) -> str:
    remote = f"origin/{name}"
    if _rev_list_count(repo_root, remote) is not None:
        return remote
    return name


def _base_chain(head: str, by_head: dict[str, dict[str, Any]]) -> list[str]:
    chain: list[str] = []
    seen: set[str] = set()
    cur = head
    while cur in by_head and cur not in seen:
        seen.add(cur)
        base = str(by_head[cur]["base"])
        chain.append(base)
        cur = base
    return chain


def probe_stacked_base(
    repo_root: Path,
    *,
    default_branch: str,
    candidates: list[dict[str, Any]],
    current_branch: str | None = None,
) -> dict[str, Any]:
    if current_branch is None:
        current_branch = _git(
            repo_root, "branch", "--show-current", check=False
        ).stdout.strip()

    default_ref = _resolve_ref(repo_root, default_branch)
    by_head = {str(c["head"]): c for c in candidates if c.get("head") and c.get("base")}

    matching: list[str] = []
    for head, cand in by_head.items():
        if head == current_branch:
            continue
        if cand.get("skipped"):
            continue
        if current_branch and current_branch in _base_chain(head, by_head):
            continue
        head_ref = _resolve_ref(repo_root, head)
        base_ref = _resolve_ref(repo_root, str(cand["base"]))
        total = _rev_list_count(repo_root, head_ref, f"^{base_ref}", f"^{default_ref}")
        without = _rev_list_count(
            repo_root, head_ref, f"^{base_ref}", f"^{default_ref}", "^HEAD"
        )
        if total is not None and without is not None and total > without:
            matching.append(head)

    if not matching:
        return {
            "resolved_base": default_branch,
            "ambiguous": False,
            "matching_heads": [],
            "competing_chains": [],
        }

    # Find heads not dominated by another matching head's base chain.
    dominated: set[str] = set()
    for head in matching:
        chain = set(_base_chain(head, by_head))
        for other in matching:
            if other != head and other in chain:
                dominated.add(other)
    tips = [h for h in matching if h not in dominated]

    if len(tips) == 1:
        return {
            "resolved_base": tips[0],
            "ambiguous": False,
            "matching_heads": matching,
            "competing_chains": [],
        }
    return {
        "resolved_base": None,
        "ambiguous": True,
        "matching_heads": matching,
        "competing_chains": tips,
    }


def _parse_left_out(values: list[str] | None) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for raw in values or []:
        if ":" not in raw:
            raise ValueError(f"--left-out must be <ref>:<start_ref>, got {raw!r}")
        ref, start = raw.split(":", 1)
        out.append((ref, start))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic JSON probes for rr-builder."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cur = sub.add_parser("cursor", help="Resolve active task and next stage.")
    p_cur.add_argument("--slice-dir", required=True, type=Path)
    p_cur.add_argument("--task", default=None)
    p_cur.add_argument(
        "--granularity", choices=("auto", "task", "step"), default="auto"
    )

    p_cb = sub.add_parser(
        "closed-branches", help="List refs with passing task-validate reports."
    )
    p_cb.add_argument("--repo-root", default=Path("."), type=Path)
    p_cb.add_argument("--slice-id", required=True)
    p_cb.add_argument("--default-branch", default="main")
    p_cb.add_argument("--left-out", action="append", default=[])

    p_sb = sub.add_parser(
        "stacked-base", help="Resolve Ship.base prior_open_pr candidate."
    )
    p_sb.add_argument("--repo-root", default=Path("."), type=Path)
    p_sb.add_argument("--default-branch", default="main")
    p_sb.add_argument("--current-branch", default=None)
    p_sb.add_argument(
        "--candidates-json",
        required=True,
        help="JSON array string or path to JSON file",
    )

    args = parser.parse_args(argv)
    try:
        if args.cmd == "cursor":
            result = probe_cursor(
                args.slice_dir,
                requested_task=args.task,
                granularity_override=args.granularity,
            )
        elif args.cmd == "closed-branches":
            result = probe_closed_branches(
                args.repo_root,
                slice_id=args.slice_id,
                default_branch=args.default_branch,
                left_out=_parse_left_out(args.left_out),
            )
        else:
            cand_raw = args.candidates_json
            cand_path = Path(cand_raw)
            if cand_path.is_file():
                candidates = json.loads(cand_path.read_text(encoding="utf-8"))
            else:
                candidates = json.loads(cand_raw)
            if not isinstance(candidates, list):
                raise ValueError("candidates-json must be a JSON array")
            result = probe_stacked_base(
                args.repo_root,
                default_branch=args.default_branch,
                candidates=candidates,
                current_branch=args.current_branch,
            )
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
