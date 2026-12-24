"""Business-case, slice-brief, and plan-entry checks for pm_validate."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ._workspace_baselines import _levels_for_dir, _load_frozen_levels, _load_json_dict
from ._workspace_challenge import is_frozen_rev
from ._workspace_paths import (
    discovery_dir_for,
    find_phase_status_path,
    load_status,
)
from .constants import (
    BUSINESS_CASE_NAME,
    BUSINESS_CASE_REQUIRED_FIELDS,
    EFFORT_SOURCE_RE,
    SLICE_BRIEF_NAME,
    SLICE_BRIEF_REQUIRED_FIELDS,
)
from .models import Issue


def _empty_field_issues(
    payload: dict[str, Any], keys: tuple[str, ...], *, code: str, label: str
) -> list[Issue]:
    """Errors for present-but-blank string/None fields among keys."""
    issues: list[Issue] = []
    for key in keys:
        value = payload.get(key)
        if key in payload and (
            value is None or (isinstance(value, str) and not value.strip())
        ):
            issues.append(
                Issue.error(code, f"{label} field '{key}' must be non-empty", key)
            )
    return issues


def _business_case_path(planning_dir: Path) -> Path:
    path = planning_dir / BUSINESS_CASE_NAME
    if not path.is_file():
        discovery = discovery_dir_for(planning_dir)
        if discovery is not None:
            path = discovery / BUSINESS_CASE_NAME
    return path


def _load_business_case(path: Path) -> tuple[dict[str, Any] | None, list[Issue]]:
    """Parse the business-case file; a non-empty issue list means load failed."""
    if not path.is_file():
        return None, [
            Issue.error("MISSING_BUSINESS_CASE", f"{BUSINESS_CASE_NAME} is required")
        ]
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return None, [
            Issue.error(
                "BUSINESS_CASE_PARSE",
                f"{BUSINESS_CASE_NAME} is not valid YAML: {exc}",
            )
        ]
    if not isinstance(payload, dict):
        return None, [
            Issue.error(
                "BUSINESS_CASE_SHAPE", f"{BUSINESS_CASE_NAME} must be a mapping"
            )
        ]
    return payload, []


def check_business_case(planning_dir: Path) -> list[Issue]:
    """Validate business-case.yaml shape when the file is present."""
    payload, load_issues = _load_business_case(_business_case_path(planning_dir))
    if payload is None:
        return load_issues
    issues: list[Issue] = []
    missing = sorted(BUSINESS_CASE_REQUIRED_FIELDS - set(payload))
    if missing:
        issues.append(
            Issue.error(
                "BUSINESS_CASE_FIELDS",
                f"{BUSINESS_CASE_NAME} missing required fields: {', '.join(missing)}",
            )
        )
    issues.extend(
        _empty_field_issues(
            payload,
            ("vision", "problem", "north_star", "viability_verdict"),
            code="BUSINESS_CASE_EMPTY",
            label=BUSINESS_CASE_NAME,
        )
    )
    return issues


def _check_slice_brief_empty_fields(payload: dict[str, Any]) -> list[Issue]:
    return _empty_field_issues(
        payload,
        ("why", "success_signal", "slice_id"),
        code="SLICE_BRIEF_EMPTY",
        label=SLICE_BRIEF_NAME,
    )


def _selected_ids(payload: dict[str, Any]) -> tuple[list[str], list[Issue]]:
    raw = payload.get("selected_items")
    if raw is None:
        return [], []
    if not isinstance(raw, list) or not raw:
        return [], [
            Issue.error(
                "SLICE_BRIEF_SELECTION",
                f"{SLICE_BRIEF_NAME} selected_items must be a non-empty list",
                "selected_items",
            )
        ]
    ids = [item for item in raw if isinstance(item, str) and item.strip()]
    if len(ids) != len(raw):
        return ids, [
            Issue.error(
                "SLICE_BRIEF_SELECTION",
                f"{SLICE_BRIEF_NAME} selected_items entries must be non-empty strings",
                "selected_items",
            )
        ]
    return ids, []


def _check_effort_sources(payload: dict[str, Any], selected: list[str]) -> list[Issue]:
    """Every selected item needs engineering-sourced Effort before freeze."""
    sources = payload.get("effort_sources")
    if "effort_sources" in payload and not isinstance(sources, dict):
        return [
            Issue.error(
                "SLICE_BRIEF_EFFORT",
                f"{SLICE_BRIEF_NAME} effort_sources must be a mapping",
                "effort_sources",
            )
        ]
    mapping = sources if isinstance(sources, dict) else {}
    issues: list[Issue] = []
    for item_id in selected:
        source = mapping.get(item_id)
        if not isinstance(source, str) or not EFFORT_SOURCE_RE.match(source.strip()):
            issues.append(
                Issue.error(
                    "EFFORT_UNSOURCED",
                    f"{SLICE_BRIEF_NAME}: {item_id} needs engineering-sourced "
                    "Effort (eng:<who>/<YYYY-MM-DD>) before freeze",
                    item_id,
                )
            )
    return issues


def _local_item_efforts(planning_dir: Path) -> dict[str, Any] | None:
    payload = _load_json_dict(planning_dir / "items.json")
    rows = payload.get("items") if payload is not None else None
    if not isinstance(rows, list):
        return None
    return {
        row["id"]: row.get("effort")
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("id"), str)
    }


def _check_selected_items_exist(planning_dir: Path, selected: list[str]) -> list[Issue]:
    efforts = _local_item_efforts(planning_dir)
    if efforts is None:
        return []
    issues: list[Issue] = []
    for item_id in selected:
        if item_id not in efforts:
            issues.append(
                Issue.error(
                    "SLICE_BRIEF_SELECTION",
                    f"{SLICE_BRIEF_NAME}: selected item {item_id} not in items.json",
                    item_id,
                )
            )
        elif efforts[item_id] is None and item_id.startswith("PRD-"):
            issues.append(
                Issue.error(
                    "EFFORT_UNSOURCED",
                    f"{SLICE_BRIEF_NAME}: {item_id} has no effort in items.json",
                    item_id,
                )
            )
    return issues


def _load_slice_brief(
    planning_dir: Path,
) -> tuple[dict[str, Any] | None, list[Issue]]:
    path = planning_dir / SLICE_BRIEF_NAME
    if not path.is_file():
        return None, []
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return None, [
            Issue.error(
                "SLICE_BRIEF_PARSE", f"{SLICE_BRIEF_NAME} is not valid YAML: {exc}"
            )
        ]
    if not isinstance(payload, dict):
        return None, [
            Issue.error("SLICE_BRIEF_SHAPE", f"{SLICE_BRIEF_NAME} must be a mapping")
        ]
    return payload, []


def check_slice_brief(planning_dir: Path) -> list[Issue]:
    """Validate slice-brief.yaml when present (fields, selection, Effort provenance)."""
    payload, load_issues = _load_slice_brief(planning_dir)
    if payload is None:
        return load_issues
    issues: list[Issue] = []
    missing = sorted(SLICE_BRIEF_REQUIRED_FIELDS - set(payload))
    if missing:
        issues.append(
            Issue.error(
                "SLICE_BRIEF_FIELDS",
                f"{SLICE_BRIEF_NAME} missing required fields: {', '.join(missing)}",
            )
        )
    issues.extend(_check_slice_brief_empty_fields(payload))
    if "pins" in payload and not isinstance(payload.get("pins"), dict):
        issues.append(
            Issue.error(
                "SLICE_BRIEF_PINS", f"{SLICE_BRIEF_NAME} pins must be a mapping", "pins"
            )
        )
    selected, selection_issues = _selected_ids(payload)
    issues.extend(selection_issues)
    issues.extend(_check_effort_sources(payload, selected))
    issues.extend(_check_selected_items_exist(planning_dir, selected))
    return issues


def _discovery_brd_frozen(discovery: Path) -> bool:
    status_path = find_phase_status_path(discovery)
    if status_path is None:
        return False
    status, _ = load_status(status_path)
    if status is None:
        return False
    levels = _levels_for_dir(status, discovery)
    brd_row = levels.get("brd")
    return isinstance(brd_row, dict) and is_frozen_rev(brd_row.get("rev"))


def check_plan_entry(planning_dir: Path) -> list[Issue]:
    """Plan entry gate: frozen BRD + valid business-case.yaml.

    Call when composing/changing PRD or when validating a dir that already
    has ``prd.md``. Discovery-only dirs (ES+MRD+BRD, no PRD) skip this.
    Looks in ``docs/discovery/`` when ``planning_dir`` is ``docs/plan/``.
    """
    issues: list[Issue] = []
    frozen = _load_frozen_levels(planning_dir)
    discovery = discovery_dir_for(planning_dir)
    if frozen is None and discovery is not None:
        frozen = _load_frozen_levels(discovery)
    brd_ok = frozen is not None and "brd" in frozen
    if not brd_ok and discovery is not None:
        brd_ok = _discovery_brd_frozen(discovery)
    if not brd_ok:
        issues.append(
            Issue.error(
                "PLAN_ENTRY_BRD",
                "Plan entry requires brd in session_state.frozen_levels "
                "(run pm-discovery freeze first)",
            )
        )
    issues.extend(check_business_case(planning_dir))
    return issues


def has_prd_doc(planning_dir: Path) -> bool:
    return (planning_dir / "prd.md").is_file() or (planning_dir / "prd.yaml").is_file()
