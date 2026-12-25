"""Git merge/lockfile regeneration and verification helpers for pull-dependabot."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from gitutil import repo_root, run_git

_LOCKFILES = frozenset(
    {
        "pnpm-lock.yaml",
        "package-lock.json",
        "yarn.lock",
        "Cargo.lock",
        "poetry.lock",
        "Gemfile.lock",
        "composer.lock",
        "go.sum",
        "bun.lock",
        "bun.lockb",
    }
)
_MAX_SLUG_LEN = 120


def _conflict_paths() -> list[str]:
    out = run_git(["diff", "--name-only", "--diff-filter=U"], check=False).stdout
    return [p for p in out.splitlines() if p.strip()]


def _is_ancestor(remote_ref: str) -> bool:
    return (
        run_git(
            ["merge-base", "--is-ancestor", remote_ref, "HEAD"], check=False
        ).returncode
        == 0
    )


def _run_lock_regen_step(
    cmd: list[str],
    lockfile: str,
    *,
    root: Path,
    regen_log: Any,
    header: str | None = None,
) -> bool:
    if header:
        regen_log.write(f"\n# {header}\n")
        regen_log.flush()
    proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=False)
    regen_log.write(proc.stdout)
    regen_log.write(proc.stderr)
    if proc.returncode != 0:
        return False
    run_git(["add", "--", lockfile], check=False)
    return True


def _regen_lockfiles_for_conflicts(
    conflicts: list[str], root: Path, regen_log: Any
) -> bool:
    has_pkg = (root / "package.json").is_file()
    if (
        ("pnpm-lock.yaml" in conflicts or (root / "pnpm-lock.yaml").exists())
        and shutil.which("pnpm")
        and has_pkg
        and not _run_lock_regen_step(
            ["pnpm", "install"],
            "pnpm-lock.yaml",
            root=root,
            regen_log=regen_log,
            header="pnpm install",
        )
    ):
        return False
    if (
        "Cargo.lock" in conflicts
        and shutil.which("cargo")
        and not _run_lock_regen_step(
            ["cargo", "generate-lockfile"],
            "Cargo.lock",
            root=root,
            regen_log=regen_log,
            header="cargo generate-lockfile",
        )
    ):
        return False
    return not (
        "package-lock.json" in conflicts
        and shutil.which("npm")
        and has_pkg
        and not _run_lock_regen_step(
            ["npm", "install", "--package-lock-only"],
            "package-lock.json",
            root=root,
            regen_log=regen_log,
        )
    )


def _try_regen_locks(conflicts: list[str], log: Path) -> bool:
    """Return True if merge completed after lockfile-only regen."""
    if not conflicts or any(c not in _LOCKFILES for c in conflicts):
        return False
    root = Path(repo_root())
    for path in conflicts:
        run_git(["checkout", "--ours", "--", path], check=False)
        run_git(["add", "--", path], check=False)
    with log.open("a", encoding="utf-8") as regen_log:
        if not _regen_lockfiles_for_conflicts(conflicts, root, regen_log):
            return False
    if _conflict_paths():
        return False
    if (root / ".git" / "MERGE_HEAD").exists() or (
        root / ".git" / "MERGE_MSG"
    ).exists():
        return run_git(["commit", "--no-edit"], check=False).returncode == 0
    return True


def _abort_merge() -> None:
    run_git(["merge", "--abort"], check=False)


def _run_verify(verify_cmd: str, log: Path) -> int:
    with log.open("w", encoding="utf-8") as fh:
        fh.write(f"# verify: {verify_cmd}\n")
        fh.flush()
        proc = subprocess.run(
            verify_cmd,
            shell=True,
            cwd=repo_root(),
            stdout=fh,
            stderr=subprocess.STDOUT,
            check=False,
        )
    return proc.returncode


def _delete_remote(branch: str) -> bool:
    result = run_git(["push", "origin", "--delete", branch], check=False)
    return result.returncode == 0


def _safe_slug(branch: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", branch)[:_MAX_SLUG_LEN]
