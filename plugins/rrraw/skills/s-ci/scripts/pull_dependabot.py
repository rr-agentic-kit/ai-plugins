"""Merge and verify local/remote Dependabot branches onto the current branch."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import emit
from gitutil import has_uncommitted_changes, repo_root, run_git
from paths import ci_dir, ci_rel
from pull_dependabot_locks import _LOCKFILES as _LOCKFILES
from pull_dependabot_locks import _abort_merge as _abort_merge
from pull_dependabot_locks import _conflict_paths as _conflict_paths
from pull_dependabot_locks import _delete_remote as _delete_remote
from pull_dependabot_locks import _is_ancestor as _is_ancestor
from pull_dependabot_locks import _run_verify as _run_verify
from pull_dependabot_locks import _safe_slug as _safe_slug
from pull_dependabot_locks import _try_regen_locks as _try_regen_locks
from pull_dependabot_merge import _handle_merge_failure as _handle_merge_failure
from pull_dependabot_merge import _merge_and_verify_branch as _merge_and_verify_branch
from pull_dependabot_merge import _process_branch as _process_branch
from pull_dependabot_merge import _verify_merged_branch as _verify_merged_branch

COMMAND = "pull-dependabot"
_EXIT_ESCALATE = 2
_SAFE_VERIFY_RE = re.compile(r"^[A-Za-z0-9_./@+=:,\- ]+$")


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser(
        COMMAND,
        help="Merge origin/dependabot/** with verify + remote delete",
        description=(
            "Result keys: branches[], summary{merged,already,deleted,escalated,skipped}, "
            "status (ok|empty|escalate|fatal), log_dir. Exit 2 = escalate."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List matching remotes only; no merge/verify/delete",
    )
    parser.add_argument(
        "--verify-cmd",
        help="Shell command run after each successful merge (required unless --dry-run)",
    )
    parser.add_argument(
        "--continue-on-fail",
        action="store_true",
        help="After escalate on one branch, continue remaining (default: stop)",
    )
    parser.add_argument(
        "--no-delete",
        action="store_true",
        help="Skip git push --delete after verify pass",
    )
    parser.set_defaults(handler=_handler)


def _handler(args: argparse.Namespace) -> int:
    return main(
        dry_run=bool(args.dry_run),
        verify_cmd=args.verify_cmd,
        continue_on_fail=bool(args.continue_on_fail),
        no_delete=bool(args.no_delete),
    )


def _log_dir() -> Path:
    path = ci_dir() / "pull-dependabot"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _list_dependabot_branches() -> list[str]:
    run_git(["fetch", "origin", "--prune"], check=False)
    result = run_git(
        [
            "for-each-ref",
            "--format=%(refname:short)",
            "refs/remotes/origin/dependabot/**",
        ],
        check=False,
    )
    branches: list[str] = []
    for line in result.stdout.splitlines():
        ref = line.strip()
        if not ref.startswith("origin/dependabot/"):
            continue
        short = ref.removeprefix("origin/")
        if short and short not in branches:
            branches.append(short)
    branches.sort()
    return branches


def _validate_run_preconditions(*, dry_run: bool, verify_cmd: str | None) -> int | None:
    if dry_run:
        return None
    if has_uncommitted_changes():
        return emit.fail(
            COMMAND, "dirty_tree", "working tree is dirty; commit or stash first"
        )
    if not verify_cmd or not verify_cmd.strip():
        return emit.fail(
            COMMAND,
            "missing_verify_cmd",
            "pass --verify-cmd (e.g. 'just test') unless --dry-run",
        )
    if not _SAFE_VERIFY_RE.fullmatch(verify_cmd.strip()):
        return emit.fail(
            COMMAND, "invalid_verify_cmd", "verify-cmd has disallowed characters"
        )
    return None


def _emit_dry_or_empty(branches: list[str], log_dir: Path, *, dry_run: bool) -> int:
    return emit.succeed(
        COMMAND,
        {
            "status": "empty" if not branches else "ok",
            "dry_run": dry_run,
            "branches": [{"branch": b, "merge": "listed"} for b in branches],
            "summary": {
                "merged": 0,
                "already": 0,
                "deleted": 0,
                "escalated": 0,
                "skipped": 0,
                "listed": len(branches),
            },
            "log_dir": ci_rel(log_dir),
        },
    )


def main(
    *,
    dry_run: bool,
    verify_cmd: str | None,
    continue_on_fail: bool,
    no_delete: bool,
) -> int:
    return emit.run_guarded(
        COMMAND,
        lambda: _run_pull_dependabot(
            dry_run=dry_run,
            verify_cmd=verify_cmd,
            continue_on_fail=continue_on_fail,
            no_delete=no_delete,
        ),
    )


def _process_branches(
    branches: list[str],
    *,
    log_dir: Path,
    verify_cmd: str,
    continue_on_fail: bool,
    no_delete: bool,
) -> tuple[list[dict[str, Any]], dict[str, int], bool]:
    results: list[dict[str, Any]] = []
    totals = {"merged": 0, "already": 0, "deleted": 0, "escalated": 0, "skipped": 0}
    escalate_hit = False
    for branch in branches:
        if escalate_hit and not continue_on_fail:
            results.append(
                {
                    "branch": branch,
                    "merge": "skipped",
                    "reason": "stopped_after_escalate",
                }
            )
            totals["skipped"] += 1
            continue
        entry, delta, hit = _process_branch(
            branch,
            log_dir=log_dir,
            verify_cmd=verify_cmd,
            continue_on_fail=continue_on_fail,
            no_delete=no_delete,
        )
        results.append(entry)
        for key, val in delta.items():
            totals[key] += val
        escalate_hit = escalate_hit or hit
    return results, totals, escalate_hit


def _run_pull_dependabot(
    *,
    dry_run: bool,
    verify_cmd: str | None,
    continue_on_fail: bool,
    no_delete: bool,
) -> int:
    repo_root()
    err_rc = _validate_run_preconditions(dry_run=dry_run, verify_cmd=verify_cmd)
    if err_rc is not None:
        return err_rc
    branches = _list_dependabot_branches()
    log_dir = _log_dir()
    if dry_run or not branches:
        return _emit_dry_or_empty(branches, log_dir, dry_run=dry_run)
    assert verify_cmd is not None
    results, totals, escalate_hit = _process_branches(
        branches,
        log_dir=log_dir,
        verify_cmd=verify_cmd,
        continue_on_fail=continue_on_fail,
        no_delete=no_delete,
    )
    result = {
        "status": "escalate" if escalate_hit else "ok",
        "dry_run": False,
        "branches": results,
        "summary": {**totals, "listed": len(branches)},
        "log_dir": ci_rel(log_dir),
    }
    return emit.succeed(
        COMMAND, result, exit_code=_EXIT_ESCALATE if escalate_hit else 0
    )
