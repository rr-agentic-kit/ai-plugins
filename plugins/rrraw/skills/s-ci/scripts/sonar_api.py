"""SonarQube CLI and API issue fetching helpers for sonar_list_issues."""

from __future__ import annotations

import subprocess
from typing import Any
from urllib.parse import quote, urlencode

from sonar_reshape import SonarError, _parse_issues_payload

_PAGE_SIZE = 500
_MAX_PAGES = 20


def _run_sonar_list(
    *,
    project: str,
    pull_request: str | None,
    branch: str | None,
    statuses: str,
) -> tuple[list[dict[str, Any]], int]:
    cmd = [
        "sonar",
        "list",
        "issues",
        "-p",
        project,
        "--format",
        "json",
        "--statuses",
        statuses,
    ]
    if pull_request:
        cmd.extend(["--pull-request", str(pull_request)])
    if branch:
        cmd.extend(["--branch", branch])

    completed = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        detail = (
            completed.stderr or completed.stdout or ""
        ).strip() or "sonar list issues failed"
        raise SonarError(detail, code="sonar_cli_failed")
    return _parse_issues_payload(completed.stdout, project)


def _build_api_search_params(
    *,
    project: str,
    organization: str | None,
    pull_request: str | None,
    branch: str | None,
    new_code: bool,
    statuses: str,
    page_size: int = _PAGE_SIZE,
) -> dict[str, str]:
    params: dict[str, str] = {
        "componentKeys": project,
        "ps": str(page_size),
        "statuses": statuses,
    }
    if organization:
        params["organization"] = organization
    if pull_request:
        params["pullRequest"] = str(pull_request)
    if branch:
        params["branch"] = branch
    if new_code:
        params["sinceLeakPeriod"] = "true"
    return params


def _run_sonar_api_search(
    *,
    project: str,
    organization: str | None,
    pull_request: str | None,
    branch: str | None,
    new_code: bool,
    statuses: str,
    page_size: int = _PAGE_SIZE,
) -> tuple[list[dict[str, Any]], int]:
    """`/api/issues/search` with organization + paging (CLI list cannot set the org)."""
    params = _build_api_search_params(
        project=project,
        organization=organization,
        pull_request=pull_request,
        branch=branch,
        new_code=new_code,
        statuses=statuses,
        page_size=page_size,
    )
    issues: list[dict[str, Any]] = []
    total = 0
    for page in range(1, _MAX_PAGES + 1):
        query = urlencode({**params, "p": str(page)}, quote_via=quote)
        completed = subprocess.run(
            ["sonar", "api", "get", f"/api/issues/search?{query}"],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            detail = (
                completed.stderr or completed.stdout or ""
            ).strip() or "sonar api issues search failed"
            raise SonarError(detail, code="sonar_cli_failed")
        page_issues, total = _parse_issues_payload(completed.stdout, project)
        issues.extend(page_issues)
        if not page_issues or len(issues) >= total:
            break
    return issues, total


def _fetch_issues(
    api_args: dict[str, Any],
    *,
    scope: str | None,
    pull_request: str | None,
    branch: str | None,
) -> tuple[list[Any], int, str]:
    """Return (issues, total, source) choosing CLI vs API per scope."""
    if scope:
        # Whole-project scopes go straight to the API: `sonar list issues` cannot set
        # the organization or new-code period; on an org mismatch it returns total=0.
        issues, total = _run_sonar_api_search(**api_args)
        return issues, total, "api"
    issues, total = _run_sonar_list(
        project=api_args["project"],
        pull_request=pull_request,
        branch=branch,
        statuses=api_args["statuses"],
    )
    # `sonar list issues` can return total=0 while /api/issues/search still has OPEN
    # findings (CLI auth org != project org; observed SonarCloud). Never trust a CLI
    # zero: cross-check once via the API with the project's organization.
    if total == 0:
        try:
            api_issues, api_total = _run_sonar_api_search(**api_args)
        except SonarError:
            return issues, total, "cli"
        if api_total > 0:
            return api_issues, api_total, "api"
    return issues, total, "cli"
