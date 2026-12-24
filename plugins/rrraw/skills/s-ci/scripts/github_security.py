"""GitHub code-quality, security, review-threads, and pending-reviews handlers."""

from __future__ import annotations

import json
from argparse import Namespace
from collections.abc import Callable
from typing import Any

import emit
from forge import detect
from gh import GhClient

_MAX_ALERT_NODES = 50
_MAX_BLOCKING_NODES = 20
_MAX_PENDING_PRS = 50

_THREADS_QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100) {
        nodes { id isResolved }
      }
    }
  }
}
"""

_RESOLVE_MUTATION = """
mutation($id: ID!) {
  resolveReviewThread(input: {threadId: $id}) {
    thread { isResolved }
  }
}
"""


def _code_quality(client: GhClient) -> int:
    try:
        alerts = client.api("repos/{owner}/{repo}/code-scanning/alerts?state=open")
    except Exception:
        alerts = []
    nodes = alerts if isinstance(alerts, list) else []
    return emit.succeed(
        "code-quality-reports",
        {"reports": {"count": len(nodes), "nodes": nodes[:_MAX_ALERT_NODES]}},
    )


def _fetch_open_alerts(client: GhClient, endpoint: str) -> list[Any]:
    try:
        raw = client.api(endpoint)
    except Exception:
        return []
    return raw if isinstance(raw, list) else []


def _security(client: GhClient) -> int:
    scanning = _fetch_open_alerts(
        client, "repos/{owner}/{repo}/code-scanning/alerts?state=open"
    )
    dependabot = _fetch_open_alerts(
        client, "repos/{owner}/{repo}/dependabot/alerts?state=open"
    )
    nodes = [*scanning, *dependabot]
    blocking = [
        n
        for n in nodes
        if str(
            n.get("severity") or n.get("security_advisory", {}).get("severity", "")
        ).lower()
        in {"critical", "high"}
    ]
    status = (
        "no_reports" if not nodes else ("blocking_findings" if blocking else "clean")
    )
    return emit.succeed(
        "pipeline-security-reports",
        {
            "status": status,
            "merge_blocked": bool(blocking),
            "findings": {
                "count": len(nodes),
                "nodes": nodes[:_MAX_ALERT_NODES],
                "blocking_count": len(blocking),
                "blocking_nodes": blocking[:_MAX_BLOCKING_NODES],
            },
        },
    )


def _compact_security(client: GhClient) -> tuple[str, bool]:
    """(security_status, merge_blocked) from open code-scanning alerts."""
    try:
        scanning = client.api("repos/{owner}/{repo}/code-scanning/alerts?state=open")
    except Exception:
        return "unavailable", False
    nodes = scanning if isinstance(scanning, list) else []
    blocking = [
        n for n in nodes if str(n.get("severity") or "").lower() in {"critical", "high"}
    ]
    if blocking:
        return "blocking_findings", True
    return ("clean" if nodes else "no_reports"), False


def _unresolved_thread_count(client: GhClient, pr: str) -> int:
    remote = detect()
    data = client.graphql(
        _THREADS_QUERY,
        {"owner": remote.owner, "name": remote.repo, "number": int(pr)},
    )
    nodes = ((data or {}).get("repository") or {}).get("pullRequest", {}).get(
        "reviewThreads", {}
    ).get("nodes") or []
    return sum(1 for n in nodes if not n.get("isResolved"))


def _resolve_threads(
    client: GhClient, unresolved: list[dict[str, Any]]
) -> tuple[int, int]:
    ok_count = 0
    fail_count = 0
    for node in unresolved:
        try:
            client.graphql(_RESOLVE_MUTATION, {"id": node["id"]})
            ok_count += 1
        except Exception:
            fail_count += 1
    return ok_count, fail_count


def _skip_threads(
    client: GhClient,
    args: Namespace,
    *,
    pr_number_fn: Callable[[GhClient, str | None], str],
) -> int:
    pr = pr_number_fn(client, getattr(args, "mr_iid", None))
    remote = detect()
    data = client.graphql(
        _THREADS_QUERY,
        {"owner": remote.owner, "name": remote.repo, "number": int(pr)},
    )
    nodes = ((data or {}).get("repository") or {}).get("pullRequest", {}).get(
        "reviewThreads", {}
    ).get("nodes") or []
    unresolved = [n for n in nodes if not n.get("isResolved")]
    if getattr(args, "dry_run", False):
        return emit.succeed(
            "mr-skip-threads",
            {"unresolved_count": len(unresolved), "ok_count": 0, "fail_count": 0},
        )
    ok_count, fail_count = _resolve_threads(client, unresolved)
    return emit.succeed(
        "mr-skip-threads",
        {
            "unresolved_count": fail_count,
            "ok_count": ok_count,
            "fail_count": fail_count,
        },
    )


def _pending(client: GhClient) -> int:
    raw = client.cli(
        [
            "search",
            "prs",
            "--review-requested=@me",
            "--state=open",
            "--json",
            "url",
            "--limit",
            str(_MAX_PENDING_PRS),
        ]
    )
    items = json.loads(raw) if raw.strip() else []
    urls = [str(item.get("url")) for item in items if item.get("url")]
    return emit.succeed("pending-reviews", {"count": len(urls), "urls": urls})
