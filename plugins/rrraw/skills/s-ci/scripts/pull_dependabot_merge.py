"""Branch merge and verification helpers for pull_dependabot."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

from gitutil import run_git
from paths import ci_rel
from pull_dependabot_locks import (
    _abort_merge,
    _conflict_paths,
    _delete_remote,
    _is_ancestor,
    _run_verify,
    _safe_slug,
    _try_regen_locks,
)

_MAX_MERGE_ERR_LEN = 300


def _handle_merge_failure(
    branch: str,
    merge: subprocess.CompletedProcess[str],
    merge_log: Path,
    *,
    continue_on_fail: bool,
) -> dict[str, Any] | None:
    conflicts = _conflict_paths()
    if conflicts and _try_regen_locks(conflicts, merge_log):
        return None
    if conflicts:
        if continue_on_fail:
            _abort_merge()
        return {
            "branch": branch,
            "merge": "conflicts",
            "conflict_paths": conflicts,
            "log": ci_rel(merge_log),
            "escalate": "non_lockfile_or_regen_failed",
        }
    _abort_merge()
    return {
        "branch": branch,
        "merge": "fatal",
        "reason": (merge.stderr or merge.stdout or "merge failed")[:_MAX_MERGE_ERR_LEN],
        "log": ci_rel(merge_log),
    }


def _process_branch(
    branch: str,
    *,
    log_dir: Path,
    verify_cmd: str,
    continue_on_fail: bool,
    no_delete: bool,
) -> tuple[dict[str, Any], dict[str, int], bool]:
    counts = {"merged": 0, "already": 0, "deleted": 0, "escalated": 0}
    remote_ref = f"origin/{branch}"
    if (
        run_git(["rev-parse", "--verify", "-q", remote_ref], check=False).returncode
        != 0
    ):
        counts["escalated"] = 1
        return (
            {"branch": branch, "merge": "fatal", "reason": "missing_remote_ref"},
            counts,
            True,
        )
    if _is_ancestor(remote_ref):
        deleted = not no_delete and _delete_remote(branch)
        counts["already"] = 1
        counts["deleted"] = 1 if deleted else 0
        entry: dict[str, Any] = {
            "branch": branch,
            "merge": "already",
            "commits": {"merge": run_git(["rev-parse", "HEAD"]).stdout.strip()},
            "deleted": deleted,
        }
        return entry, counts, False
    return _merge_and_verify_branch(
        branch,
        remote_ref,
        log_dir=log_dir,
        verify_cmd=verify_cmd,
        continue_on_fail=continue_on_fail,
        no_delete=no_delete,
    )


def _merge_and_verify_branch(
    branch: str,
    remote_ref: str,
    *,
    log_dir: Path,
    verify_cmd: str,
    continue_on_fail: bool,
    no_delete: bool,
) -> tuple[dict[str, Any], dict[str, int], bool]:
    counts = {"merged": 0, "already": 0, "deleted": 0, "escalated": 0}
    merge = run_git(["merge", "--no-ff", "--no-edit", remote_ref], check=False)
    merge_log = log_dir / f"{_safe_slug(branch)}.merge.log"
    merge_log.write_text((merge.stdout or "") + (merge.stderr or ""), encoding="utf-8")
    if merge.returncode != 0:
        err_entry = _handle_merge_failure(
            branch, merge, merge_log, continue_on_fail=continue_on_fail
        )
        if err_entry is not None:
            counts["escalated"] = 1
            return err_entry, counts, True
    if _conflict_paths():
        counts["escalated"] = 1
        return (
            {
                "branch": branch,
                "merge": "conflicts",
                "conflict_paths": _conflict_paths(),
                "escalate": "unresolved_after_regen",
            },
            counts,
            True,
        )
    return _verify_merged_branch(
        branch, log_dir=log_dir, verify_cmd=verify_cmd, no_delete=no_delete
    )


def _verify_merged_branch(
    branch: str, *, log_dir: Path, verify_cmd: str, no_delete: bool
) -> tuple[dict[str, Any], dict[str, int], bool]:
    counts = {"merged": 1, "already": 0, "deleted": 0, "escalated": 0}
    sha = run_git(["rev-parse", "HEAD"]).stdout.strip()
    verify_log = log_dir / f"{_safe_slug(branch)}.verify.log"
    print(f"s-ci: verifying {branch}…", file=sys.stderr)
    if _run_verify(verify_cmd.strip(), verify_log) != 0:
        counts["escalated"] = 1
        return (
            {
                "branch": branch,
                "merge": "ok",
                "commits": {"merge": sha},
                "verify": "fail",
                "log": ci_rel(verify_log),
                "escalate": "verify_failed",
                "deleted": False,
            },
            counts,
            True,
        )
    deleted = not no_delete and _delete_remote(branch)
    counts["deleted"] = 1 if deleted else 0
    return (
        {
            "branch": branch,
            "merge": "ok",
            "commits": {"merge": sha},
            "verify": "pass",
            "deleted": deleted,
        },
        counts,
        False,
    )
