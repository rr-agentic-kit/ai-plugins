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


def _apply_nl_commit_push(
    effective: dict[str, bool], unknown: list[str]
) -> list[str]:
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


def parse_tokens(flags: list[str]) -> dict[str, object]:
    """Parse skill argv into effective poles, task, target, and stop."""
    effective = dict(DEFAULTS)
    task: str | None = None
    target: str | None = None
    hit_families: set[str] = set()
    i = 0
    unknown: list[str] = []

    while i < len(flags):
        tok = flags[i]
        if tok in {"--auto-merge", "--merge-auto"}:
            hit_families.add("merge")
            task = "merge"
            effective["auto"] = True
        elif tok == "--merge":
            hit_families.add("merge")
            task = "merge"
        elif tok == "--fix-conflicts":
            hit_families.add("conflict")
            task = "conflict"
        elif tok == "--clean":
            hit_families.add("clean-branches")
            task = "clean-branches"
        elif tok in {
            "--update",
            "--bump",
            "--update-branches",
            "--bump-branches",
        }:
            hit_families.add("update-branches")
            task = "update-branches"
        elif tok == "--commit-new-branch":
            effective["commit"] = True
            effective["new_branch"] = True
        elif tok == "--new-branch":
            effective["new_branch"] = True
        elif tok == "--auto":
            effective["auto"] = True
        elif tok == "--manual":
            effective["auto"] = False
        elif tok == "--commit":
            effective["commit"] = True
        elif tok == "--push":
            effective["push"] = True
            # Shared composition: --push implies commit when work may remain.
            effective["commit"] = True
        elif tok == "--fix":
            effective["fix"] = True
        elif tok == "--no-fix":
            effective["fix"] = False
        elif tok == "--skip-hooks":
            effective["skip_hooks"] = True
        elif tok == "--dry-run":
            effective["dry_run"] = True
        elif tok == "--target":
            value, i = _consume_value(flags, i, tok)
            target = value
        elif tok == "--max-epochs":
            _, i = _consume_value(flags, i, tok)
        elif tok.startswith("-"):
            # Unknown flag — keep for NL fallback; do not invent task.
            unknown.append(tok)
            # Bare value after flag (not --flag=value): consume as unknown too.
            if (
                "=" not in tok
                and i + 1 < len(flags)
                and not flags[i + 1].startswith("-")
            ):
                unknown.append(flags[i + 1])
                i += 1
        else:
            # Bare token: NL / branch name when merge intent already set.
            if task == "merge" and target is None:
                target = tok
            else:
                unknown.append(tok)
        i += 1

    unknown = _apply_nl_commit_push(effective, unknown)

    stop: str | None = None
    if len(hit_families) > 1:
        stop = "CONFLICTING_FLAGS"
        task = None
    elif effective["new_branch"] and not effective["commit"] and stop is None:
        stop = "new_branch_requires_commit"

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

    repo_root: str | None = None
    if repo is not None:
        top = _run_git(repo, "rev-parse", "--show-toplevel")
        if top.returncode != 0:
            return None, "not_repo", f"not a git repository: {repo}"
        repo_root = top.stdout.strip() or str(repo.resolve())
    else:
        cwd_top = _run_git(Path.cwd(), "rev-parse", "--show-toplevel")
        if cwd_top.returncode == 0 and cwd_top.stdout.strip():
            repo_root = cwd_top.stdout.strip()

    stop = parsed["stop"]
    if (
        check_conflicts
        and stop is None
        and parsed["task"] == "conflict"
        and repo_root is not None
        and not _conflict_paths(Path(repo_root))
    ):
        stop = "no_conflicts"

    effective: dict[str, bool] = parsed["effective"]  # type: ignore[assignment]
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
    unknown: list[str] = parsed["unknown"]  # type: ignore[assignment]
    if unknown:
        payload["unknown"] = " ".join(unknown)
    return payload, None, ""


def main(argv: list[str] | None = None) -> int:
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
    args = parser.parse_args(argv)

    flags = _tokenize(args.tokens_pos, args.tokens)
    # Drop a leading bare "--" if the shell/agent passed it through.
    if flags and flags[0] == "--":
        flags = flags[1:]

    payload, err, message = resolve_envelope(
        flags,
        args.repo,
        check_conflicts=not args.skip_conflict_check,
    )
    if err:
        return _fail(err, message, "Pass valid flags; use --repo for a git work tree.")

    assert payload is not None
    _emit(**payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
