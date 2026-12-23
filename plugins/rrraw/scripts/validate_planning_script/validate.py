"""validate_dir orchestrator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .checks import (
    check_drift,
    check_kind_and_children,
    check_numbering,
    check_parents,
    check_required_fields,
    check_revive,
    check_status,
    check_unique_and_ids,
    load_items_json,
)
from .constants import (
    DOC_METHOD,
    ITEMS_NAME,
    LEDGER_NAME,
    REQUIREMENTS_DIR,
    SESSION_STATE_NAME,
)
from .decisions import check_decisions
from .ledger import check_rationale, load_ledger
from .metrics import check_metrics
from .models import Issue, Item
from .parse import parse_planning_dir
from .workspace import (
    check_baselines,
    check_execute_slice,
    check_plan_entry,
    discovery_dir_for,
    phase_name,
    state_path,
)


def _check_json_priority_methods(json_rows: list[dict[str, Any]]) -> list[Issue]:
    issues: list[Issue] = []
    for row in json_rows:
        if "priority_method" not in row:
            issues.append(
                Issue.error(
                    "MISSING_KEY",
                    "json item missing priority_method",
                    str(row.get("id", "")),
                )
            )
            continue
        doc = str(row.get("doc", ""))
        if doc not in DOC_METHOD:
            continue
        if row.get("priority_method") != DOC_METHOD[doc]:
            issues.append(
                Issue.error(
                    "PRIORITY_METHOD",
                    f"priority_method must be {DOC_METHOD[doc]} for {doc}",
                    str(row.get("id", "")),
                )
            )
    return issues


def _discovery_parent_items(planning_dir: Path, doc_format: str | None) -> list[Item]:
    """Business-area items merged so PRD parent resolution sees them."""
    if phase_name(planning_dir) != REQUIREMENTS_DIR:
        return []
    discovery = discovery_dir_for(planning_dir)
    if discovery is None:
        return []
    parent_items, _ = parse_planning_dir(discovery, doc_format=doc_format)
    return parent_items


def _reserved_ids(ledger: Any) -> dict[str, Any] | None:
    if not isinstance(ledger, dict):
        return None
    reserved = ledger.get("reserved_ids")
    return reserved if isinstance(reserved, dict) else None


def validate_dir(
    planning_dir: Path,
    *,
    depth: str = "standard",
    doc_format: str | None = None,
    require_plan_entry: bool = False,
) -> list[Issue]:
    del depth  # ready leaves need a real rank at every depth; kept for CLI contract
    md_items, issues = parse_planning_dir(planning_dir, doc_format=doc_format)
    format_blocked = any(
        issue.code in {"UNSUPPORTED_FORMAT", "STALE_FORMAT"} for issue in issues
    )
    # These two do not need the cascade docs.
    issues.extend(check_decisions(planning_dir))
    issues.extend(check_metrics(planning_dir))
    if format_blocked:
        return issues
    # Plan-level cascade walks cross-doc parents into the sibling business
    # area (PRD → ES/BRD). Merge its items so parent resolution sees the
    # frozen parents; discovery parse issues are Discover-owned (validated at
    # Discover) and must not leak into plan validation. Rationale resolution
    # stays scoped to items authored in this area (each area owns its
    # ledger); merged business items resolve against the business ledger.
    plan_md_items = list(md_items)
    md_items.extend(_discovery_parent_items(planning_dir, doc_format))
    ledger, ledger_issues = load_ledger(state_path(planning_dir, LEDGER_NAME))
    issues.extend(ledger_issues)
    json_rows, json_issues = load_items_json(state_path(planning_dir, ITEMS_NAME))
    issues.extend(json_issues)
    issues.extend(check_unique_and_ids(plan_md_items))
    issues.extend(check_kind_and_children(plan_md_items))
    issues.extend(check_parents(md_items))
    issues.extend(check_numbering(plan_md_items, _reserved_ids(ledger)))
    issues.extend(check_required_fields(plan_md_items))
    issues.extend(check_status(plan_md_items))
    issues.extend(check_rationale(plan_md_items, ledger))
    registry = _load_registry(state_path(planning_dir, SESSION_STATE_NAME))
    issues.extend(check_revive(plan_md_items, registry))
    issues.extend(check_baselines(planning_dir, plan_md_items))
    issues.extend(check_execute_slice(planning_dir))
    if require_plan_entry:
        issues.extend(check_plan_entry(planning_dir))
    if json_rows:
        issues.extend(check_drift(plan_md_items, json_rows))
        issues.extend(_check_json_priority_methods(json_rows))
    return issues


def _load_registry(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    registry = payload.get("item_registry")
    return registry if isinstance(registry, dict) else None
