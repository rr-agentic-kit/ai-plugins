"""GitHub backend dispatcher, pipeline debugger, and PR add-preflight."""

from __future__ import annotations

from argparse import Namespace

import emit
from errors import GhError, GitError
from gh import GhClient, default_gh
from github_pipeline import _debug_pipeline as _pipe_debug_pipeline
from github_pr import (
    _ci_preflight as _pr_ci_preflight,
)
from github_pr import (
    _ensure_instructions as _ensure_instructions,
)
from github_pr import (
    _inline_anchors as _pr_inline_anchors,
)
from github_pr import (
    _pre_merge as _pr_pre_merge,
)
from github_pr import (
    _review_submit as _pr_review_submit,
)
from github_security import (
    _code_quality as _code_quality,
)
from github_security import (
    _pending as _pending,
)
from github_security import (
    _security as _security,
)
from github_security import (
    _skip_threads as _sec_skip_threads,
)
from gitutil import current_branch, repo_root, resolve_pr_base

_RUN_FIELDS = "databaseId,status,conclusion,url,displayTitle,headSha"


def _debug_pipeline(client: GhClient, args: Namespace) -> int:
    return _pipe_debug_pipeline(client, args, current_branch_fn=current_branch)


def _skip_threads(client: GhClient, args: Namespace) -> int:
    return _sec_skip_threads(client, args, pr_number_fn=_pr_number)


def _ci_preflight(client: GhClient, args: Namespace) -> int:
    return _pr_ci_preflight(client, args, pr_number_fn=_pr_number)


def _inline_anchors(client: GhClient, args: Namespace) -> int:
    return _pr_inline_anchors(client, args, pr_number_fn=_pr_number)


def _pre_merge(client: GhClient, args: Namespace) -> int:
    return _pr_pre_merge(client, args, pr_number_fn=_pr_number)


def _review_submit(client: GhClient, args: Namespace) -> int:
    return _pr_review_submit(client, args, pr_number_fn=_pr_number)


def dispatch(args: Namespace) -> int:
    command = args.command
    handlers = {
        "debug-pipeline": lambda c: _debug_pipeline(c, args),
        "code-quality-reports": _code_quality,
        "pipeline-security-reports": _security,
        "mr-skip-threads": lambda c: _skip_threads(c, args),
        "mr-add-preflight": lambda c: _add_preflight(c, args),
        "mr-ensure-review-instructions": lambda c: _ensure_instructions(c, args),
        "mr-ci-review-preflight": lambda c: _ci_preflight(c, args),
        "mr-inline-anchors": lambda c: _inline_anchors(c, args),
        "mr-review-submit": lambda c: _review_submit(c, args),
        "pending-reviews": _pending,
        "pre-merge-status": lambda c: _pre_merge(c, args),
    }
    handler = handlers.get(command)
    if handler is None:
        return emit.fail(command, "unknown_command", command)
    return emit.run_guarded(command, lambda: handler(default_gh()))


def _gh_no_open_pr(exc: GhError) -> bool:
    """True when gh pr view failed because the branch has no open PR."""
    text = f"{exc} {exc.stderr}".lower()
    return "no pull requests found" in text


def _pr_number(client: GhClient, explicit: str | None) -> str:
    if explicit:
        return str(explicit)
    branch = current_branch()
    raw = client.cli(["pr", "view", branch, "--json", "number", "--jq", ".number"])
    number = raw.strip()
    if not number:
        raise GitError(f"no open pull request for branch: {branch}")
    return number


def _add_preflight(client: GhClient, args: Namespace) -> int:
    repo_root()
    branch = getattr(args, "branch_name", None) or current_branch()
    base_branch = resolve_pr_base(getattr(args, "base", None))
    try:
        url = client.cli(
            ["pr", "view", branch, "--json", "url", "--jq", ".url"]
        ).strip()
        if url:
            return emit.succeed(
                "mr-add-preflight",
                {
                    "status": "exists",
                    "mr_url": url,
                    "base_branch": base_branch,
                    "message": "PR already exists",
                },
            )
    except GhError as exc:
        if not _gh_no_open_pr(exc):
            raise
    return emit.succeed(
        "mr-add-preflight",
        {
            "status": "ready_create",
            "message": "no open PR for branch",
            "upstream": branch,
            "base_branch": base_branch,
        },
    )
