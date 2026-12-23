"""Decision backlog: ``docs/rr/decisions.yaml``.

The schema file owns the format. This module adds the rules that compare two
places: an entry with its track's posture, with other entries, and with a ledger.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .constants import (
    DECISIONS_NAME,
    DECISIONS_SCHEMA_PATH,
    HORIZONS_BY_POSTURE,
    LEDGER_NAME,
    RR_DIR,
)
from .models import Issue
from .workspace import phase_root, state_path, track_for_phase
from .yaml_file import SchemaFile, duplicate_id_issues, read_yaml

_DECISIONS_FILE = SchemaFile(
    name=DECISIONS_NAME,
    schema_path=DECISIONS_SCHEMA_PATH,
    parse_code="DECISIONS_PARSE",
    schema_code="DECISIONS_SCHEMA",
    id_fields={"decisions": "id"},
)


def rr_dir_for(planning_dir: Path) -> Path | None:
    """``docs/rr/`` when ``planning_dir`` is in ``docs/rr/{track}/{area}/``."""
    area = planning_dir.resolve()
    if track_for_phase(area) is None:
        return None
    rr = phase_root(area).parent.parent
    return rr if rr.name == RR_DIR else None


def load_decisions(rr: Path) -> tuple[dict[str, Any] | None, list[Issue]]:
    """The backlog when its format is right; None without an issue: no file."""
    return _DECISIONS_FILE.load(rr / DECISIONS_NAME)


def due_problem(due: str, posture: str, track: str) -> str | None:
    """Why ``due`` is not a horizon of the track's posture, or None when it is."""
    horizons = HORIZONS_BY_POSTURE[posture]
    if due in horizons:
        return None
    return f"due must be {'|'.join(horizons)} on {posture} track {track}, got {due}"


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
    problem = due_problem(due, posture, track)
    return [Issue.error("DECISIONS_DUE", problem, entry["id"])] if problem else []


def _check_chosen(entry: dict[str, Any]) -> list[Issue]:
    status, has_outcome = entry["status"], entry["chosen"] is not None
    if status == "decided" and not has_outcome:
        message = "status decided needs a chosen"
    elif status in {"open", "assumed"} and has_outcome:
        message = f"chosen must be null while status is {status}"
    else:
        return []
    return [Issue.error("DECISIONS_CHOSEN", message, entry["id"])]


def _read_rationale_ids(ledger_path: Path) -> tuple[frozenset[object], str | None]:
    """Rationale ids of a ledger, or no ids and the reason it cannot be read."""
    if not ledger_path.is_file():
        return frozenset(), f"{ledger_path.name} does not exist"
    ledger, problem = read_yaml(ledger_path)
    if problem is not None:
        return frozenset(), f"{ledger_path.name} is not valid YAML"
    rationales = ledger.get("rationales") if isinstance(ledger, dict) else None
    return frozenset(rationales if isinstance(rationales, dict) else ()), None


def _check_rationale_refs(entries: list[dict[str, Any]], rr: Path) -> list[Issue]:
    issues: list[Issue] = []
    ledgers: dict[Path, tuple[frozenset[object], str | None]] = {}
    for entry in entries:
        ref = entry.get("rationale_ref")
        if ref is None:
            continue
        area, _, rationale_id = ref.partition("#")
        path = state_path(rr / entry["track"] / area, LEDGER_NAME)
        if path not in ledgers:  # many entries share one ledger: read it once
            ledgers[path] = _read_rationale_ids(path)
        known_ids, problem = ledgers[path]
        if problem is None and rationale_id not in known_ids:
            problem = f"{path.name} has no {rationale_id}"
        if problem is not None:
            message = f"rationale_ref {ref} on track {entry['track']}: {problem}"
            issues.append(Issue.error("DECISIONS_RATIONALE", message, entry["id"]))
    return issues


def _cross_check(data: dict[str, Any], rr: Path) -> list[Issue]:
    """The rules a schema cannot express; ``data`` already passes the schema."""
    entries: list[dict[str, Any]] = data["decisions"]
    issues = duplicate_id_issues(
        "DECISIONS_DUPLICATE_ID", (entry["id"] for entry in entries)
    )
    for entry in entries:
        issues.extend(_check_due(entry, data["postures"]))
        issues.extend(_check_chosen(entry))
    issues.extend(_check_rationale_refs(entries, rr))
    return issues


def check_decisions(planning_dir: Path) -> list[Issue]:
    """Validate the project's decision backlog from any of its area dirs.

    The backlog is global, so every area reports the whole file. No file is fine:
    it is created with the first entry. Schema errors come alone, because the
    other checks need well-formed entries.
    """
    rr = rr_dir_for(planning_dir)
    if rr is None:
        return []
    data, issues = load_decisions(rr)
    return issues if data is None else _cross_check(data, rr)
