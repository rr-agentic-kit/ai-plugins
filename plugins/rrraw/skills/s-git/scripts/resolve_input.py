#!/usr/bin/env python3
"""Resolve s-git effective.* / task envelope from argv tokens.

  python3 resolve_input.py -- --merge --target main
  python3 resolve_input.py --repo <path> -- --fix-conflicts
  python3 resolve_input.py --tokens '--merge --auto'

Stdout: key=value (status, task, effective_*, stop, target, repo_root, …).
Exit 0 on ok (including stop codes that halt the skill); 1 on parse/repo error.

Stop codes (status=ok, stop=<code>): CONFLICTING_FLAGS,
new_branch_requires_commit, no_conflicts. Agent must halt on stop≠empty.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path
from typing import TypedDict


class ParsedTokens(TypedDict):
    effective: dict[str, bool]
    task: str | None
    target: str | None
    stop: str | None
    unknown: list[str]
    families: list[str]


# Declared defaults — keep aligned with refs/params.md Declared defaults.
DEFAULTS: dict[str, bool] = {
    "auto": True,
    "commit": True,
    "push": False,
    "new_branch": False,
    "fix": True,
    "skip_hooks": False,
    "dry_run": False,
}


def _emit(**kwargs: object) -> None:
    for key, value in kwargs.items():
        if value is None:
            continue
        if isinstance(value, bool):
            print(f"{key}={'yes' if value else 'no'}")
        else:
            print(f"{key}={value}")


def _fail(error: str, message: str, remediation: str = "") -> int:
    _emit(status="error", error=error, message=message, remediation=remediation or None)
    print(f"error: {message}", file=sys.stderr)
    if remediation:
        print(remediation, file=sys.stderr)
    return 1


def _run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
    )


def _tokenize(raw: list[str], tokens_blob: str | None) -> list[str]:
    if tokens_blob is not None:
        return shlex.split(tokens_blob)
    return list(raw)


def _consume_value(flags: list[str], i: int, flag: str) -> tuple[str, int]:
    if i + 1 >= len(flags):
        raise ValueError(f"{flag} requires a value")
    return flags[i + 1], i + 1


# Bare NL words that map into effective poles (not force-push — leave those unknown).
_NL_COMMIT = frozenset({"commit", "commits", "committing"})
_NL_PUSH = frozenset({"push", "pushes", "pushing"})
_NL_GLUE = frozenset({"and", "then", "&", "+"})


def _apply_nl_commit_push(effective: dict[str, bool], unknown: list[str]) -> list[str]:
    """Map bare NL commit/push words into effective poles; return remaining unknown.

    Consumes glue words (`and` / `then` / `&` / `+`) only when they sit between
    commit/push tokens so \"commit and push\" does not linger as unknown noise.
    Does **not** treat `force` / `force-push` as push (safety stays escalate).
    """
    remaining: list[str] = []
    saw_commit = False
    saw_push = False
    pending_glue: list[str] = []

    for tok in unknown:
        lower = tok.lower()
        if lower in _NL_COMMIT:
            effective["commit"] = True
            saw_commit = True
            pending_glue.clear()
            continue
        if lower in _NL_PUSH:
            effective["push"] = True
            # Shared composition: push implies commit when work may remain.
            effective["commit"] = True
            saw_push = True
            pending_glue.clear()
            continue
        if lower in _NL_GLUE and (saw_commit or saw_push):
            pending_glue.append(tok)
            continue
        remaining.extend(pending_glue)
        pending_glue.clear()
        remaining.append(tok)

    remaining.extend(pending_glue)
    return remaining


# flag -> (task family, task); the family set drives CONFLICTING_FLAGS.
_TASK_FLAGS: dict[str, tuple[str, str]] = {
    "--auto-merge": ("merge", "merge"),
    "--merge-auto": ("merge", "merge"),
    "--merge": ("merge", "merge"),
    "--fix-conflicts": ("conflict", "conflict"),
    "--clean": ("clean-branches", "clean-branches"),
    "--update": ("update-branches", "update-branches"),
    "--bump": ("update-branches", "update-branches"),
    "--update-branches": ("update-branches", "update-branches"),
    "--bump-branches": ("update-branches", "update-branches"),
}

# flag -> effective poles it sets. --push implies commit (shared composition).
_EFFECTIVE_FLAGS: dict[str, dict[str, bool]] = {
    "--auto-merge": {"auto": True},
    "--merge-auto": {"auto": True},
    "--commit-new-branch": {"commit": True, "new_branch": True},
    "--new-branch": {"new_branch": True},
    "--auto": {"auto": True},
    "--manual": {"auto": False},
    "--commit": {"commit": True},
    "--push": {"push": True, "commit": True},
    "--fix": {"fix": True},
    "--no-fix": {"fix": False},
    "--skip-hooks": {"skip_hooks": True},
    "--dry-run": {"dry_run": True},
}


def _collect_unknown_flag(flags: list[str], i: int, unknown: list[str]) -> int:
    """Keep an unknown flag (and its bare value) for NL fallback; return new index."""
    tok = flags[i]
    unknown.append(tok)
    # Bare value after flag (not --flag=value): consume as unknown too.
    if "=" not in tok and i + 1 < len(flags) and not flags[i + 1].startswith("-"):
        unknown.append(flags[i + 1])
        i += 1
    return i


def _derive_stop(
    hit_families: set[str], effective: dict[str, bool]
) -> tuple[str | None, bool]:
    """Return (stop, clear_task)."""
    if len(hit_families) > 1:
        return "CONFLICTING_FLAGS", True
    if effective["new_branch"] and not effective["commit"]:
        return "new_branch_requires_commit", False
    return None, False


def _scan_flag_tokens(
    flags: list[str],
) -> tuple[dict[str, bool], str | None, str | None, set[str], list[str]]:
    effective = dict(DEFAULTS)
    task: str | None = None
    target: str | None = None
    hit_families: set[str] = set()
    unknown: list[str] = []
    i = 0
    while i < len(flags):
        tok = flags[i]
        if tok in _TASK_FLAGS:
            family, task = _TASK_FLAGS[tok]
            hit_families.add(family)
        if tok in _EFFECTIVE_FLAGS:
            effective.update(_EFFECTIVE_FLAGS[tok])
        elif tok in _TASK_FLAGS:
            pass
        elif tok == "--target":
            target, i = _consume_value(flags, i, tok)
        elif tok == "--max-epochs":
            _, i = _consume_value(flags, i, tok)
        elif tok.startswith("-"):
            i = _collect_unknown_flag(flags, i, unknown)
        elif task == "merge" and target is None:
            target = tok
        else:
            unknown.append(tok)
        i += 1
    return effective, task, target, hit_families, unknown


def parse_tokens(flags: list[str]) -> ParsedTokens:
    """Parse skill argv into effective poles, task, target, and stop."""
    effective, task, target, hit_families, unknown = _scan_flag_tokens(flags)
    unknown = _apply_nl_commit_push(effective, unknown)
    stop, clear_task = _derive_stop(hit_families, effective)
    if clear_task:
        task = None
    if task is None and stop is None:
        task = "other"
    return {
        "effective": effective,
        "task": task,
        "target": target,
        "stop": stop,
        "unknown": unknown,
        "families": sorted(hit_families),
    }


def _conflict_paths(repo: Path) -> list[str]:
    result = _run_git(repo, "diff", "--name-only", "--diff-filter=U")
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def _resolve_repo_root(repo: Path | None) -> tuple[str | None, str | None]:
    """Return (repo_root, error_message)."""
    if repo is not None:
        top = _run_git(repo, "rev-parse", "--show-toplevel")
        if top.returncode != 0:
            return None, f"not a git repository: {repo}"
        return top.stdout.strip() or str(repo.resolve()), None
    cwd_top = _run_git(Path.cwd(), "rev-parse", "--show-toplevel")
    if cwd_top.returncode == 0 and cwd_top.stdout.strip():
        return cwd_top.stdout.strip(), None
    return None, None


def _build_envelope_payload(
    parsed: ParsedTokens, repo_root: str | None, stop: object
) -> dict[str, object]:
    effective = parsed["effective"]
    payload: dict[str, object] = {
        "status": "ok",
        "task": parsed["task"],
        "stop": stop or "",
        "target": parsed["target"] or "",
        "repo_root": repo_root or "",
        "effective_auto": effective["auto"],
        "effective_commit": effective["commit"],
        "effective_push": effective["push"],
        "effective_new_branch": effective["new_branch"],
        "effective_fix": effective["fix"],
        "effective_skip_hooks": effective["skip_hooks"],
        "effective_dry_run": effective["dry_run"],
    }
    unknown = parsed["unknown"]
    if unknown:
        payload["unknown"] = " ".join(unknown)
    return payload


def resolve_envelope(
    flags: list[str],
    repo: Path | None,
    *,
    check_conflicts: bool = True,
) -> tuple[dict[str, object] | None, str | None, str]:
    """Return (payload, error_code, message)."""
    try:
        parsed = parse_tokens(flags)
    except ValueError as exc:
        return None, "bad_args", str(exc)

    repo_root, repo_error = _resolve_repo_root(repo)
    if repo_error is not None:
        return None, "not_repo", repo_error

    stop = parsed["stop"]
    if (
        check_conflicts
        and stop is None
        and parsed["task"] == "conflict"
        and repo_root is not None
        and not _conflict_paths(Path(repo_root))
    ):
        stop = "no_conflicts"
    return _build_envelope_payload(parsed, repo_root, stop), None, ""


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Resolve s-git effective.* / task input envelope"
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="Git repo root for repo_root + no_conflicts preflight (default: cwd)",
    )
    parser.add_argument(
        "--tokens",
        type=str,
        default=None,
        help="Quoted flag string instead of positional tokens after --",
    )
    parser.add_argument(
        "--skip-conflict-check",
        action="store_true",
        help="Do not run no_conflicts preflight for --fix-conflicts",
    )
    parser.add_argument(
        "tokens_pos",
        nargs="*",
        help="Flag tokens (prefer: resolve_input.py -- --merge …)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    flags = _tokenize(args.tokens_pos, args.tokens)
    if flags and flags[0] == "--":
        flags = flags[1:]
    payload, err, message = resolve_envelope(
        flags, args.repo, check_conflicts=not args.skip_conflict_check
    )
    if err:
        return _fail(err, message, "Pass valid flags; use --repo for a git work tree.")
    assert payload is not None
    _emit(**payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
