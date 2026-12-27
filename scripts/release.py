#!/usr/bin/env python3
"""Maintainer front-end for .github/workflows/release-control.yml."""

from __future__ import annotations

import argparse
import contextlib
import functools
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from release_branches import (  # noqa: E402
    RELEASE_VERSION_PATTERN,
    WORKFLOW,
    GhError,
    GhRunner,
    GitError,
    GitRunner,
    default_branch,
    die,
    emit,
    has_workflow_at,
    list_release_branches,
    lowest_open_release,
    require_gh,
    sorted_release_branches,
    validate_hotfix_branch_name,
    validate_release_branch_name,
    workflow_ref_for,
)
from validate_plugin_versions import REPO_ROOT  # noqa: E402

PROG = "release"


def usage() -> str:
    return """Maintainer front-end for .github/workflows/release-control.yml.
Dispatches via gh; does not bump versions locally (CI owns that).

Usage:
  release.py <command> [args] [flags]

Commands:
  open [release/X.Y]       Set train to X.Y.0-rc-1 (default: lowest open release/*)
  rc [release/X.Y]         Tick RC (default: lowest open release/*)
  promote [release/X.Y]    Set train to stable X.Y.0 on its branch, before the
                           PR to master (default: lowest open release/*)
  hotfix <hotfix/X.Y.Z>    Set X.Y.Z on the hotfix branch (automatic on create)
  next-minor [VERSION]     Print next minor train (CI helper; optional version)
  seed <X.Y>               Create+push release/X.Y from master, then open
  active                   Print the lowest open release/* branch
  watch                    Watch the latest release-control run
  status                   Active release/* branches + recent workflow runs

Merging the release/* or hotfix/* PR into master publishes the GitHub release.

When a release branch is omitted, the script picks the lowest semver among
remote heads matching release/N.N (e.g. release/0.1 before release/0.2).

Flags:
  --ref <branch>           Branch whose workflow YAML to run
  --repo <owner/name>      Override gh repo (default: cwd origin)
  --yes                    Skip seed confirmation
  -h, --help               Show this help"""


def resolve_branch_arg(kind: str, branch: str | None, branches: list[str]) -> str:
    if not branch:
        if kind == "release":
            return lowest_open_release(branches, prog=PROG)
        die("hotfix branch required (e.g. hotfix/0.1.1)", prog=PROG)
    if kind == "release":
        validate_release_branch_name(branch, prog=PROG)
    else:
        validate_hotfix_branch_name(branch, prog=PROG)
    return branch


def dispatch(
    gh: GhRunner,
    git: GitRunner,
    *,
    repo_root: Path,
    branches: list[str],
    action: str,
    branch: str | None = None,
    version: str | None = None,
    ref_override: str | None,
    default_branch_name: str,
) -> None:
    run_ref = workflow_ref_for(
        git,
        branches,
        repo_root=repo_root,
        ref_override=ref_override,
        target=branch,
        default_branch_name=default_branch_name,
        prog=PROG,
    )
    args = ["workflow", "run", WORKFLOW, "--ref", run_ref, "-f", f"action={action}"]
    if branch:
        args.extend(["-f", f"branch={branch}"])
    if version:
        args.extend(["-f", f"version={version}"])
    gh.run(args)
    emit("status=dispatched", f"action={action}")
    if branch:
        emit(f"branch={branch}")
    if version:
        emit(f"version={version}")
    emit(f"ref={run_ref}")
    emit("hint=run: just release watch")


def _dispatch_for_branch_arg(
    gh: GhRunner,
    git: GitRunner,
    *,
    action: str,
    kind: str,
    repo_root: Path,
    branches: list[str],
    branch_arg: str | None,
    ref_override: str | None,
    default_branch_name: str,
) -> None:
    branch = resolve_branch_arg(kind, branch_arg, branches)
    dispatch(
        gh,
        git,
        repo_root=repo_root,
        branches=branches,
        action=action,
        branch=branch,
        ref_override=ref_override,
        default_branch_name=default_branch_name,
    )


cmd_open = functools.partial(_dispatch_for_branch_arg, action="open", kind="release")
cmd_rc = functools.partial(_dispatch_for_branch_arg, action="rc", kind="release")
cmd_promote = functools.partial(
    _dispatch_for_branch_arg, action="promote", kind="release"
)
cmd_hotfix = functools.partial(_dispatch_for_branch_arg, action="hotfix", kind="hotfix")


def cmd_next_minor(
    gh: GhRunner,
    git: GitRunner,
    *,
    repo_root: Path,
    branches: list[str],
    version: str | None,
    ref_override: str | None,
    default_branch_name: str,
) -> None:
    dispatch(
        gh,
        git,
        repo_root=repo_root,
        branches=branches,
        action="next-minor",
        version=version,
        ref_override=ref_override,
        default_branch_name=default_branch_name,
    )


def _validated_seed_branch(gh: GhRunner, version: str | None) -> str:
    if not version:
        die("usage: release.py seed <X.Y>", prog=PROG)
    if not RELEASE_VERSION_PATTERN.fullmatch(version):
        die(f"seed version must be N.N, got: {version}", prog=PROG)
    branch = f"release/{version}"
    with contextlib.suppress(GhError):
        gh.run(["api", f"repos/{{owner}}/{{repo}}/branches/{branch}", "--silent"])
        die(f"branch already exists on remote: {branch}", prog=PROG)
    return branch


def _confirm_seed(
    branch: str, default_branch_name: str, input_fn: Callable[[str], str]
) -> None:
    prompt = (
        f"Create and push {branch} from origin/{default_branch_name}, "
        "then dispatch open? [y/N] "
    )
    if input_fn(prompt).lower() not in {"y", "yes"}:
        die("aborted", prog=PROG)


def _create_seed_branch(
    git: GitRunner, repo_root: Path, branch: str, default_branch_name: str
) -> None:
    git.run(["fetch", "origin", default_branch_name], cwd=repo_root)
    try:
        git.run(["branch", branch, f"origin/{default_branch_name}"], cwd=repo_root)
    except GitError:
        git.run(
            ["branch", "-f", branch, f"origin/{default_branch_name}"], cwd=repo_root
        )
    git.run(["push", "-u", "origin", branch], cwd=repo_root)


def cmd_seed(
    gh: GhRunner,
    git: GitRunner,
    *,
    repo_root: Path,
    branches: list[str],
    version: str | None,
    ref_override: str | None,
    default_branch_name: str,
    yes: bool,
    input_fn: Callable[[str], str],
) -> None:
    branch = _validated_seed_branch(gh, version)
    if not yes:
        _confirm_seed(branch, default_branch_name, input_fn)
    _create_seed_branch(git, repo_root, branch, default_branch_name)

    effective_ref = ref_override
    if not effective_ref and has_workflow_at(git, repo_root, f"origin/{branch}"):
        effective_ref = branch

    dispatch(
        gh,
        git,
        repo_root=repo_root,
        branches=branches,
        action="open",
        branch=branch,
        ref_override=effective_ref,
        default_branch_name=default_branch_name,
    )
    emit(f"seeded={branch}", f"from={default_branch_name}")


def cmd_watch(gh: GhRunner) -> None:
    run_id = gh.run(
        [
            "run",
            "list",
            "--workflow",
            WORKFLOW,
            "--limit",
            "1",
            "--json",
            "databaseId",
            "--jq",
            ".[0].databaseId // empty",
        ]
    )
    if not run_id.strip():
        die("no release-control runs found", prog=PROG)
    emit(f"run_id={run_id.strip()}")
    gh.run(["run", "watch", run_id.strip(), "--exit-status"])


def cmd_active(branches: list[str]) -> None:
    emit(f"branch={lowest_open_release(branches, prog=PROG)}")


def cmd_status(gh: GhRunner, branches: list[str]) -> None:
    emit("=== active release branches ===")
    ordered = sorted_release_branches(branches)
    for branch in ordered:
        emit(branch)
    if ordered:
        emit(f"lowest={ordered[0]}")
    emit("")
    emit("=== recent release-control runs ===")
    print(gh.run(["run", "list", "--workflow", WORKFLOW, "--limit", "8"]))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("-h", "--help", action="store_true")
    parser.add_argument("--ref")
    parser.add_argument("--repo")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("command", nargs="?")
    parser.add_argument("args", nargs="*")
    return parser.parse_args(argv)


def _build_handlers(
    ns: argparse.Namespace,
    gh: GhRunner,
    git: GitRunner,
    branches: list[str],
) -> dict[str, Callable[[], None]]:
    arg0 = ns.args[0] if ns.args else None
    common: dict[str, Any] = {
        "repo_root": REPO_ROOT,
        "branches": branches,
        "ref_override": ns.ref,
        "default_branch_name": default_branch(gh),
    }
    return {
        "open": lambda: cmd_open(gh, git, branch_arg=arg0, **common),
        "rc": lambda: cmd_rc(gh, git, branch_arg=arg0, **common),
        "promote": lambda: cmd_promote(gh, git, branch_arg=arg0, **common),
        "hotfix": lambda: cmd_hotfix(gh, git, branch_arg=arg0, **common),
        "next-minor": lambda: cmd_next_minor(gh, git, version=arg0, **common),
        "seed": lambda: cmd_seed(
            gh, git, version=arg0, yes=ns.yes, input_fn=input, **common
        ),
        "active": lambda: cmd_active(branches),
        "watch": lambda: cmd_watch(gh),
        "status": lambda: cmd_status(gh, branches),
    }


def main(argv: list[str] | None = None) -> int:
    ns = parse_args(argv)
    if ns.help or not ns.command:
        print(usage())
        return 0 if ns.help else 2

    gh = GhRunner(ns.repo)
    git = GitRunner()
    require_gh(gh, prog=PROG)
    branches = list_release_branches(gh, git, REPO_ROOT)
    handler = _build_handlers(ns, gh, git, branches).get(ns.command)
    if handler is None:
        die(f"unknown command: {ns.command} (see --help)", prog=PROG)
    handler()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
