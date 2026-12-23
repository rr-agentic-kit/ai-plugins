"""Decision backlog: ``docs/rr/decisions.yaml``.

The schema file owns the format. This module adds the rules that compare two
places: an entry with its track's posture, with other entries, and with a ledger.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from .constants import (
    DECISIONS_NAME,
    DECISIONS_SCHEMA_PATH,
    HORIZONS_BY_POSTURE,
    LEDGER_NAME,
    RR_DIR,
)
from .models import Issue
from .schema_check import Violation, check_against_schema
from .workspace import phase_root, state_path, track_for_phase


def _rr_dir_for(planning_dir: Path) -> Path | None:
    """``docs/rr/`` when ``planning_dir`` is in ``docs/rr/{track}/{area}/``."""
    area = planning_dir.resolve()
    if track_for_phase(area) is None:
        return None
    rr = phase_root(area).parent.parent
    return rr if rr.name == RR_DIR else None


def _read_yaml(path: Path) -> tuple[object, str | None]:
    """Parsed content, or None and the reason it cannot be read."""
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")), None
    # ValueError: bad UTF-8 or bad date. RecursionError: absurd nesting.
    except (yaml.YAMLError, ValueError, RecursionError) as exc:
        return None, str(exc)


def _entry_id(data: object, violation: Violation) -> str | None:
    """Id of the entry a violation is in, when the entry has a readable one."""
    match violation.path:
        case ("decisions", int(index), *_) if isinstance(data, dict):
            entry = data["decisions"][index]
            entry_id = entry.get("id") if isinstance(entry, dict) else None
            return entry_id if isinstance(entry_id, str) else None
    return None


def _check_duplicate_ids(entries: list[dict[str, Any]]) -> list[Issue]:
    counts = Counter(entry["id"] for entry in entries)
    return [
        Issue.error("DECISIONS_DUPLICATE_ID", f"used by {count} entries", entry_id)
        for entry_id, count in counts.items()
        if count > 1
    ]


def _check_due(entry: dict[str, Any], postures: dict[str, str]) -> list[Issue]:
    track, due = entry["track"], entry["due"]
    posture = postures.get(track)
    if posture is None:
        return [
            Issue.error(
                "DECISIONS_POSTURE",
                f"track {track} has no entry in postures",
                entry["id"],
            )
        ]
    horizons = HORIZONS_BY_POSTURE[posture]
    if due in horizons:
        return []
    return [
        Issue.error(
            "DECISIONS_DUE",
            f"due must be {'|'.join(horizons)} on {posture} track {track}, got {due}",
            entry["id"],
        )
    ]


def _check_chosen(entry: dict[str, Any]) -> list[Issue]:
    if entry["status"] != "decided" or entry["chosen"] is not None:
        return []
    return [
        Issue.error("DECISIONS_CHOSEN", "status decided needs a chosen", entry["id"])
    ]


def _find_rationale(ledger_path: Path, rationale_id: str) -> str | None:
    """Why the rationale does not resolve; None when it does."""
    if not ledger_path.is_file():
        return f"{ledger_path.name} does not exist"
    ledger, problem = _read_yaml(ledger_path)
    if problem is not None:
        return f"{ledger_path.name} is not valid YAML"
    rationales = ledger.get("rationales") if isinstance(ledger, dict) else None
    if isinstance(rationales, dict) and rationale_id in rationales:
        return None
    return f"{ledger_path.name} has no {rationale_id}"


def _check_rationale_ref(entry: dict[str, Any], rr: Path) -> list[Issue]:
    ref = entry.get("rationale_ref")
    if ref is None:
        return []
    area, _, rationale_id = ref.partition("#")
    track = entry["track"]
    ledger_path = state_path(rr / track / area, LEDGER_NAME)
    problem = _find_rationale(ledger_path, rationale_id)
    if problem is None:
        return []
    return [
        Issue.error(
            "DECISIONS_RATIONALE",
            f"rationale_ref {ref} on track {track}: {problem}",
            entry["id"],
        )
    ]


def check_decisions(planning_dir: Path) -> list[Issue]:
    """Validate the project's decision backlog from any of its area dirs.

    The backlog is global, so every area reports the whole file. No file is fine:
    it is created with the first entry. Schema errors come alone, because the
    other checks need well-formed entries.
    """
    rr = _rr_dir_for(planning_dir)
    if rr is None:
        return []
    path = rr / DECISIONS_NAME
    if not path.is_file():
        return []
    data, problem = _read_yaml(path)
    if problem is not None:
        return [
            Issue.error("DECISIONS_PARSE", f"{path.name} is not valid YAML: {problem}")
        ]
    schema = json.loads(DECISIONS_SCHEMA_PATH.read_text(encoding="utf-8"))
    violations = check_against_schema(data, schema)
    if violations or not isinstance(data, dict):
        return [
            Issue.error(
                "DECISIONS_SCHEMA",
                f"{path.name} {violation.format()}",
                _entry_id(data, violation),
            )
            for violation in violations
        ]
    entries: list[dict[str, Any]] = data["decisions"]
    issues = _check_duplicate_ids(entries)
    for entry in entries:
        issues.extend(_check_due(entry, data["postures"]))
        issues.extend(_check_chosen(entry))
        issues.extend(_check_rationale_ref(entry, rr))
    return issues
