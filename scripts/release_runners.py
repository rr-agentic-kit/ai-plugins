#!/usr/bin/env python3
"""Subprocess runners and CLI helpers for release scripts."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn


class GhError(RuntimeError):
    """``gh`` subprocess failed."""


class GitError(RuntimeError):
    """``git`` subprocess failed."""


def die(message: str, *, prog: str = "release_branches", code: int = 1) -> NoReturn:
    print(f"{prog}: {message}", file=sys.stderr)
    raise SystemExit(code)


def emit(*lines: str) -> None:
    for line in lines:
        print(line)


class GhRunner:
    def __init__(self, repo: str | None = None) -> None:
        self._default_repo = repo

    def run(self, args: Sequence[str], *, repo: str | None = None) -> str:
        cmd = ["gh"]
        effective_repo = repo if repo is not None else self._default_repo
        if effective_repo:
            cmd.extend(["--repo", effective_repo])
        cmd.extend(args)
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip()
            raise GhError(detail or f"gh exited {result.returncode}")
        return result.stdout.rstrip("\n")


_ALLOWED_GIT_SUBCOMMANDS_MAP = {
    name: name
    for name in (
        "branch",
        "cat-file",
        "checkout",
        "fetch",
        "ls-remote",
        "push",
        "rev-parse",
        "show-ref",
    )
}
_ALLOWED_GIT_SUBCOMMANDS = frozenset(_ALLOWED_GIT_SUBCOMMANDS_MAP)

# Only flags used by in-repo GitRunner call sites (CWE-88 / S8705).
_ALLOWED_GIT_FLAGS_MAP = {
    name: name
    for name in (
        "--",
        "-b",
        "-e",
        "-f",
        "-u",
        "--abbrev-ref",
        "--exit-code",
        "--heads",
        "--no-track",
        "--quiet",
        "--verify",
    )
}
# Branch names, remotes, refs, rev:path, and globs like release/*.
_SAFE_GIT_VALUE = re.compile(
    r"^(?:HEAD(?::[^\x00\s]+)?|[A-Za-z0-9][A-Za-z0-9._/@%+*:~^-]*)$"
)


def _sanitize_git_argv(args: Sequence[str]) -> list[str]:
    """Build argv from allowlists so LLM-supplied tokens cannot inject options."""
    if not args:
        raise GitError("empty git argv")
    subcommand = args[0]
    if subcommand not in _ALLOWED_GIT_SUBCOMMANDS:
        raise GitError(f"disallowed git subcommand: {subcommand!r}")
    # Map through allowlists so tokens are allowlist-derived, not caller-tainted.
    safe: list[str] = [_ALLOWED_GIT_SUBCOMMANDS_MAP[subcommand]]
    for arg in args[1:]:
        if not arg or "\x00" in arg or "\n" in arg or "\r" in arg or " " in arg:
            raise GitError(f"unsafe git argument: {arg!r}")
        if arg.startswith("-"):
            if arg not in _ALLOWED_GIT_FLAGS_MAP:
                raise GitError(f"disallowed git flag: {arg!r}")
            safe.append(_ALLOWED_GIT_FLAGS_MAP[arg])
            continue
        match = _SAFE_GIT_VALUE.fullmatch(arg)
        if match is None:
            raise GitError(f"unsafe git argument: {arg!r}")
        safe.append(match.group(0))
    return safe


class GitRunner:
    def run(self, args: Sequence[str], *, cwd: Path) -> str:
        safe_args = _sanitize_git_argv(args)
        git_bin = shutil.which("git")
        if git_bin is None:
            raise GitError("git not found on PATH")
        cmd = [git_bin, "-C", str(cwd.resolve()), *safe_args]
        result = subprocess.run(
            cmd, capture_output=True, text=True, check=False, shell=False
        )
        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip()
            raise GitError(detail or f"git exited {result.returncode}")
        return result.stdout.rstrip("\n")


def require_gh(gh: GhRunner, *, prog: str = "release") -> None:
    if not shutil.which("gh"):
        die("gh not found on PATH", prog=prog)
    try:
        gh.run(["auth", "status", "-h", "github.com"])
    except GhError:
        die("gh not authenticated (gh auth login)", prog=prog)
