"""GitHub PR preflight, inline anchors, review submission, and pre-merge status."""

from __future__ import annotations

import json
from argparse import Namespace
from collections.abc import Callable
from typing import Any

import emit
from gh import GhClient
from github_security import _compact_security, _unresolved_thread_count
from gitutil import current_branch, merge_base_refs
from mr_inline_anchors import parse_unified_diff_plus_lines
from pre_merge_status import assemble_verdict

_PR_FILES_PER_PAGE = 100
_FAILING_STATES = {"FAILURE", "FAILED", "ERROR", "CANCELLED", "TIMED_OUT"}
_PENDING_STATES = {"PENDING", "QUEUED", "IN_PROGRESS", "EXPECTED"}

PrNumberFn = Callable[[GhClient, str | None], str]


def _ensure_instructions(_client: GhClient, args: Namespace) -> int:
    if getattr(args, "dry_run", False):
        return emit.succeed(
            "mr-ensure-review-instructions",
            {"action": "would-post"},
        )
    return emit.succeed(
        "mr-ensure-review-instructions",
        {"action": "skipped_github_no_marker"},
    )


def _ci_preflight(
    client: GhClient, args: Namespace, *, pr_number_fn: PrNumberFn
) -> int:
    pr = getattr(args, "mr_ref", None) or getattr(args, "mr_iid", None)
    number = pr_number_fn(client, str(pr) if pr else None)
    payload = json.loads(
        client.cli(
            ["pr", "view", number, "--json", "number,baseRefName,headRefName,url"]
        )
    )
    head = payload.get("headRefName") or current_branch()
    base = payload.get("baseRefName") or "main"
    merge_base = merge_base_refs(f"origin/{base}", "HEAD")
    return emit.succeed(
        "mr-ci-review-preflight",
        {
            "mr_iid": str(payload.get("number") or number),
            "source_branch": head,
            "target_branch": base,
            "merge_base": merge_base,
            "head_ref": "HEAD",
            "read_ref": "HEAD",
            "ref_range": f"{merge_base}..HEAD",
            "allowlist": [],
            "scope": "full",
            "diff_refs": {},
        },
    )


def _anchor_files(files_raw: Any, path_filter: frozenset[str]) -> dict[str, list[int]]:
    files: dict[str, list[int]] = {}
    for item in files_raw if isinstance(files_raw, list) else []:
        if not isinstance(item, dict):
            continue
        path = str(item.get("filename") or "")
        if not path or (path_filter and path not in path_filter):
            continue
        patch = str(item.get("patch") or "")
        files[path] = parse_unified_diff_plus_lines(patch) if patch else []
    return files


def _anchor_diff_refs(meta: dict[str, Any]) -> dict[str, str]:
    base_sha = str(meta.get("baseRefOid") or "")
    head_sha = str(meta.get("headRefOid") or "")
    diff_refs: dict[str, str] = {}
    if base_sha:
        diff_refs["base_sha"] = base_sha
        diff_refs["start_sha"] = base_sha
    if head_sha:
        diff_refs["head_sha"] = head_sha
    return diff_refs


def _fetch_pr_anchors_inputs(
    client: GhClient, number: str
) -> tuple[dict[str, Any], Any] | None:
    try:
        meta = json.loads(
            client.cli(["pr", "view", number, "--json", "number,baseRefOid,headRefOid"])
        )
        files_raw = client.api(
            f"repos/{{owner}}/{{repo}}/pulls/{number}/files?per_page={_PR_FILES_PER_PAGE}"
        )
    except Exception:
        return None
    return meta, files_raw


def _inline_anchors(
    client: GhClient, args: Namespace, *, pr_number_fn: PrNumberFn
) -> int:
    """Parse PR file patches for + lines when available; else parity-gap note."""
    pr = getattr(args, "mr_ref", None) or getattr(args, "mr_iid", None)
    number = pr_number_fn(client, str(pr) if pr else None)
    path_filter = frozenset(getattr(args, "paths", None) or [])
    fetched = _fetch_pr_anchors_inputs(client, number)
    if fetched is None:
        return emit.succeed(
            "mr-inline-anchors",
            {
                "mr_iid": number,
                "diff_refs": {},
                "files": {},
                "note": (
                    "GitHub parity gap: could not load PR patches for + line anchors; "
                    "use gh pr diff / review comment line from the UI, or GitLab backend"
                ),
            },
        )
    meta, files_raw = fetched
    files = _anchor_files(files_raw, path_filter)
    diff_refs = _anchor_diff_refs(meta)
    result: dict[str, Any] = {
        "mr_iid": str(meta.get("number") or number),
        "diff_refs": diff_refs,
        "files": files,
    }
    if not files and not diff_refs:
        result["note"] = (
            "GitHub parity gap: empty PR files/patches; "
            "diff_refs may be incomplete vs GitLab"
        )
    return emit.succeed("mr-inline-anchors", result)


def _rollup_status(rollup: Any) -> tuple[str, list[str]]:
    """Aggregate statusCheckRollup into (status, failing check names)."""
    if not (isinstance(rollup, list) and rollup):
        return "no_pipeline", []
    check_status = "success"
    failing: list[str] = []
    for item in rollup:
        state = str(
            item.get("conclusion") or item.get("state") or item.get("status") or ""
        ).upper()
        if state in _FAILING_STATES:
            check_status = "failure"
            failing.append(str(item.get("name") or item.get("context") or "check"))
        elif state in _PENDING_STATES and check_status != "failure":
            check_status = "pending"
    return check_status, failing


def _review_summary(payload: dict[str, Any]) -> dict[str, Any]:
    decision = str(payload.get("reviewDecision") or "")
    reviews_raw = payload.get("reviews") or []
    upper = decision.upper()
    return {
        "summary": decision
        or f"reviews={len(reviews_raw) if isinstance(reviews_raw, list) else 0}",
        "approved": (upper == "APPROVED") if decision else None,
        "approvals_required": None,
        "approvals_left": 1 if upper in {"CHANGES_REQUESTED", "REVIEW_REQUIRED"} else 0,
    }


def _pre_merge(client: GhClient, args: Namespace, *, pr_number_fn: PrNumberFn) -> int:
    pr_ref = getattr(args, "mr_ref", None) or getattr(args, "mr_iid", None)
    number = pr_number_fn(client, str(pr_ref) if pr_ref else None)
    payload = json.loads(
        client.cli(
            [
                "pr",
                "view",
                number,
                "--json",
                "number,mergeable,reviewDecision,statusCheckRollup,reviews",
            ]
        )
    )
    check_status, failing = _rollup_status(payload.get("statusCheckRollup") or [])
    mergeable = str(payload.get("mergeable") or "").upper()
    security_status, merge_blocked = _compact_security(client)
    snapshot: dict[str, Any] = {
        "checks": {"status": check_status, "failing": failing},
        "pipeline": {"status": check_status},
        "has_conflicts": mergeable == "CONFLICTING",
        "security": {"status": security_status, "merge_blocked": merge_blocked},
        "unresolved_threads": _unresolved_thread_count(client, number),
        "reviews": _review_summary(payload),
        "merge_status": mergeable.lower() if mergeable else "",
    }
    result = assemble_verdict(snapshot)
    result["mr_iid"] = str(payload.get("number") or number)
    return emit.succeed("pre-merge-status", result)


def _review_submit(
    client: GhClient, args: Namespace, *, pr_number_fn: PrNumberFn
) -> int:
    pr = pr_number_fn(client, getattr(args, "mr_iid", None))
    decision = getattr(args, "decision", "none")
    if getattr(args, "dry_run", False):
        return emit.succeed(
            "mr-review-submit",
            {"status": "would-submit", "reviewer_added": False, "mr_iid": pr},
        )
    if decision == "approve":
        client.cli(["pr", "review", pr, "--approve"])
        status = "approved"
    elif decision == "request-changes":
        client.cli(
            ["pr", "review", pr, "--request-changes", "--body", "Requested changes"]
        )
        status = "requested_changes"
    else:
        status = "reviewer_only"
    return emit.succeed(
        "mr-review-submit",
        {"status": status, "reviewer_added": False, "mr_iid": pr},
    )
