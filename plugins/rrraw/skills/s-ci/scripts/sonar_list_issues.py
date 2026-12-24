"""List SonarQube issues via sonarqube-cli (forge-agnostic)."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess as subprocess
from pathlib import Path
from typing import Any

import emit
from errors import GhError, GitError, GlabError
from forge import detect
from gh import default_gh
from gitutil import current_branch, open_mr_iid_for_branch, repo_root
from glab import default_glab
from sonar_api import _MAX_PAGES as _MAX_PAGES
from sonar_api import _PAGE_SIZE as _PAGE_SIZE
from sonar_api import _build_api_search_params as _build_api_search_params
from sonar_api import _fetch_issues as _fetch_issues
from sonar_api import _run_sonar_api_search as _api_search
from sonar_api import _run_sonar_list as _run_sonar_list
from sonar_reshape import (
    _PROJECT_KEY_RE,
    _PROPS_NAME,
    SonarError,
    _discover_properties_files,
    _project_key_from_properties,
    _property,
)
from sonar_reshape import _component_file as _component_file
from sonar_reshape import _normalize_issue as _normalize_issue
from sonar_reshape import lean_reshape as lean_reshape

COMMAND = "sonar-list-issues"
_BRANCH_RE = re.compile(r"^[a-zA-Z0-9_\-\./]+$")
_ORG_RE = re.compile(r"^[a-zA-Z0-9_\-\.]+$")
_SCOPES = ("overall", "new-code")


def _run_sonar_api_search(**kwargs: Any) -> tuple[list[dict[str, Any]], int]:
    kwargs.setdefault("page_size", _PAGE_SIZE)
    return _api_search(**kwargs)


def _add_scope_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-p",
        "--project",
        help="Sonar project key (default: sonar.projectKey in properties)",
    )
    parser.add_argument(
        "--pull-request",
        dest="pull_request",
        help="Pull/merge request id (default: open PR/MR for current branch)",
    )
    parser.add_argument(
        "--branch",
        help="Branch name for Sonar analysis (skips PR auto-detect)",
    )
    parser.add_argument(
        "--scope",
        choices=_SCOPES,
        help=(
            "Whole-project scope, no PR/branch: overall = every open issue; "
            "new-code = since the project's new-code period"
        ),
    )


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser(
        COMMAND,
        help="List SonarQube issues (machine JSON; wrap sonarqube-cli)",
        description=(
            "Result keys: project, total, issues[]; optional pull_request, branch. "
            "With --lean: by_file map (key/rule/severity/type/line), issues omitted. "
            "Default scope: open PR/MR for current branch; --scope overall|new-code "
            "queries the whole project via the Sonar API (organization from "
            "sonar.organization)"
        ),
    )
    _add_scope_arguments(parser)
    parser.add_argument(
        "--organization",
        help="Sonar organization (default: sonar.organization in properties)",
    )
    parser.add_argument(
        "--statuses",
        default="OPEN,CONFIRMED",
        help="Comma-separated statuses (default: OPEN,CONFIRMED)",
    )
    parser.add_argument(
        "--lean",
        action="store_true",
        help="Group by file; omit full issues[]/messages (for --fix --sonar)",
    )
    parser.set_defaults(handler=_handler)


def _handler(args: argparse.Namespace) -> int:
    return main(
        project=args.project,
        pull_request=args.pull_request,
        branch=args.branch,
        statuses=args.statuses,
        lean=args.lean,
        scope=args.scope,
        organization=args.organization,
    )


def _resolve_project_key(explicit: str | None) -> str:
    if explicit:
        key = explicit.strip()
        if not _PROJECT_KEY_RE.fullmatch(key):
            raise SonarError(f"invalid project key: {key!r}", code="invalid_project")
        return key
    root = Path(repo_root())
    candidates: list[tuple[str, str]] = []
    for props in _discover_properties_files(root):
        key = _project_key_from_properties(props)
        if key is None:
            continue
        rel = str(props.relative_to(root))
        candidates.append((rel, key))
    if len(candidates) == 1:
        return candidates[0][1]
    if len(candidates) > 1:
        detail = ", ".join(f"{path}={key}" for path, key in candidates)
        raise SonarError(
            f"multiple sonar.projectKey candidates: {detail}; pass -p/--project",
            code="ambiguous_project",
        )
    raise SonarError(
        "missing -p/--project and no sonar.projectKey in properties "
        f"(searched repo root and depth≤3 */{_PROPS_NAME})",
        code="missing_project",
    )


def _resolve_organization(explicit: str | None, project: str) -> str | None:
    """Org the Sonar API must be queried with; the CLI's auth org can differ."""
    if explicit:
        org = explicit.strip()
        if not _ORG_RE.fullmatch(org):
            raise SonarError(
                f"invalid organization: {org!r}", code="invalid_organization"
            )
        return org
    found: list[tuple[str | None, str]] = []
    for props in _discover_properties_files(Path(repo_root())):
        org = _property(props, "sonar.organization")
        if org and _ORG_RE.fullmatch(org):
            found.append((_project_key_from_properties(props), org))
    for key, org in found:
        if key == project:
            return org
    return found[0][1] if found else None


def _open_pr_for_current_branch() -> str:
    """Resolve open PR/MR iid for the current branch (forge via origin)."""
    branch = current_branch()
    remote = detect()
    if remote.forge == "github":
        # `gh pr view` takes branch as positional; `--head` is not a valid flag.
        raw = default_gh().cli(
            [
                "pr",
                "view",
                branch,
                "--json",
                "number",
                "--jq",
                ".number",
            ]
        )
        number = raw.strip()
        if not number:
            raise SonarError(
                f"no open pull request for branch: {branch}",
                code="no_open_pr",
            )
        return number
    if remote.forge == "gitlab":
        return open_mr_iid_for_branch(default_glab(), branch)
    raise SonarError(
        "forge unknown for PR auto-scope; pass --pull-request or --branch",
        code="forge_unknown",
    )


def _resolve_scope(
    pull_request: str | None, branch: str | None, scope: str | None = None
) -> tuple[str | None, str | None]:
    if scope and (branch or pull_request):
        raise SonarError(
            "--scope cannot combine with --branch or --pull-request",
            code="invalid_scope",
        )
    if scope:
        return None, None
    if branch and pull_request:
        raise SonarError(
            "pass only one of --branch or --pull-request",
            code="invalid_scope",
        )
    if pull_request is not None:
        if not str(pull_request).isdigit():
            raise SonarError(
                f"invalid pull-request id: {pull_request!r}",
                code="invalid_pull_request",
            )
        return str(pull_request), None
    if branch is not None:
        if not _BRANCH_RE.fullmatch(branch):
            raise SonarError(f"invalid branch: {branch!r}", code="invalid_branch")
        return None, branch
    return _open_pr_for_current_branch(), None


def _run_sonar(
    *,
    project: str,
    organization: str | None,
    pull_request: str | None,
    branch: str | None,
    scope: str | None,
    statuses: str,
) -> dict[str, Any]:
    if shutil.which("sonar") is None:
        raise SonarError(
            "sonarqube-cli (`sonar`) not on PATH — install/auth before --fix --sonar",
            code="sonar_not_found",
        )
    pull_request, branch = _resolve_scope(pull_request, branch, scope)
    api_args: dict[str, Any] = {
        "project": project,
        "organization": organization,
        "pull_request": pull_request,
        "branch": branch,
        "new_code": scope == "new-code",
        "statuses": statuses,
    }
    issues, total, source = _fetch_issues(
        api_args, scope=scope, pull_request=pull_request, branch=branch
    )
    result: dict[str, Any] = {
        "project": project,
        "total": total,
        "issues": issues,
        "scope": scope or ("pr" if pull_request else "branch"),
        "source": source,
    }
    for key, val in (
        ("organization", organization),
        ("pull_request", str(pull_request) if pull_request else None),
        ("branch", branch),
    ):
        if val:
            result[key] = val
    return result


def main(
    *,
    project: str | None = None,
    pull_request: str | None = None,
    branch: str | None = None,
    statuses: str = "OPEN,CONFIRMED",
    lean: bool = False,
    scope: str | None = None,
    organization: str | None = None,
) -> int:
    try:
        key = _resolve_project_key(project)
        result = _run_sonar(
            project=key,
            organization=_resolve_organization(organization, key),
            scope=scope,
            pull_request=pull_request,
            branch=branch,
            statuses=statuses,
        )
        if lean:
            result = lean_reshape(result)
    except SonarError as exc:
        return emit.fail(COMMAND, exc.code, str(exc))
    except (FileNotFoundError, GitError, GhError, GlabError) as exc:
        return emit.fail_exception(COMMAND, exc)
    return emit.succeed(COMMAND, result)
