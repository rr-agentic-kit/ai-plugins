from __future__ import annotations

import subprocess
from typing import Any
from urllib.parse import quote

from errors import GitError
from glab import GLAB_SINGLE_PAGE, GlabClient

DEFAULT_LOCAL_BRANCHES = ("master", "main")
DEFAULT_INTEGRATION_BRANCHES = ("origin/master", "origin/main")
CHERRY_SAMPLE_LOG_LINES = 3
OPEN_MR_QUERY = (
    "projects/:fullpath/merge_requests?source_branch={encoded}"
    f"&state=opened&per_page={GLAB_SINGLE_PAGE}"
)


def require_worktree() -> None:
    result = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or result.stdout.strip() != "true":
        raise GitError("not a git repository")


def current_branch() -> str:
    result = subprocess.run(
        ["git", "branch", "--show-current"],
        capture_output=True,
        text=True,
        check=False,
    )
    branch = result.stdout.strip()
    if result.returncode != 0 or not branch:
        raise GitError("could not determine current branch")
    return branch


def repo_root() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise GitError("not a git repository")
    return result.stdout.strip()


def opened_mrs_for_branch(glab: GlabClient, branch: str) -> list[Any]:
    encoded = quote(branch, safe="")
    mrs = glab.api(OPEN_MR_QUERY.format(encoded=encoded))
    return mrs if isinstance(mrs, list) else []


def open_mr_iid_for_branch(glab: GlabClient, branch: str) -> str:
    mrs = opened_mrs_for_branch(glab, branch)
    if not mrs:
        raise GitError(f"no open merge request found for branch: {branch}")
    iid = mrs[0].get("iid")
    if iid is None:
        raise GitError(f"no open merge request found for branch: {branch}")
    return str(iid)


def run_git(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=check
        )
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.strip() if exc.stderr else f"git {' '.join(args)} failed"
        raise GitError(detail) from exc


def upstream_abbrev_ref() -> str | None:
    result = run_git(["rev-parse", "--abbrev-ref", "@{upstream}"], check=False)
    if result.returncode != 0:
        return None
    upstream = result.stdout.strip()
    return upstream or None


def git_output(args: list[str]) -> str:
    result = run_git(args, check=False)
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout.strip()


def staged_hint() -> str:
    staged = run_git(["diff", "--cached", "--quiet"], check=False).returncode != 0
    unstaged = run_git(["diff", "--quiet"], check=False).returncode != 0
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=False,
    )
    has_untracked = bool(untracked.stdout.strip())
    if not staged and (unstaged or has_untracked):
        return "all_unstaged"
    if staged and not unstaged and not has_untracked:
        return "all_staged"
    return "partial"


def has_uncommitted_changes() -> bool:
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(result.stdout.strip())


def resolve_integration_base(*, fetch: bool = True) -> str:
    if fetch:
        run_git(["fetch", "origin"], check=False)
    for candidate in DEFAULT_INTEGRATION_BRANCHES:
        if (
            run_git(["rev-parse", "--verify", "-q", candidate], check=False).returncode
            == 0
        ):
            return candidate
    raise GitError("neither origin/master nor origin/main exists after fetch")


def short_remote_branch(ref: str) -> str:
    name = ref.strip()
    if name.startswith("origin/"):
        return name.removeprefix("origin/")
    return name


def origin_ref_for_base(base_branch: str) -> str:
    return f"origin/{short_remote_branch(base_branch)}"


def _origin_branch_shorts(*, exclude_short: str | None) -> list[str]:
    result = run_git(
        ["for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/"],
        check=False,
    )
    if result.returncode != 0:
        return []
    tips: list[str] = []
    for line in result.stdout.splitlines():
        ref = line.strip()
        if not ref or ref == "origin/HEAD":
            continue
        short = short_remote_branch(ref)
        if short == "HEAD" or (exclude_short and short == exclude_short):
            continue
        tips.append(short)
    return tips


def is_integration_branch(short: str) -> bool:
    return short in (*DEFAULT_LOCAL_BRANCHES, "develop") or short.startswith("release/")


def _name_rank(short: str) -> int:
    if short.startswith("release/"):
        return 0
    if short == "develop":
        return 1
    return 2 if short in DEFAULT_LOCAL_BRANCHES else 3


def _base_distance(short: str, head: str) -> tuple[int, int, int, str] | None:
    """Sort key for ``origin/<short>`` as base of ``head``; ``None`` if not eligible.

    Eligible: ancestors of ``head``, plus integration branches that have advanced
    past the fork point. Other diverged branches are siblings, never bases.
    """
    ref = f"origin/{short}"
    if run_git(["merge-base", ref, head], check=False).returncode != 0:
        return None
    counts = git_output(["rev-list", "--left-right", "--count", f"{ref}...{head}"])
    behind, ahead = (int(part) for part in counts.split())
    is_ancestor = (
        run_git(["merge-base", "--is-ancestor", ref, head], check=False).returncode == 0
    )
    if not is_ancestor and not is_integration_branch(short):
        return None
    return ahead, behind, _name_rank(short), short


def closest_origin_base(*, exclude_short: str | None, head: str = "HEAD") -> str | None:
    keys = (
        _base_distance(short, head)
        for short in _origin_branch_shorts(exclude_short=exclude_short)
    )
    best = min((key for key in keys if key is not None), default=None)
    return None if best is None else best[-1]


def resolve_pr_base(explicit: str | None = None) -> str:
    """Resolve PR/MR merge-target short branch name (no ``origin/`` prefix).

    Order: explicit invoke/handoff → :func:`closest_origin_base` → trunk via
    :func:`resolve_integration_base`. Never silently retarget a non-trunk base
    to main/master.
    """
    if explicit and explicit.strip():
        return short_remote_branch(explicit)

    run_git(["fetch", "origin"], check=False)
    current: str | None
    try:
        current = current_branch()
    except GitError:
        current = None

    closest = closest_origin_base(exclude_short=current)
    if closest is not None:
        return closest

    return short_remote_branch(resolve_integration_base())


def fetch_remote_branches(remote: str, *branches: str) -> None:
    if not branches:
        return
    run_git(["fetch", remote, *branches])


def remote_ref(remote: str, branch: str) -> str:
    ref = f"{remote}/{branch}"
    if run_git(["rev-parse", "--verify", "-q", ref], check=False).returncode != 0:
        raise GitError(f"remote ref does not exist: {ref}")
    return ref


def merge_base_refs(left: str, right: str) -> str:
    return git_output(["merge-base", left, right])


def diff_name_only(base_sha: str, head_ref: str) -> list[str]:
    out = git_output(["diff", "--name-only", f"{base_sha}..{head_ref}"])
    return [path for path in out.splitlines() if path.strip()]


def already_merged(integration_base: str) -> tuple[bool, str]:
    if (
        run_git(
            ["merge-base", "--is-ancestor", "HEAD", integration_base], check=False
        ).returncode
        == 0
    ):
        return True, f"ancestor: HEAD is ancestor of {integration_base}"
    range_count = git_output(["rev-list", "--count", f"{integration_base}..HEAD"])
    if int(range_count) <= 0:
        return False, ""
    cherry = run_git(["cherry", integration_base, "HEAD"], check=False).stdout
    if cherry.strip():
        non_equiv = sum(1 for line in cherry.splitlines() if line.startswith("+"))
        if non_equiv == 0:
            sample = run_git(
                ["log", "--oneline", f"{integration_base}..HEAD"], check=False
            ).stdout
            sample_line = ";".join(sample.splitlines()[:CHERRY_SAMPLE_LOG_LINES])
            return True, f"all-cherry-equivalent: sample={sample_line}"
    return False, ""
