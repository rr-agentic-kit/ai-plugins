"""Git target resolution for change_context."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from change_context_core import (
    RR_CI_PROJECT,
    ChangeContextError,
    Runner,
    _parse_json,
    _tail,
)


@dataclass
class Target:
    kind: str
    files: list[str]
    deleted: list[str] = field(default_factory=list)
    diff_base: str | None = None
    base_ref: str | None = None
    merge_base: str | None = None
    source: str | None = None
    notes: list[str] = field(default_factory=list)

    def describe(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "kind": self.kind,
            "base_ref": self.base_ref,
            "merge_base": self.merge_base,
            "source": self.source,
            "file_count": len(self.files),
            "deleted": self.deleted,
        }
        return {k: v for k, v in out.items() if v not in (None, [])}


def _git(runner: Runner, repo: Path, *args: str) -> str:
    res = runner(["git", *args], repo)
    if res.returncode != 0:
        raise ChangeContextError(
            "bad_target", f"git {' '.join(args)} failed: {_tail(res.stderr)}"
        )
    return res.stdout


def _name_status(out: str) -> tuple[list[str], list[str]]:
    files: list[str] = []
    deleted: list[str] = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status, path = parts[0], parts[-1]
        if status.startswith("D"):
            deleted.append(path)
            continue
        files.append(path)
        if status.startswith("R") and len(parts) == 3:
            deleted.append(parts[1])
    return files, deleted


def _resolve_mr_base(runner: Runner, repo: Path, base: str | None) -> dict[str, Any]:
    cmd = ["uv", "run", "--quiet", "--project", str(RR_CI_PROJECT), "rr-ci"]
    cmd += ["resolve-base", *(["--base", base] if base else [])]
    res = runner(cmd, repo)
    try:
        payload = _parse_json(res.stdout)
    except ValueError:
        raise ChangeContextError(
            "bad_target", f"rr-ci resolve-base gave no JSON: {_tail(res.stderr)}"
        ) from None
    if not payload.get("ok") or not (payload.get("result") or {}).get("merge_base"):
        error = payload.get("error") or {}
        raise ChangeContextError(
            "bad_target", error.get("message") or "base resolution failed"
        )
    result: dict[str, Any] = payload["result"]
    return result


def _narrow(files: list[str], prefixes: list[str]) -> list[str]:
    if not prefixes:
        return files
    clean = [p.rstrip("/") for p in prefixes]
    return [f for f in files if any(f == p or f.startswith(p + "/") for p in clean)]


def _resolve_mr_target(args: argparse.Namespace, runner: Runner, repo: Path) -> Target:
    info = _resolve_mr_base(runner, repo, args.base)
    mb = info["merge_base"]
    files, deleted = _name_status(
        _git(runner, repo, "diff", "--name-status", "-M", f"{mb}..HEAD")
    )
    return Target(
        "mr",
        files,
        deleted,
        diff_base=mb,
        base_ref=info.get("base_ref"),
        merge_base=mb,
        source=info.get("source"),
    )


def _resolve_paths_target(paths: list[str], runner: Runner, repo: Path) -> Target:
    if not paths:
        raise ChangeContextError("bad_target", "--target paths needs --paths")
    missing = [p for p in paths if not (repo / p).exists()]
    if missing:
        raise ChangeContextError("bad_target", f"paths not found: {missing}")
    listed = _git(runner, repo, "ls-files", "--", *paths).splitlines()
    return Target("paths", [f for f in listed if f])


def resolve_target(args: argparse.Namespace, runner: Runner, repo: Path) -> Target:
    kind: str = args.target
    paths: list[str] = args.paths or []
    if kind == "paths":
        return _resolve_paths_target(paths, runner, repo)
    if kind == "all":
        return Target("all", [])
    if kind == "mr":
        target = _resolve_mr_target(args, runner, repo)
    elif kind == "staged":
        files, deleted = _name_status(
            _git(runner, repo, "diff", "--cached", "--name-status", "-M")
        )
        target = Target("staged", files, deleted, diff_base="HEAD")
    elif kind == "worktree":
        files, deleted = _name_status(
            _git(runner, repo, "diff", "--name-status", "-M", "HEAD")
        )
        untracked = _git(runner, repo, "ls-files", "--others", "--exclude-standard")
        files += [f for f in untracked.splitlines() if f and f not in files]
        target = Target("worktree", files, deleted, diff_base="HEAD")
    else:
        target = _resolve_range(args.range, runner, repo)
    target.files = _narrow(target.files, paths)
    target.deleted = _narrow(target.deleted, paths)
    return target


def _resolve_range(spec: str | None, runner: Runner, repo: Path) -> Target:
    if not spec or ".." not in spec:
        raise ChangeContextError("bad_target", "--target range needs --range A..B")
    three_dot = "..." in spec
    start, end = spec.split("..." if three_dot else "..", 1)
    end = end or "HEAD"
    base = start
    if three_dot:
        base = _git(runner, repo, "merge-base", start, end).strip()
    files, deleted = _name_status(
        _git(runner, repo, "diff", "--name-status", "-M", f"{base}..{end}")
    )
    target = Target("range", files, deleted, diff_base=base, merge_base=base)
    head = _git(runner, repo, "rev-parse", "HEAD").strip()
    if _git(runner, repo, "rev-parse", end).strip() != head:
        target.notes.append("range_end_not_head: graph reflects HEAD, not range end")
    return target
