"""GitHub Actions pipeline debugging helpers for github_backend."""

from __future__ import annotations

import json
from argparse import Namespace
from collections.abc import Callable
from pathlib import Path
from typing import Any

import emit
from ci_url import CiUrl, is_ci_url, parse_ci_url_or_raise
from errors import CiUrlError
from gh import GhClient
from gitutil import current_branch
from job_trace import filter_error_lines
from paths import ci_artifacts_dir, ci_file, ci_rel

_RUN_FIELDS = "databaseId,status,conclusion,url,headBranch,displayTitle"


def _github_repo_flags(owner: str | None, repo: str | None) -> list[str]:
    return ["--repo", f"{owner}/{repo}"] if owner and repo else []


def _normalize_github_status(conclusion: str | None, status: str | None) -> str:
    normalized = (conclusion or "").lower()
    if normalized in {"failure", "timed_out", "cancelled"}:
        return "failed_job"
    if normalized == "success":
        return "success"
    if not conclusion:
        return "running"
    return "success"


def _failed_step_from_job(job: dict[str, Any]) -> str:
    for step in job.get("steps") or []:
        if step.get("conclusion") == "failure":
            return str(step.get("name") or "")
    return ""


def _find_failed_github_job(
    jobs: list[dict[str, Any]], *, job_id: str | None = None
) -> dict[str, str] | None:
    for job in jobs:
        database_id = str(job.get("databaseId") or job.get("id") or "")
        if job_id and database_id != str(job_id):
            continue
        if job.get("conclusion") == "failure":
            return {
                "failed_job_id": database_id,
                "failed_job_name": str(job.get("name") or ""),
                "failed_step": _failed_step_from_job(job),
            }
    return None


def _resolve_github_target(
    ref: str | None, run_id: str | None, job_id: str | None
) -> tuple[CiUrl | None, str | None, str | None, str | None, list[str]]:
    if ref and is_ci_url(ref):
        parsed = parse_ci_url_or_raise(ref)
        if parsed.forge != "github":
            raise CiUrlError(
                "forge_mismatch", f"URL forge is {parsed.forge}, expected github"
            )
        return (
            parsed,
            run_id or parsed.run_id,
            job_id or parsed.job_id,
            None,
            _github_repo_flags(parsed.owner, parsed.repo),
        )
    return None, run_id, job_id, ref, []


def _github_run_view(
    client: GhClient, run_id: str, *, repo_flags: list[str], fields: str
) -> dict[str, Any]:
    raw = client.cli(["run", "view", run_id, *repo_flags, "--json", fields])
    payload = json.loads(raw) if raw.strip() else {}
    return payload if isinstance(payload, dict) else {}


def _github_jobs(
    client: GhClient, run_id: str, *, repo_flags: list[str]
) -> list[dict[str, Any]]:
    jobs = (
        _github_run_view(client, run_id, repo_flags=repo_flags, fields="jobs").get(
            "jobs"
        )
        or []
    )
    return jobs if isinstance(jobs, list) else []


def _download_github_artifacts(
    client: GhClient, run_id: str, dest_dir: Path, *, repo_flags: list[str]
) -> None:
    client.cli(["run", "download", run_id, "-D", str(dest_dir), *repo_flags])


def _latest_branch_run(
    client: GhClient,
    repo_flags: list[str],
    *,
    current_branch_fn: Callable[[], str] = current_branch,
) -> dict[str, Any] | None:
    listing = client.cli(
        [
            "run",
            "list",
            "--branch",
            current_branch_fn(),
            *repo_flags,
            "--limit",
            "1",
            "--json",
            _RUN_FIELDS,
        ]
    )
    runs = json.loads(listing) if listing.strip() else []
    return runs[0] if runs else None


def _failed_job_log(
    client: GhClient, run_id: str, job_id: Any, repo_flags: list[str]
) -> tuple[str, list[str]]:
    log_args = ["run", "view", run_id, *repo_flags]
    log_args.extend(["--job", str(job_id), "--log"] if job_id else ["--log-failed"])
    try:
        full_log = client.cli(log_args)
        return full_log, filter_error_lines(full_log)
    except Exception:
        return "", []


def _load_github_run(
    client: GhClient,
    run_id: str | None,
    repo_flags: list[str],
    *,
    current_branch_fn: Callable[[], str] = current_branch,
) -> tuple[str, dict[str, Any]] | None:
    if not run_id:
        run = _latest_branch_run(
            client, repo_flags, current_branch_fn=current_branch_fn
        )
        return None if run is None else (str(run.get("databaseId", "")), run)
    return run_id, _github_run_view(
        client, run_id, repo_flags=repo_flags, fields=_RUN_FIELDS
    )


def _attach_debug_outputs(
    client: GhClient,
    result: dict[str, Any],
    *,
    run_id: str,
    failed_job_id: str,
    full_log: str,
    save_log: bool,
    artifacts: bool,
    repo_flags: list[str],
) -> None:
    if save_log and full_log:
        path = ci_file(f"job-{failed_job_id or run_id or 'unknown'}.log")
        path.write_text(full_log, encoding="utf-8")
        result["log_path"] = ci_rel(path)
    if artifacts:
        dest = ci_artifacts_dir(failed_job_id or run_id)
        _download_github_artifacts(client, run_id, dest, repo_flags=repo_flags)
        result["artifacts_dir"] = ci_rel(dest)


def _emit_gh_failed_job(
    client: GhClient,
    args: Namespace,
    *,
    run_id: str,
    run_url: str,
    job_id: str | None,
    failed: dict[str, str],
    repo_flags: list[str],
) -> int:
    full_log, error_lines = _failed_job_log(client, run_id, job_id, repo_flags)
    result: dict[str, Any] = {
        "status": "failed_job",
        "error_lines": error_lines,
        **failed,
        "run_url": run_url,
        "pipeline_id": run_id,
    }
    _attach_debug_outputs(
        client,
        result,
        run_id=run_id,
        failed_job_id=failed["failed_job_id"],
        full_log=full_log,
        save_log=getattr(args, "save_log", False),
        artifacts=getattr(args, "artifacts", False),
        repo_flags=repo_flags,
    )
    return emit.succeed("debug-pipeline", result, exit_code=1)


def _debug_pipeline_run(
    client: GhClient,
    args: Namespace,
    *,
    run_id: str,
    run: dict[str, Any],
    job_id: str | None,
    repo_flags: list[str],
) -> int:
    command = "debug-pipeline"
    run_url = str(run.get("url") or "")
    status = _normalize_github_status(
        str(run.get("conclusion") or "") or None,
        str(run.get("status") or "") or None,
    )
    if status in {"success", "running"}:
        return emit.succeed(
            command,
            {
                "status": status,
                "error_lines": [],
                "failed_job_id": "",
                "run_url": run_url,
                "pipeline_id": run_id,
            },
        )
    failed = _find_failed_github_job(
        _github_jobs(client, run_id, repo_flags=repo_flags), job_id=job_id
    )
    if not failed:
        return emit.fail(
            command,
            "no_failed_job",
            "no failed jobs found",
            result={
                "status": "no_failed_job",
                "error_lines": [],
                "failed_job_id": "",
                "run_url": run_url,
                "pipeline_id": run_id,
            },
        )
    return _emit_gh_failed_job(
        client,
        args,
        run_id=run_id,
        run_url=run_url,
        job_id=job_id,
        failed=failed,
        repo_flags=repo_flags,
    )


def _debug_pipeline(
    client: GhClient,
    args: Namespace,
    *,
    current_branch_fn: Callable[[], str] = current_branch,
) -> int:
    command = "debug-pipeline"
    try:
        _parsed, run_id, job_id, _pr_ref, repo_flags = _resolve_github_target(
            getattr(args, "ref", None),
            getattr(args, "run_id", None),
            getattr(args, "job_id", None),
        )
    except CiUrlError as exc:
        return emit.fail(command, exc.code, str(exc))
    loaded = _load_github_run(
        client, run_id, repo_flags, current_branch_fn=current_branch_fn
    )
    if loaded is None:
        return emit.succeed(
            command, {"status": "no_pipeline", "error_lines": [], "failed_job_id": ""}
        )
    resolved_run_id, run = loaded
    return _debug_pipeline_run(
        client,
        args,
        run_id=resolved_run_id,
        run=run,
        job_id=job_id,
        repo_flags=repo_flags,
    )
