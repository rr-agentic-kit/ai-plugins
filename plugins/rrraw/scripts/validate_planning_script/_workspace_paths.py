"""Path resolution and status.yaml I/O for validate_planning_script."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from .constants import (
    AREA_DIRS,
    AREA_STEMS,
    BUSINESS_DIR,
    CHALLENGE_REPORT_SUFFIX,
    DEFAULT_TRACK,
    DISCOVERY_DIR,
    DISCOVERY_STEMS,
    DOC_STEMS,
    DOCS_ROOT_NAME,
    INBOX_DIR,
    LEGACY_AREA_ALIASES,
    LEGACY_PLANS_DIR,
    PLAN_DIR,
    REQUIREMENTS_DIR,
    RR_DIR,
    RRR_STATUS_NAME,
    SLICES_DIR,
    STATE_DIR,
    STATUS_NAME,
    TASKS_DIR,
    TECH_NAME,
    TRACK_DIR_RE,
)
from .models import Issue
from .yaml_file import read_yaml

_UNFROZEN_REV = "0.1.0?"


def resolve_within_root(path: Path, root: Path) -> Path:
    """Confine path under root using resolve + prefix check (Sonar S2083 sanitizer)."""
    resolved = path.resolve()
    root_resolved = root.resolve()
    resolved_s = str(resolved)
    root_s = str(root_resolved)
    if resolved_s != root_s and not resolved_s.startswith(f"{root_s}{os.sep}"):
        raise ValueError(f"{path} is outside repo root {root}")
    return resolved


def planning_doc_path(planning_dir: Path, stem: str, *, suffix: str = ".md") -> Path:
    if stem not in DOC_STEMS:
        raise ValueError(f"invalid planning doc stem: {stem!r}")
    path = (planning_dir / f"{stem}{suffix}").resolve()
    root = planning_dir.resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"{path} is outside planning dir {root}")
    return path


def state_path(planning_dir: Path, name: str) -> Path:
    """Resolve one skill-owned state file of an area.

    ``{area}/_state/{name}`` is canonical. An unmigrated tree keeps the file next
    to the docs: that path wins only when it exists and the canonical one does not.
    """
    canonical = planning_dir / STATE_DIR / name
    legacy = planning_dir / name
    if not canonical.exists() and legacy.exists():
        return legacy
    return canonical


def challenge_report_path(planning_dir: Path, stem: str) -> Path:
    if stem not in DOC_STEMS:
        raise ValueError(f"invalid planning doc stem: {stem!r}")
    path = state_path(planning_dir, f"{stem}{CHALLENGE_REPORT_SUFFIX}").resolve()
    root = planning_dir.resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"{path} is outside planning dir {root}")
    return path


def scalar_text(value: object) -> str | None:
    """A yaml scalar as text; None for anything else.

    A nested value is never formatted: a small file of yaml aliases can expand to
    gigabytes of text. An integer above Python's limit for printing gives None too.
    """
    if not isinstance(value, str | int | float):
        return None
    try:
        return str(value).strip()
    except ValueError:
        return None


def is_track(value: object) -> bool:
    """True for a ``major.minor`` track such as ``0.1``."""
    return TRACK_DIR_RE.fullmatch(scalar_text(value) or "") is not None


def docs_root(repo_root: Path, *, override: Path | None = None) -> Path:
    if override is not None:
        return resolve_within_root(override, repo_root)
    return resolve_within_root(repo_root / DOCS_ROOT_NAME, repo_root)


def rr_root(docs: Path) -> Path:
    """``docs/rr/``: rrraw-owned tree (summary, inbox, slices, tasks, tracks)."""
    return docs / RR_DIR


def tasks_dir(docs: Path) -> Path:
    """``docs/rr/tasks/``: global task tree (registry + slices; not CoW'd)."""
    return rr_root(docs) / TASKS_DIR


def slices_dir(docs: Path) -> Path:
    """``docs/rr/slices/``: global ``{slice_id}/slice.yaml`` kernels (not CoW'd)."""
    return rr_root(docs) / SLICES_DIR


def inbox_dir(docs: Path) -> Path:
    """``docs/rr/inbox/``: ``future.md``, ``tech.md``, ``later.md``."""
    return rr_root(docs) / INBOX_DIR


def rrr_status_path(docs: Path) -> Path:
    """Canonical summary path: ``docs/rr/status.yaml``."""
    return rr_root(docs) / STATUS_NAME


def track_phase_dir(docs: Path, track: str, area: str) -> Path:
    """``docs/rr/{track}/{area}/`` (``business``, ``requirements``, ``solution``)."""
    return rr_root(docs) / track / area


def find_rrr_status_path(docs: Path) -> Path | None:
    """Summary status: ``docs/rr/status.yaml``, else its two legacy locations."""
    for path in (
        rrr_status_path(docs),
        rr_root(docs) / RRR_STATUS_NAME,
        docs / RRR_STATUS_NAME,
    ):
        if path.is_file():
            return path
    return None


def current_track(docs: Path) -> str:
    """Track from the summary status (new or legacy path); default ``0.1``."""
    path = find_rrr_status_path(docs)
    if path is not None:
        data, _ = load_status(path)
        if data is not None:
            return scalar_text(data.get("track")) or DEFAULT_TRACK
    return DEFAULT_TRACK


def phase_root(planning_dir: Path) -> Path:
    """Area directory that owns the detail ``status.yaml``.

    Walks up until ``_state/status.yaml`` (or a legacy in-dir ``status.yaml``)
    exists. The walk stops at ``docs/rr/``: the ``status.yaml`` there is the
    project summary, never an area status.
    """
    current = planning_dir.resolve()
    for candidate in (current, *current.parents):
        if candidate.name == RR_DIR:
            break
        if candidate.name == STATE_DIR:
            continue
        if state_path(candidate, STATUS_NAME).is_file():
            return candidate
    return planning_dir


def plans_root(planning_dir: Path) -> Path:
    """Alias for :func:`phase_root` (legacy name kept for callers/tests)."""
    return phase_root(planning_dir)


def track_for_phase(planning_dir: Path) -> str | None:
    """Track dir name when the area lives under ``docs/rr/{track}/{area}/``."""
    root = phase_root(planning_dir)
    parent = root.parent
    if TRACK_DIR_RE.fullmatch(parent.name):
        return parent.name
    return None


def find_phase_status_path(phase_dir: Path) -> Path | None:
    path = state_path(phase_root(phase_dir), STATUS_NAME)
    return path if path.is_file() else None


def find_status_path(planning_dir: Path) -> Path | None:
    return find_phase_status_path(planning_dir)


def phase_name(planning_dir: Path) -> str | None:
    """Area name; legacy ``discovery``/``plan`` dirs read as their area."""
    name = phase_root(planning_dir).name
    if name in AREA_DIRS:
        return name
    if name == LEGACY_PLANS_DIR:
        return LEGACY_PLANS_DIR
    return LEGACY_AREA_ALIASES.get(name)


def stems_for_dir(planning_dir: Path) -> tuple[str, ...]:
    return AREA_STEMS.get(phase_name(planning_dir) or "", DOC_STEMS)


def discovery_dir_for(planning_dir: Path) -> Path | None:
    """Business area for a planning dir (itself, or the sibling on its track).

    A dir and its sibling normally use the same naming generation; the other
    generation is tried second so a partly migrated track still resolves.
    """
    root = phase_root(planning_dir)
    if root.name in (BUSINESS_DIR, DISCOVERY_DIR):
        return root
    siblings = {
        REQUIREMENTS_DIR: (BUSINESS_DIR, DISCOVERY_DIR),
        PLAN_DIR: (DISCOVERY_DIR, BUSINESS_DIR),
    }.get(root.name, ())
    found = [path for name in siblings if (path := root.parent / name).is_dir()]
    # An empty dir of one generation must not hide the docs in the other.
    used = [path for path in found if _has_planning_files(path)]
    return next(iter(used or found), None)


def _has_planning_files(area_dir: Path) -> bool:
    return state_path(area_dir, STATUS_NAME).is_file() or any(
        (area_dir / f"{stem}.md").is_file() for stem in DISCOVERY_STEMS
    )


def tech_inbox_path(planning_dir: Path) -> Path:
    """``docs/rr/inbox/tech.md`` for a track area; next to the docs elsewhere.

    An unmigrated ``docs/rr/tech.md`` is still the inbox: a second file would be in
    the way of its migration.
    """
    if TRACK_DIR_RE.fullmatch(planning_dir.parent.name):
        rr = planning_dir.parent.parent
        if rr.name == RR_DIR:
            current = inbox_dir(rr.parent) / TECH_NAME
            legacy = rr / TECH_NAME
            return legacy if legacy.is_file() and not current.exists() else current
    return planning_dir / TECH_NAME


def default_rrr_status(
    injection_version: int,
    *,
    phase: str = "discovery",
    summary: str = "Discovering — not started",
) -> dict[str, Any]:
    return {
        "claude_config_version": injection_version,
        "track": DEFAULT_TRACK,
        "phase": phase,
        "product": _UNFROZEN_REV,
        "docs": _UNFROZEN_REV,
        "discovery_complete": False,
        "docs_shipped": False,
        "product_status": "?",
        "next": None,
        "summary": summary,
    }


def load_status(path: Path) -> tuple[dict[str, Any] | None, list[Issue]]:
    data, problem = read_yaml(path)
    if problem is not None:
        return None, [Issue.error("HAND_BUMP", f"{path.name}: {problem}")]
    if not isinstance(data, dict):
        return None, [Issue.error("HAND_BUMP", f"{path.name} must be a mapping")]
    return data, []


def write_status_yaml(path: Path, data: dict[str, Any]) -> None:
    dumped = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    path.write_text(dumped, encoding="utf-8")
