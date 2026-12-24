from __future__ import annotations

import argparse
import sys
from typing import Any

import emit
from ci_url import CiUrl, is_ci_url, parse_ci_url_or_raise
from debug_pipeline_jobs import (
    _download_gitlab_artifacts as _download_gitlab_artifacts,
)
from debug_pipeline_jobs import (
    _failed_child_from_bridge as _failed_child_from_bridge,
)
from debug_pipeline_jobs import (
    _failed_job_from_jobs as _failed_job_from_jobs,
)
from debug_pipeline_jobs import (
    _find_failed_job as _find_failed_job,
)
from debug_pipeline_jobs import (
    _find_pipeline_id as _find_pipeline_id,
)
from debug_pipeline_jobs import (
    _first_failed_child as _first_failed_child,
)
from debug_pipeline_jobs import (
    _job_by_id as _job_by_id,
)
from debug_pipeline_jobs import (
    _pipeline_run_url as _pipeline_run_url,
)
from debug_pipeline_jobs import (
    _scan_bridge_failures as _scan_bridge_failures,
)
from errors import CiUrlError, GlabError
from glab import GlabClient, default_glab
from job_trace import filter_error_lines
from paths import ci_artifacts_dir, ci_file, ci_rel

COMMAND = "debug-pipeline"


def _report_failed_job(
    client: GlabClient,
    pipeline_id: str | None,
    failed: dict[str, str],
    *,
    save_log: bool,
    artifacts: bool,
    run_url: str = "",
) -> int:
    trace = client.cli(["ci", "trace", failed["failed_job_id"]])
    error_lines = filter_error_lines(trace)
    result = _failed_job_result(
        client,
        failed,
        error_lines,
        trace,
        save_log=save_log,
        artifacts=artifacts,
        run_url=run_url,
        pipeline_id=pipeline_id,
    )
    _print_error_lines(error_lines)
    return emit.succeed(COMMAND, result, exit_code=1)


def _failed_job_result(
    _client: GlabClient,
    failed: dict[str, str],
    error_lines: list[str],
    trace: str,
    *,
    save_log: bool,
    artifacts: bool = False,
    run_url: str = "",
    pipeline_id: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "status": "failed_job",
        "failed_job_id": failed["failed_job_id"],
        "failed_job_name": failed.get("failed_job_name", ""),
        "failed_step": failed.get("failed_step", ""),
        "error_lines": error_lines,
    }
    if run_url:
        result["run_url"] = run_url
    if pipeline_id:
        result["pipeline_id"] = pipeline_id
    if save_log:
        path = ci_file(f"job-{failed['failed_job_id']}.log")
        path.write_text(trace, encoding="utf-8")
        result["log_path"] = ci_rel(path)
    if artifacts:
        dest = ci_artifacts_dir(failed["failed_job_id"])
        _download_gitlab_artifacts(failed["failed_job_id"], dest)
        result["artifacts_dir"] = ci_rel(dest)
    return result


def _print_error_lines(error_lines: list[str]) -> None:
    print("=== Error Messages (filtered) ===", file=sys.stderr)
    for line in error_lines:
        print(line, file=sys.stderr)


def _resolve_gitlab_target(
    ref: str | None,
    run_id: str | None,
    job_id: str | None,
) -> tuple[CiUrl | None, str | None, str | None, str | None]:
    if ref and is_ci_url(ref):
        parsed = parse_ci_url_or_raise(ref)
        if parsed.forge != "gitlab":
            raise CiUrlError(
                "forge_mismatch", f"URL forge is {parsed.forge}, expected gitlab"
            )
        return (
            parsed,
            run_id or parsed.run_id,
            job_id or parsed.job_id,
            None,
        )
    return None, run_id, job_id, ref


def _debug_job_direct(
    client: GlabClient,
    job_id: str,
    *,
    save_log: bool,
    artifacts: bool,
) -> int:
    job = _job_by_id(client, job_id)
    pipeline = job.get("pipeline") or {}
    pipeline_id = str(pipeline.get("id") or "") or None
    run_url = str(
        pipeline.get("web_url") or _pipeline_run_url(client, pipeline_id or "")
    )
    failed = {
        "failed_job_id": job_id,
        "failed_job_name": str(job.get("name") or ""),
        "failed_step": "",
        "failed_source": "job_url",
    }
    if job.get("status") != "failed":
        return emit.succeed(
            COMMAND,
            {
                "status": "no_failed_job",
                "failed_job_id": job_id,
                "failed_job_name": failed["failed_job_name"],
                "error_lines": [],
                "run_url": run_url,
            },
        )
    return _report_failed_job(
        client,
        pipeline_id,
        failed,
        save_log=save_log,
        artifacts=artifacts,
        run_url=run_url,
    )


_RUNNING_STATUSES = frozenset(
    {"running", "pending", "created", "waiting_for_resource", "preparing"}
)


def _status_outcome(pipe_status: str) -> str | None:
    """'success' / 'running' when no failure analysis is needed, else None."""
    if pipe_status == "success":
        return "success"
    if pipe_status in _RUNNING_STATUSES:
        return "running"
    return None


def _fetch_pipeline_status(client: GlabClient, pipeline_id: str) -> str:
    try:
        pipeline = client.api(f"projects/:fullpath/pipelines/{pipeline_id}")
    except GlabError:
        return ""
    return str(pipeline.get("status") or "")


def _emit_terminal_outcome(terminal: str, run_url: str, pipeline_id: str) -> int:
    return emit.succeed(
        COMMAND,
        {
            "status": terminal,
            "error_lines": [],
            "failed_job_id": "",
            "run_url": run_url,
            "pipeline_id": pipeline_id,
        },
    )


def _emit_no_failed_job(run_url: str, pipeline_id: str) -> int:
    return emit.fail(
        COMMAND,
        "no_failed_job",
        "no failed jobs found",
        result={
            "status": "no_failed_job",
            "run_url": run_url,
            "pipeline_id": pipeline_id,
        },
    )


def _debug_pipeline_or_fail(
    client: GlabClient,
    mr_iid: str | None,
    *,
    pipeline_id: str | None,
    save_log: bool,
    artifacts: bool,
) -> int:
    resolved_pipeline_id = pipeline_id or _find_pipeline_id(client, mr_iid)
    if not resolved_pipeline_id:
        return emit.fail(COMMAND, "no_pipeline", "no pipeline found")
    run_url = _pipeline_run_url(client, resolved_pipeline_id)
    terminal = _status_outcome(_fetch_pipeline_status(client, resolved_pipeline_id))
    if terminal is not None:
        return _emit_terminal_outcome(terminal, run_url, resolved_pipeline_id)
    failed = _find_failed_job(client, resolved_pipeline_id)
    if not failed:
        return _emit_no_failed_job(run_url, resolved_pipeline_id)
    return _report_failed_job(
        client,
        resolved_pipeline_id,
        failed,
        save_log=save_log,
        artifacts=artifacts,
        run_url=run_url,
    )


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser(
        COMMAND,
        help="Debug first failed job on current branch, MR, or explicit run/job URL",
        description=(
            "Result keys: status, failed_job_id, failed_job_name, failed_step, "
            "error_lines, run_url, log_path, artifacts_dir"
        ),
    )
    parser.add_argument(
        "ref",
        nargs="?",
        help="Optional MR IID, PR number, or run/job URL",
    )
    parser.add_argument("--run-id", help="Explicit pipeline/run id")
    parser.add_argument("--job-id", help="Explicit job id")
    parser.add_argument(
        "--save-log",
        action="store_true",
        help="Write full job trace to .ai/ci/job-<id>.log",
    )
    parser.add_argument(
        "--artifacts",
        action="store_true",
        help="Download job artifacts to .ai/ci/artifacts/<id>/",
    )
    parser.set_defaults(handler=_handler)


def _handler(args: argparse.Namespace) -> int:
    return main(
        ref=getattr(args, "ref", None),
        run_id=getattr(args, "run_id", None),
        job_id=getattr(args, "job_id", None),
        save_log=args.save_log,
        artifacts=getattr(args, "artifacts", False),
    )


def main(
    *,
    ref: str | None = None,
    run_id: str | None = None,
    job_id: str | None = None,
    save_log: bool = False,
    artifacts: bool = False,
    glab: GlabClient | None = None,
) -> int:
    def _run() -> int:
        client = glab or default_glab()
        try:
            _parsed, resolved_run_id, resolved_job_id, mr_iid = _resolve_gitlab_target(
                ref, run_id, job_id
            )
        except CiUrlError as exc:
            return emit.fail(COMMAND, exc.code, str(exc))

        if resolved_job_id and ((ref and is_ci_url(ref)) or job_id):
            return _debug_job_direct(
                client,
                resolved_job_id,
                save_log=save_log,
                artifacts=artifacts,
            )

        return _debug_pipeline_or_fail(
            client,
            mr_iid,
            pipeline_id=resolved_run_id,
            save_log=save_log,
            artifacts=artifacts,
        )

    return emit.run_guarded(COMMAND, _run)
