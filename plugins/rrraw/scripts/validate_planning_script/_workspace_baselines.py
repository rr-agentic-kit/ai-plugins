"""Baseline, pin, and maturity checks for validate_planning_script."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ._workspace_challenge import (
    compute_doc_digest,
    compute_mint_hash,
    is_frozen_rev,
    is_open_rev,
)
from ._workspace_frontmatter import _load_doc_frontmatter
from ._workspace_paths import (
    discovery_dir_for,
    find_phase_status_path,
    find_status_path,
    load_status,
    phase_root,
    state_path,
    stems_for_dir,
)
from .constants import (
    ITEMS_NAME,
    MATURITY_VALUES,
    PARENT_DOC,
    SESSION_STATE_NAME,
    TRACK_DIR_RE,
)
from .models import Issue, Item


def _levels_for_dir(status: dict[str, Any], planning_dir: Path) -> dict[str, Any]:
    nxt = status.get("next")
    if (
        TRACK_DIR_RE.fullmatch(planning_dir.name)
        and nxt is not None
        and planning_dir.name == str(nxt)
    ):
        raw = status.get("next_levels") or {}
    else:
        raw = status.get("levels") or {}
    return raw if isinstance(raw, dict) else {}


def _load_frozen_levels(planning_dir: Path) -> list[str] | None:
    path = state_path(planning_dir, SESSION_STATE_NAME)
    if not path.is_file() and TRACK_DIR_RE.fullmatch(planning_dir.name):
        path = state_path(planning_dir.parent, SESSION_STATE_NAME)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    frozen = payload.get("frozen_levels")
    if not isinstance(frozen, list):
        return None
    return [str(item) for item in frozen]


def _check_frozen_rev_state(
    doc: str, rev: Any, frozen_levels: list[str] | None
) -> list[Issue]:
    if is_frozen_rev(rev) and frozen_levels is not None and doc not in frozen_levels:
        return [
            Issue.error(
                "REV_WHILE_OPEN",
                f"{doc} has integer rev {rev} but is not in frozen_levels",
                doc,
            )
        ]
    return []


def _check_frontmatter_rev(
    doc: str, frontmatter: dict[str, dict[str, Any]], rev: Any
) -> list[Issue]:
    fm_rev = frontmatter.get(doc, {}).get("doc_rev")
    if is_frozen_rev(fm_rev) and is_open_rev(rev):
        return [
            Issue.error(
                "REV_WHILE_OPEN",
                f"{doc} frontmatter doc_rev is integer while status " "rev is unfrozen",
                doc,
            )
        ]
    return []


def _validate_maturity_values(doc: str, status_mat: Any, fm_mat: Any) -> list[Issue]:
    issues: list[Issue] = []
    for label, value in (("status", status_mat), ("frontmatter", fm_mat)):
        if value is None:
            continue
        if not isinstance(value, str) or value not in MATURITY_VALUES:
            issues.append(
                Issue.error(
                    "INVALID_MATURITY",
                    f"{doc} {label} maturity {value!r} not in "
                    f"{sorted(MATURITY_VALUES)}",
                    doc,
                )
            )
    return issues


def _check_maturity(
    doc: str,
    levels: dict[str, Any],
    frontmatter: dict[str, dict[str, Any]],
    rev: Any,
) -> list[Issue]:
    """Validate optional doc maturity; refuse freeze while code-extraction."""
    raw = levels.get(doc)
    row = raw if isinstance(raw, dict) else {}
    status_mat = row.get("maturity")
    fm_mat = frontmatter.get(doc, {}).get("maturity")
    issues = _validate_maturity_values(doc, status_mat, fm_mat)
    effective = fm_mat if fm_mat is not None else status_mat
    if effective != "code-extraction":
        return issues
    if is_frozen_rev(rev):
        issues.append(
            Issue.error(
                "CODE_EXTRACTION_FROZEN",
                f"{doc} maturity is code-extraction — freeze/rev mint blocked",
                doc,
            )
        )
    if is_frozen_rev(frontmatter.get(doc, {}).get("doc_rev")):
        issues.append(
            Issue.error(
                "CODE_EXTRACTION_FROZEN",
                f"{doc} frontmatter doc_rev frozen while maturity is code-extraction",
                doc,
            )
        )
    return issues


def _items_from_markdown(md_path: Path) -> list[Item]:
    from .parse import parse_markdown

    items, _ = parse_markdown(
        md_path.read_text(encoding="utf-8"), md_path.name, migrate=True
    )
    return items


def _item_from_json_row(row: Any, parent: str, items_path: Path) -> Item | None:
    if not isinstance(row, dict) or row.get("doc") != parent:
        return None
    item_id = row.get("id")
    if not isinstance(item_id, str):
        return None
    return Item(
        id=item_id,
        title=str(row.get("title", "")),
        prefix=item_id.split("-", 1)[0],
        doc=parent,
        parent=row.get("parent"),
        kind=str(row.get("kind", "leaf")),
        spec=str(row.get("spec", "draft")),
        status=row.get("status"),
        priority=row.get("priority"),
        tag=row.get("tag"),
        goal_type=row.get("goal_type"),
        reach=row.get("reach"),
        impact=row.get("impact"),
        confidence=row.get("confidence"),
        effort=row.get("effort"),
        moscow=row.get("moscow"),
        kano=row.get("kano"),
        supersedes=row.get("supersedes"),
        superseded_by=row.get("superseded_by"),
        rationale=row.get("rationale"),
        source_file=str(items_path),
        raw_keys=set(),
        raw_meta={},
    )


def _items_from_json(items_path: Path, parent: str) -> list[Item]:
    try:
        payload = json.loads(items_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    if not isinstance(payload, dict):
        return []
    raw_items = payload.get("items")
    if not isinstance(raw_items, list):
        return []
    rows = (_item_from_json_row(row, parent, items_path) for row in raw_items)
    return [item for item in rows if item is not None]


def _load_parent_items(planning_dir: Path, parent: str) -> list[Item]:
    """Items for parent digest — local dir first, else business sibling items.json."""
    from .parse import doc_md_paths

    local = doc_md_paths(planning_dir, parent)
    if local:
        return [item for path in local for item in _items_from_markdown(path)]
    discovery = discovery_dir_for(planning_dir)
    if discovery is None:
        return []
    items_path = state_path(discovery, ITEMS_NAME)
    if items_path.is_file():
        return _items_from_json(items_path, parent)
    discovery_md = discovery / f"{parent}.md"
    return _items_from_markdown(discovery_md) if discovery_md.is_file() else []


def _merged_levels_for_pins(
    planning_dir: Path, levels: dict[str, Any]
) -> dict[str, Any]:
    """Merge business status levels when the PRD pins against BRD across dirs."""
    merged = dict(levels)
    parent_missing = [
        parent
        for doc, parent in PARENT_DOC.items()
        if doc in stems_for_dir(planning_dir) and parent not in merged
    ]
    if not parent_missing:
        return merged
    discovery = discovery_dir_for(planning_dir)
    if discovery is None or discovery == phase_root(planning_dir):
        return merged
    status_path = find_phase_status_path(discovery)
    if status_path is None:
        return merged
    status, _ = load_status(status_path)
    if status is None:
        return merged
    parent_levels = _levels_for_dir(status, discovery)
    for name, row in parent_levels.items():
        if name not in merged:
            merged[name] = row
    return merged


def _check_parent_pin(
    doc: str,
    rev: Any,
    row: dict[str, Any],
    levels: dict[str, Any],
    items: list[Item],
    planning_dir: Path,
) -> list[Issue]:
    parent = PARENT_DOC.get(doc)
    if parent is None or not is_frozen_rev(rev):
        return []
    parent_row = levels.get(parent)
    parent_rev = parent_row.get("rev") if isinstance(parent_row, dict) else None
    if is_open_rev(parent_rev) or parent_rev is None:
        return [
            Issue.error(
                "PARENT_UNFROZEN",
                f"frozen {doc} but parent {parent} is still unfrozen",
                doc,
            )
        ]
    parent_items = [item for item in items if item.doc == parent]
    if not parent_items:
        parent_items = _load_parent_items(planning_dir, parent)
    live_digest = compute_doc_digest(parent_items, parent)
    pins = row.get("pins") if isinstance(row.get("pins"), dict) else {}
    pin = pins.get(parent) if isinstance(pins, dict) else None
    pin_digest = pin.get("digest") if isinstance(pin, dict) else None
    pin_rev = pin.get("rev") if isinstance(pin, dict) else None
    if pin_digest != live_digest or pin_rev != parent_rev:
        return [
            Issue.error(
                "STALE_PIN",
                f"{doc} pin for {parent} does not match parent rev/digest",
                doc,
            )
        ]
    return []


def _check_doc_baseline(
    doc: str,
    levels: dict[str, Any],
    frozen_levels: list[str] | None,
    frontmatter: dict[str, dict[str, Any]],
    items: list[Item],
    planning_dir: Path,
) -> list[Issue]:
    issues: list[Issue] = []
    raw = levels.get(doc)
    row = raw if isinstance(raw, dict) else {}
    rev = row.get("rev")
    issues.extend(_check_frozen_rev_state(doc, rev, frozen_levels))
    issues.extend(_check_frontmatter_rev(doc, frontmatter, rev))
    issues.extend(_check_maturity(doc, levels, frontmatter, rev))
    issues.extend(_check_parent_pin(doc, rev, row, levels, items, planning_dir))
    return issues


def check_baselines(planning_dir: Path, items: list[Item]) -> list[Issue]:
    status_path = find_status_path(planning_dir)
    if status_path is None:
        return []
    status, issues = load_status(status_path)
    if status is None:
        return issues
    expected = compute_mint_hash(status)
    recorded = status.get("mint_hash")
    if recorded != expected:
        issues.append(
            Issue.error(
                "HAND_BUMP",
                "frozen rev/pins/track changed without skill mint_hash",
            )
        )
    levels = _merged_levels_for_pins(
        planning_dir, _levels_for_dir(status, planning_dir)
    )
    frozen_levels = _load_frozen_levels(planning_dir)
    frontmatter = _load_doc_frontmatter(planning_dir)
    for doc in stems_for_dir(planning_dir):
        issues.extend(
            _check_doc_baseline(
                doc, levels, frozen_levels, frontmatter, items, planning_dir
            )
        )
    return issues
