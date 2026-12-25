#!/usr/bin/env python3
"""Shared release branch discovery, validation, and subprocess ports."""

from __future__ import annotations

import contextlib
import re
import shutil as shutil
import subprocess as subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from packaging.version import Version

from ci_release_control import parse_hotfix_branch, parse_release_branch
from release_runners import (
    GhError as GhError,
)
from release_runners import (
    GhRunner as GhRunner,
)
from release_runners import (
    GitError as GitError,
)
from release_runners import (
    GitRunner as GitRunner,
)
from release_runners import (
    _sanitize_git_argv as _sanitize_git_argv,
)
from release_runners import (
    die as die,
)
from release_runners import (
    emit as emit,
)
from release_runners import (
    require_gh as require_gh,
)

# Re-exports: used through this module, not inside it.
__all__ = [
    "_sanitize_git_argv",
    "emit",
    "require_gh",
]

RELEASE_PREFIX = "release/"
HOTFIX_PREFIX = "hotfix/"

RELEASE_HEAD_PATTERN = re.compile(rf"^{re.escape(RELEASE_PREFIX)}\d+\.\d+\.0$")
SEED_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.0$")
RELEASE_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.0$")
HOTFIX_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.[1-9]\d*$")

RESERVED_BRANCH_NAMES = frozenset({"master", "main"})
RESERVED_BRANCH_PREFIXES = (RELEASE_PREFIX, HOTFIX_PREFIX)
RESERVED_PR_HEADS = frozenset({"HEAD", "master", "main"})

WORKFLOW = "release-control.yml"


def validate_release_branch_name(
    branch: str, *, prog: str = "release_branches"
) -> None:
    if not branch.startswith(RELEASE_PREFIX):
        die(f"expected release/X.Y.0, got: {branch}", prog=prog)
    ver = branch.removeprefix(RELEASE_PREFIX)
    if not RELEASE_VERSION_PATTERN.fullmatch(ver):
        die(f"release branch must be N.N.0, got: {branch}", prog=prog)


def validate_hotfix_branch_name(branch: str, *, prog: str = "release_branches") -> None:
    if not branch.startswith(HOTFIX_PREFIX):
        die(f"expected hotfix/X.Y.Z, got: {branch}", prog=prog)
    ver = branch.removeprefix(HOTFIX_PREFIX)
    if not HOTFIX_VERSION_PATTERN.fullmatch(ver):
        die(f"hotfix patch must be > 0, got: {branch}", prog=prog)


def parse_release_version(branch: str) -> str:
    try:
        return parse_release_branch(branch)
    except ValueError as exc:
        message = str(exc)
        if "not a release branch" in message:
            die(f"expected release/X.Y.0, got: {branch}")
        if "must end in .0" in message:
            die(f"release branch must be N.N.0, got: {branch}")
        die(message)


def parse_hotfix_version(branch: str) -> str:
    try:
        return parse_hotfix_branch(branch)
    except ValueError as exc:
        message = str(exc)
        if "not a hotfix branch" in message:
            die(f"expected hotfix/X.Y.Z, got: {branch}")
        if "patch must be > 0" in message:
            die(f"hotfix patch must be > 0, got: {branch}")
        die(message)


def sorted_release_branches(branches: Sequence[str]) -> list[str]:
    release_only = [name for name in branches if RELEASE_HEAD_PATTERN.match(name)]
    return sorted(
        release_only, key=lambda name: Version(name.removeprefix(RELEASE_PREFIX))
    )


def lowest_open_release(
    branches: Sequence[str], *, prog: str = "release_branches"
) -> str:
    ordered = sorted_release_branches(branches)
    if not ordered:
        die("no open release/N.N.0 branches on remote", prog=prog)
    return ordered[0]


def _prompt_release_branch(ordered: list[str], input_fn: Callable[[str], str]) -> str:
    print("Multiple release trains open. Select base:", file=sys.stderr)
    for index, branch in enumerate(ordered, start=1):
        print(f"  {index}) {branch}", file=sys.stderr)
    while True:
        choice = input_fn(f"Choice [1-{len(ordered)}]: ")
        if choice.isdigit() and 1 <= int(choice) <= len(ordered):
            return ordered[int(choice) - 1]
        print("Invalid choice.", file=sys.stderr)


def pick_release_branch(
    branches: Sequence[str],
    explicit: str | None = None,
    *,
    input_fn: Callable[[str], str] = input,
    is_tty: bool | None = None,
    prog: str = "release_branches",
) -> str:
    if explicit:
        validate_release_branch_name(explicit, prog=prog)
        return explicit

    ordered = sorted_release_branches(branches)
    if not ordered:
        die("no open release/N.N.0 branches on remote", prog=prog)
    if len(ordered) == 1:
        return ordered[0]

    tty = is_tty if is_tty is not None else sys.stdin.isatty()
    if not tty:
        open_list = " ".join(ordered)
        die(
            "multiple release branches open; pass --base <release/X.Y.0> "
            f"(non-interactive). open: {open_list}",
            prog=prog,
        )
    return _prompt_release_branch(ordered, input_fn)


def is_reserved_branch_name(name: str) -> bool:
    if name in RESERVED_BRANCH_NAMES:
        return True
    return any(name.startswith(prefix) for prefix in RESERVED_BRANCH_PREFIXES)


def is_reserved_pr_head(head: str) -> bool:
    if head in RESERVED_PR_HEADS:
        return True
    return any(head.startswith(prefix) for prefix in RESERVED_BRANCH_PREFIXES)


def _list_release_branches_via_gh(gh: GhRunner) -> list[str]:
    try:
        output = gh.run(
            [
                "api",
                "repos/{owner}/{repo}/branches",
                "--paginate",
                "--jq",
                r'.[] | select(.name | test("^release/[0-9]+\\.[0-9]+\\.0$")) | .name',
            ]
        )
    except GhError:
        return []
    return [line for line in output.splitlines() if line.strip()]


def list_release_branches(
    gh: GhRunner,
    git: GitRunner,
    repo_root: Path,
) -> list[str]:
    via_gh = _list_release_branches_via_gh(gh)
    if via_gh:
        return via_gh

    try:
        output = git.run(["ls-remote", "--heads", "origin", "release/*"], cwd=repo_root)
    except GitError:
        return []

    names: list[str] = []
    for line in output.splitlines():
        if not line.strip():
            continue
        ref = line.split()[-1].removeprefix("refs/heads/")
        if RELEASE_HEAD_PATTERN.match(ref):
            names.append(ref)
    return names


def default_branch(gh: GhRunner) -> str:
    try:
        name = gh.run(
            [
                "repo",
                "view",
                "--json",
                "defaultBranchRef",
                "--jq",
                ".defaultBranchRef.name",
            ]
        )
        if name.strip():
            return name.strip()
    except GhError:
        pass  # fall back to master when gh repo view is unavailable
    return "master"


def fetch_optional(git: GitRunner, repo_root: Path, ref: str) -> None:
    with contextlib.suppress(GitError):
        git.run(["fetch", "origin", ref], cwd=repo_root)


def has_workflow_at(
    git: GitRunner, repo_root: Path, rev: str, workflow: str = WORKFLOW
) -> bool:
    try:
        git.run(
            ["cat-file", "-e", f"{rev}:.github/workflows/{workflow}"], cwd=repo_root
        )
        return True
    except GitError:
        return False


def workflow_ref_for(
    git: GitRunner,
    branches: Sequence[str],
    *,
    repo_root: Path,
    ref_override: str | None,
    target: str | None,
    default_branch_name: str,
    prog: str = "release",
) -> str:
    if ref_override:
        return ref_override

    fetch_optional(git, repo_root, default_branch_name)
    if has_workflow_at(git, repo_root, f"origin/{default_branch_name}"):
        return default_branch_name

    if target:
        fetch_optional(git, repo_root, target)
        if has_workflow_at(git, repo_root, f"origin/{target}"):
            return target

    lowest = lowest_open_release(branches, prog=prog)
    fetch_optional(git, repo_root, lowest)
    if has_workflow_at(git, repo_root, f"origin/{lowest}"):
        return lowest

    die(f"no branch has .github/workflows/{WORKFLOW}; pass --ref <branch>", prog=prog)
