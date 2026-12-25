"""GitLab pipeline/bridge discovery and artifact download helpers."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from errors import GlabError
from gitutil import current_branch
from glab import GLAB_SINGLE_PAGE, GlabClient, api_list_pages


def _find_pipeline_id(glab: GlabClient, mr_iid: str | None) -> str | None:
    if mr_iid:
        pipelines = glab.api(
            f"projects/:fullpath/merge_requests/{mr_iid}/pipelines?per_page={GLAB_SINGLE_PAGE}"
        )
    else:
        ref = current_branch()
        pipelines = glab.api(
            f"projects/:fullpath/pipelines?ref={ref}&per_page={GLAB_SINGLE_PAGE}"
        )
    if isinstance(pipelines, list) and pipelines:
        pid = pipelines[0].get("id")
        return str(pid) if pid is not None else None
    return None


def _failed_job_from_jobs(jobs: list[dict[str, Any]] | Any) -> dict[str, str] | None:
    if not isinstance(jobs, list):
        return None
    for job in jobs:
        if job.get("status") == "failed":
            return {
                "failed_job_id": str(job["id"]),
                "failed_job_name": str(job.get("name", "")),
                "failed_step": "",
                "failed_source": "job",
            }
    return None


def _failed_child_from_bridge(
    glab: GlabClient,
    bridge: dict[str, Any],
) -> dict[str, str] | None:
    bstatus = bridge.get("status")
    bname = bridge.get("name", "")
    downstream = bridge.get("downstream_pipeline") or {}
    downstream_id = downstream.get("id")
    if not downstream_id:
        return None
    downstream_id_str = str(downstream_id)
    if bstatus == "failed":
        return _first_failed_child(glab, downstream_id_str, bname)
    try:
        ds = glab.api(f"projects/:fullpath/pipelines/{downstream_id_str}")
        if ds.get("status") == "failed":
            return _first_failed_child(glab, downstream_id_str, bname)
    except GlabError:
        return None
    return None


def _scan_bridge_failures(
    glab: GlabClient,
    bridges: list[dict[str, Any]] | Any,
) -> dict[str, str] | None:
    if not isinstance(bridges, list):
        return None
    for bridge in bridges:
        child = _failed_child_from_bridge(glab, bridge)
        if child:
            return child
    return None


def _find_failed_job(glab: GlabClient, pipeline_id: str) -> dict[str, str] | None:
    jobs = api_list_pages(glab, f"projects/:fullpath/pipelines/{pipeline_id}/jobs")
    failed = _failed_job_from_jobs(jobs)
    if failed:
        return failed
    try:
        bridges = glab.api(f"projects/:fullpath/pipelines/{pipeline_id}/bridges")
    except GlabError:
        bridges = []
    return _scan_bridge_failures(glab, bridges)


def _first_failed_child(
    glab: GlabClient, pipeline_id: str, bridge_name: str
) -> dict[str, str] | None:
    try:
        jobs = api_list_pages(glab, f"projects/:fullpath/pipelines/{pipeline_id}/jobs")
    except GlabError:
        return None
    failed = _failed_job_from_jobs(jobs)
    if failed:
        return {
            "failed_job_id": failed["failed_job_id"],
            "failed_job_name": failed["failed_job_name"],
            "failed_step": failed.get("failed_step", ""),
            "failed_source": f"bridge:{bridge_name}",
        }
    try:
        bridges = glab.api(f"projects/:fullpath/pipelines/{pipeline_id}/bridges")
    except GlabError:
        bridges = []
    return _scan_bridge_failures(glab, bridges)


def _pipeline_run_url(glab: GlabClient, pipeline_id: str) -> str:
    try:
        payload = glab.api(f"projects/:fullpath/pipelines/{pipeline_id}")
        return str(payload.get("web_url") or "")
    except GlabError:
        return ""


def _job_by_id(glab: GlabClient, job_id: str) -> dict[str, Any]:
    payload = glab.api(f"projects/:fullpath/jobs/{job_id}")
    if not isinstance(payload, dict):
        raise GlabError(f"unexpected job payload for {job_id}")
    return payload


def _download_gitlab_artifacts(job_id: str, dest_dir: Path) -> None:
    zip_path = dest_dir / "artifacts.zip"
    result = subprocess.run(
        ["glab", "api", f"projects/:fullpath/jobs/{job_id}/artifacts"],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise GlabError(
            f"glab artifact download failed for job {job_id}",
            stderr=result.stderr.decode("utf-8", errors="replace"),
        )
    zip_path.write_bytes(result.stdout)
