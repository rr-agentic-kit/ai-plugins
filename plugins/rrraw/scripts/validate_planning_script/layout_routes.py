"""Pure routing: a legacy relative path -> its path in the new layout. No I/O."""

from __future__ import annotations

from pathlib import Path

from .constants import (
    AGENT_PLAN_NAME,
    BUSINESS_CASE_NAME,
    BUSINESS_DIR,
    CHALLENGE_REPORT_SUFFIX,
    DISCOVERY_DIR,
    DISCOVERY_STEMS,
    DOC_STEMS,
    EXECUTE_SLICE_NAME,
    INBOX_DIR,
    INBOX_NAMES,
    ITEMS_NAME,
    LEDGER_NAME,
    LEGACY_DOC_STEMS,
    LEGACY_PLANNING_DIR,
    LEGACY_PLANS_DIR,
    NOTES_SUFFIX,
    PLAN_DIR,
    PLAN_STEMS,
    RAW_HISTORY_NAME,
    REQUIREMENTS_DIR,
    RRR_STATUS_NAME,
    SESSION_STATE_NAME,
    SOLUTION_DIR,
    STATE_DIR,
    STATUS_NAME,
    canonicalize_doc_stem,
)
from .layout_model import RANK_DEFAULT, RANK_DOC, RANK_SESSION, RANK_STATUS, Parts

FLAT_DIRS = (LEGACY_PLANS_DIR, LEGACY_PLANNING_DIR)
PHASE_DIRS = (DISCOVERY_DIR, PLAN_DIR)
_STATE_FILES = frozenset({STATUS_NAME, SESSION_STATE_NAME, ITEMS_NAME, LEDGER_NAME})
_SOLUTION_DOCS = frozenset({"constitution.md", "architecture.md"})
_SOLUTION_SUBDIRS = frozenset({"deltas", "constitution", "adrs"})
# The only doc directory rrraw kept in a flat layout. ``adrs/`` is anybody's name.
_FLAT_SUBDIR = "deltas"
_SOLUTION_STEMS = frozenset({"constitution", "architecture"})
_RESEARCH_REPORT = "research-report.md"
_BUSINESS_STEMS = frozenset({*DISCOVERY_STEMS, *LEGACY_DOC_STEMS})
CASCADE_STEMS = frozenset({*DOC_STEMS, *LEGACY_DOC_STEMS})
DOC_SUFFIXES = frozenset({".md", ".yaml"})
# Flat dirs are shared with other tools: only names rrraw wrote there may move.
# These names are rrraw's own, so one of them marks the directory as an rrraw one.
_FLAT_MARKERS = frozenset({BUSINESS_CASE_NAME, EXECUTE_SLICE_NAME, RRR_STATUS_NAME})
# Any tool may use these names: they move only out of a marked directory.
_FLAT_NAMES = frozenset(
    {
        _RESEARCH_REPORT,
        AGENT_PLAN_NAME,  # no marker: an old generated copy may stay for good
        "assumptions.md",
        "opportunity-tree.md",
        "interview-synthesis.md",
        "pretotype-brief.md",
        "challenge-report.md",
        "frd.md",
        "frd.yaml",
    }
)


# OS litter: moves with its directory when it can, is never worth a conflict.
JUNK_NAMES = frozenset({".DS_Store", "Thumbs.db", "desktop.ini"})


def _sidecar_stem(parts: Parts) -> str | None:
    if len(parts) != 1:
        return None
    for suffix in (CHALLENGE_REPORT_SUFFIX, NOTES_SUFFIX):
        if parts[0].endswith(suffix):
            return parts[0].removesuffix(suffix)
    return None


def _is_solution_doc(parts: Parts) -> bool:
    name = parts[0]
    if name in _SOLUTION_SUBDIRS:
        return True
    return len(parts) == 1 and (
        name in _SOLUTION_DOCS
        or (name.startswith("architecture.") and name.endswith(".md"))
    )


def _is_shared_state(parts: Parts) -> bool:
    return parts[0] == RAW_HISTORY_NAME or (
        len(parts) == 1 and parts[0] in _STATE_FILES
    )


def split_state(parts: Parts) -> tuple[bool, Parts]:
    if len(parts) > 1 and parts[0] == STATE_DIR:
        return True, parts[1:]
    return False, parts


def route_area(parts: Parts, area: str) -> Parts:
    """``{discovery|plan}/<parts>`` -> ``{area}/...`` inside the track."""
    in_state, parts = split_state(parts)
    sidecar = _sidecar_stem(parts)
    if sidecar in _SOLUTION_STEMS:
        return (SOLUTION_DIR, STATE_DIR, *parts)
    if in_state or sidecar is not None or _is_shared_state(parts):
        return (area, STATE_DIR, *parts)
    if area == REQUIREMENTS_DIR and _is_solution_doc(parts):
        return (SOLUTION_DIR, *parts)
    return (area, *parts)


def route_flat(parts: Parts) -> Parts | None:
    """``plans/<parts>`` -> path inside the track; None when the owner is shared."""
    in_state, parts = split_state(parts)
    sidecar = _sidecar_stem(parts)
    if sidecar is not None:
        if sidecar in _SOLUTION_STEMS:
            area = SOLUTION_DIR
        elif canonicalize_doc_stem(sidecar) in PLAN_STEMS:
            area = REQUIREMENTS_DIR
        else:
            area = BUSINESS_DIR
        return (area, STATE_DIR, *parts)
    if in_state or _is_shared_state(parts):
        return None
    if _is_solution_doc(parts):
        return (SOLUTION_DIR, *parts)
    if parts == (_RESEARCH_REPORT,) or Path(parts[0]).stem in PLAN_STEMS:
        return (REQUIREMENTS_DIR, *parts)
    return (BUSINESS_DIR, *parts)


def possible_routes(parts: Parts, area: str | None) -> list[Parts]:
    rel = route_flat(parts) if area is None else route_area(parts, area)
    if rel is not None:
        return [rel]
    _, state_parts = split_state(parts)
    return [(a, STATE_DIR, *state_parts) for a in (BUSINESS_DIR, REQUIREMENTS_DIR)]


def is_flat_marker(parts: Parts) -> bool:
    """True when only rrraw can have written this file in a flat directory."""
    in_state, parts = split_state(parts)
    if in_state or _is_shared_state(parts):
        return True
    if len(parts) != 1:
        return False
    path = Path(parts[0])
    return (
        path.name in _FLAT_MARKERS
        or _sidecar_stem(parts) in CASCADE_STEMS | _SOLUTION_STEMS
        or (path.stem in CASCADE_STEMS and path.suffix in DOC_SUFFIXES)
    )


def is_flat_file(parts: Parts) -> bool:
    """True when rrraw writes this name in a flat directory it uses."""
    if is_flat_marker(parts) or _sidecar_stem(parts) is not None:
        return True
    if len(parts) != 1:
        return parts[0] == _FLAT_SUBDIR
    return _is_solution_doc(parts) or parts[0] in _FLAT_NAMES or parts[0] in INBOX_NAMES


def route_parking(name: str, *, nested: bool = False) -> Parts | None:
    """Summary, tripwire and inbox files -> path under ``docs/rr/``.

    The summary and tripwire of a ``plans/{track}/`` fork do not speak for the
    whole project, so only its inbox files leave the track.
    """
    if name in INBOX_NAMES:
        return (INBOX_DIR, name)
    if nested:
        return None
    return {RRR_STATUS_NAME: (STATUS_NAME,), AGENT_PLAN_NAME: (AGENT_PLAN_NAME,)}.get(
        name
    )


def rank(rel: Parts) -> int:
    """Move order for a destination relative to ``docs/rr/{track}``."""
    if rel[-1] == SESSION_STATE_NAME and STATE_DIR in rel:
        return RANK_SESSION
    if rel[-1] == STATUS_NAME and STATE_DIR in rel:
        return RANK_STATUS
    if owner_evidence(rel) is not None:
        return RANK_DOC
    return RANK_DEFAULT


def owner_evidence(rel: Parts) -> str | None:
    """Area whose docs this destination proves are present, if any."""
    if len(rel) < 2 or STATE_DIR in rel:
        return None
    area, *inner = rel
    if area == SOLUTION_DIR:
        return REQUIREMENTS_DIR
    path = Path(inner[0])
    if len(inner) == 1 and path.suffix in DOC_SUFFIXES:
        if area == BUSINESS_DIR and path.stem in _BUSINESS_STEMS:
            return BUSINESS_DIR
        if area == REQUIREMENTS_DIR and (
            path.stem in PLAN_STEMS or path.name == _RESEARCH_REPORT
        ):
            return REQUIREMENTS_DIR
    return None
