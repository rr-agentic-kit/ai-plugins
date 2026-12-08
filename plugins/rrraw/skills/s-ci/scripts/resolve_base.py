from __future__ import annotations

import argparse
import json

import emit
from errors import GhError, GitError, GlabError
from forge import detect
from gh import default_gh
from gitutil import (
    closest_origin_base,
    current_branch,
    is_integration_branch,
    merge_base_refs,
    opened_mrs_for_branch,
    origin_ref_for_base,
    remote_ref,
    require_worktree,
    resolve_integration_base,
    run_git,
    short_remote_branch,
)
from glab import default_glab

COMMAND = "resolve-base"


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser(
        COMMAND,
        help="Resolve the base branch and merge base for a local diff",
        description="Result keys: base_branch, base_ref, merge_base, source",
    )
    parser.add_argument("--base", help="Explicit base branch (wins)")
    parser.set_defaults(handler=_handler)


def _open_request_target(branch: str) -> str | None:
    """Target branch of the open PR/MR for ``branch``; ``None`` on any miss."""
    try:
        forge = detect().forge
        if forge == "github":
            raw = default_gh().cli(
                ["pr", "view", branch, "--json", "baseRefName,state"]
            )
            payload = json.loads(raw)
            if payload.get("state") != "OPEN":
                return None
            return payload.get("baseRefName") or None
        if forge == "gitlab":
            mrs = opened_mrs_for_branch(default_glab(), branch)
            return mrs[0].get("target_branch") if mrs else None
    except FileNotFoundError, GitError, GhError, GlabError, json.JSONDecodeError:
        return None
    return None


def _has_origin_branch(short: str) -> bool:
    ref = origin_ref_for_base(short)
    return run_git(["rev-parse", "--verify", "-q", ref], check=False).returncode == 0


def _resolve(explicit: str | None) -> tuple[str, str]:
    """Return ``(short base branch, source)``."""
    if explicit and explicit.strip():
        return short_remote_branch(explicit), "explicit"
    try:
        branch: str | None = current_branch()
    except GitError:
        branch = None
    if branch:
        target = _open_request_target(branch)
        if target:
            return target, "pr"
        if is_integration_branch(branch) and _has_origin_branch(branch):
            return branch, "self"
    closest = closest_origin_base(exclude_short=branch)
    if closest:
        return closest, "detected"
    return short_remote_branch(resolve_integration_base()), "trunk"


def _run(args: argparse.Namespace) -> int:
    require_worktree()
    run_git(["fetch", "origin"], check=False)
    base_branch, source = _resolve(args.base)
    base_ref = remote_ref("origin", base_branch)
    return emit.succeed(
        COMMAND,
        {
            "base_branch": base_branch,
            "base_ref": base_ref,
            "merge_base": merge_base_refs(base_ref, "HEAD"),
            "source": source,
        },
    )


def _handler(args: argparse.Namespace) -> int:
    return emit.run_guarded(COMMAND, lambda: _run(args))
