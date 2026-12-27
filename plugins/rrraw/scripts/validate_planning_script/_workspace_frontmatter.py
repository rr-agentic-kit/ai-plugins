"""Document frontmatter and status defaults/backfill for validate_planning_script."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from ._workspace_challenge import compute_mint_hash, is_frozen_rev
from ._workspace_paths import (
    _UNFROZEN_REV,
    default_rrr_status,
    stems_for_dir,
)
from .constants import (
    AREA_OWNERS,
    CHALLENGE_KEYS,
    DEFAULT_TRACK,
    DOC_STEMS,
    FRONTMATTER_KEYS,
    FRONTMATTER_RE,
    LEGACY_AREA_ALIASES,
    LEGACY_DOC_STEMS,
    MATURITY_VALUES,
    PARENT_DOC,
    STUB_FRONTMATTER_KEYS,
    matches_created_ts,
)

_UTC_STAMP_FMT = "%Y-%m-%dT%H:%M:%SZ"


def parse_frontmatter(text: str) -> dict[str, Any]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}
    data = yaml.safe_load(match.group(1))
    return data if isinstance(data, dict) else {}


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    data = yaml.safe_load(match.group(1))
    fm = data if isinstance(data, dict) else {}
    return fm, text[match.end() :]


def _utc_now_stamp() -> str:
    return datetime.now(UTC).strftime(_UTC_STAMP_FMT)


def _preserve_created(raw: Any, *, now_fn: Callable[[], str] | None = None) -> str:
    if isinstance(raw, datetime):
        stamp = raw if raw.tzinfo is not None else raw.replace(tzinfo=UTC)
        return stamp.astimezone(UTC).strftime(_UTC_STAMP_FMT)
    if isinstance(raw, str) and matches_created_ts(raw):
        return raw.strip()
    return (now_fn or _utc_now_stamp)()


def _frontmatter_pins(stem: str, levels: dict[str, Any]) -> dict[str, Any]:
    parent = PARENT_DOC.get(stem)
    if parent is None:
        return {}
    raw_row = levels.get(stem)
    row: dict[str, Any] = raw_row if isinstance(raw_row, dict) else {}
    raw_pins = row.get("pins")
    child_pins: dict[str, Any] = raw_pins if isinstance(raw_pins, dict) else {}
    parent_pin = child_pins.get(parent)
    raw_parent = levels.get(parent)
    parent_row: dict[str, Any] = raw_parent if isinstance(raw_parent, dict) else {}
    parent_rev = parent_row.get("rev")
    if isinstance(parent_pin, dict) and raw_parent is None:
        # Parent level lives in another area that could not be read: keep the pin.
        return {parent: dict(parent_pin)}
    if isinstance(parent_pin, dict) and is_frozen_rev(parent_rev):
        return {
            parent: {
                "rev": parent_pin.get("rev", parent_rev),
                "digest": parent_pin.get("digest"),
            }
        }
    if is_frozen_rev(parent_rev):
        return {
            parent: {
                "rev": parent_rev,
                "digest": parent_row.get("digest"),
            }
        }
    return {}


def _frontmatter_for_doc(stem: str, status: dict[str, Any] | None) -> dict[str, Any]:
    track = DEFAULT_TRACK
    rev: Any = "?"
    pins: dict[str, Any] = {}
    maturity: str | None = None
    if status is not None:
        raw_track = status.get("track")
        if raw_track is not None and str(raw_track).strip():
            track = str(raw_track)
        raw_levels = status.get("levels")
        levels: dict[str, Any] = raw_levels if isinstance(raw_levels, dict) else {}
        raw_row = levels.get(stem)
        row: dict[str, Any] = raw_row if isinstance(raw_row, dict) else {}
        status_rev = row.get("rev")
        if is_frozen_rev(status_rev):
            rev = status_rev
        pins = _frontmatter_pins(stem, levels)
        raw_maturity = row.get("maturity")
        if isinstance(raw_maturity, str) and raw_maturity in MATURITY_VALUES:
            maturity = raw_maturity
    result: dict[str, Any] = {
        "doc_type": stem,
        "track": track,
        "doc_rev": rev,
        "pins": pins,
    }
    if maturity is not None:
        result["maturity"] = maturity
    return result


def _own_frontmatter_keys(fm: dict[str, Any]) -> dict[str, Any]:
    """Keys a person added; every rewrite carries them over unchanged."""
    known = {*FRONTMATTER_KEYS, "maturity", *STUB_FRONTMATTER_KEYS}
    return {key: value for key, value in fm.items() if key not in known}


def dump_frontmatter(fm: dict[str, Any]) -> str:
    lines = [
        "---",
        f"doc_type: {fm['doc_type']}",
        f'track: "{fm["track"]}"',
    ]
    rev = fm["doc_rev"]
    if is_frozen_rev(rev):
        lines.append(f"doc_rev: {rev}")
    else:
        lines.append('doc_rev: "?"')
    maturity = fm.get("maturity")
    if isinstance(maturity, str) and maturity in MATURITY_VALUES:
        lines.append(f"maturity: {maturity}")
    pins = fm.get("pins") if isinstance(fm.get("pins"), dict) else {}
    if not pins:
        lines.append("pins: {}")
    else:
        pin_yaml = yaml.safe_dump(
            {"pins": pins}, sort_keys=False, allow_unicode=True
        ).rstrip()
        lines.append(pin_yaml)
    lines.append(f"created: {fm['created']}")
    own = _own_frontmatter_keys(fm)
    if own:
        lines.append(
            yaml.safe_dump(own, sort_keys=False, allow_unicode=True).rstrip("\n")
        )
    lines.append("---")
    return "\n".join(lines) + "\n"


def _normalize_md(text: str) -> str:
    return text if text.endswith("\n") else text + "\n"


def ensure_doc_frontmatter(
    text: str, stem: str, status: dict[str, Any] | None
) -> tuple[str, str]:
    old_fm, body = split_frontmatter(text)
    had_stub = any(key in old_fm for key in STUB_FRONTMATTER_KEYS)
    missing_required = any(key not in old_fm for key in FRONTMATTER_KEYS)
    built = _frontmatter_for_doc(stem, status)
    new_fm = {
        **built,
        "created": _preserve_created(old_fm.get("created")),
        **_own_frontmatter_keys(old_fm),
    }
    old_maturity = old_fm.get("maturity")
    if (
        "maturity" not in new_fm
        and isinstance(old_maturity, str)
        and old_maturity in MATURITY_VALUES
    ):
        new_fm["maturity"] = old_maturity
    new_text = dump_frontmatter(new_fm) + body
    new_text = _normalize_md(new_text)
    if new_text == _normalize_md(text):
        return new_text, "ok"
    aligned = False
    for key in FRONTMATTER_KEYS:
        if key == "created":
            continue
        if key in old_fm and old_fm[key] != new_fm[key]:
            aligned = True
            break
    if had_stub or aligned:
        return new_text, "fixed"
    if missing_required:
        return new_text, "created"
    return new_text, "fixed"


def has_cascade_docs(
    planning_dir: Path, *, stems: tuple[str, ...] | None = None
) -> bool:
    allowed = stems if stems is not None else stems_for_dir(planning_dir)
    check = (*allowed, *LEGACY_DOC_STEMS.keys())
    return any(
        (planning_dir / f"{stem}.md").is_file()
        or (planning_dir / f"{stem}.yaml").is_file()
        for stem in check
    )


def area_owner(planning_dir: Path) -> str | None:
    """Skill that owns the area's artifacts (``owner:`` in its status.yaml)."""
    name = LEGACY_AREA_ALIASES.get(planning_dir.name, planning_dir.name)
    return AREA_OWNERS.get(name)


def default_unfrozen_status(
    injection_version: int,
    *,
    stems: tuple[str, ...] | None = None,
    owner: str | None = None,
) -> dict[str, Any]:
    level_stems = stems if stems is not None else DOC_STEMS
    levels: dict[str, Any] = {
        doc: {"rev": "?", "digest": None, "pins": {}} for doc in level_stems
    }
    data: dict[str, Any] = {
        "claude_config_version": injection_version,
        "track": DEFAULT_TRACK,
        "product": _UNFROZEN_REV,
        "docs": _UNFROZEN_REV,
        "next": None,
        "docs_shipped": False,
        "product_status": "?",
        "levels": levels,
        "next_levels": {},
        "challenge": {},
        "next_challenge": {},
    }
    if owner is not None:
        data["owner"] = owner
    data["mint_hash"] = compute_mint_hash(data)
    return data


def _fill_status_payload(data: dict[str, Any], defaults: dict[str, Any]) -> bool:
    payload_changed = False
    payload_keys = (
        "track",
        "product",
        "docs",
        "next",
        "docs_shipped",
        "next_levels",
    )
    for key in payload_keys:
        if key not in data:
            data[key] = defaults[key]
            payload_changed = True
    return payload_changed


def _fill_status_levels(data: dict[str, Any], defaults: dict[str, Any]) -> bool:
    payload_changed = False
    if "levels" not in data or not isinstance(data["levels"], dict):
        data["levels"] = defaults["levels"]
        return True
    for doc, row in defaults["levels"].items():
        existing = data["levels"].get(doc)
        if not isinstance(existing, dict):
            data["levels"][doc] = dict(row)
            payload_changed = True
            continue
        for field_name, default_val in row.items():
            if field_name not in existing:
                existing[field_name] = default_val
                payload_changed = True
    return payload_changed


def fill_status_missing(
    data: dict[str, Any],
    injection_version: int,
    *,
    stems: tuple[str, ...] | None = None,
    owner: str | None = None,
) -> tuple[bool, bool]:
    payload_changed = False
    meta_changed = False
    defaults = default_unfrozen_status(injection_version, stems=stems)
    payload_changed |= _fill_status_payload(data, defaults)
    if owner is not None and not data.get("owner"):
        data["owner"] = owner
        meta_changed = True
    if "product_status" not in data:
        data["product_status"] = defaults["product_status"]
        meta_changed = True
    for key in CHALLENGE_KEYS:
        if key not in data or not isinstance(data.get(key), dict):
            data[key] = {}
            meta_changed = True
    payload_changed |= _fill_status_levels(data, defaults)
    if data.get("claude_config_version") != injection_version:
        data["claude_config_version"] = injection_version
        meta_changed = True
    return payload_changed, meta_changed


def fill_rrr_status_missing(data: dict[str, Any], injection_version: int) -> bool:
    defaults = default_rrr_status(injection_version)
    changed = False
    for key, value in defaults.items():
        if key not in data:
            data[key] = value
            changed = True
    if data.get("claude_config_version") != injection_version:
        data["claude_config_version"] = injection_version
        changed = True
    return changed


def _load_doc_frontmatter(
    planning_dir: Path, *, stems: tuple[str, ...] | None = None
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for doc in stems if stems is not None else stems_for_dir(planning_dir):
        path = planning_dir / f"{doc}.md"
        if path.is_file():
            result[doc] = parse_frontmatter(path.read_text(encoding="utf-8"))
    return result
