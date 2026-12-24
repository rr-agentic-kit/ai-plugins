"""Path resolution and status.yaml I/O for pm_validate."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from .constants import (
    DISCOVERY_DIR,
    DISCOVERY_STEMS,
    DOC_STEMS,
    DOCS_ROOT_NAME,
    LEGACY_PLANS_DIR,
    PHASE_DIRS,
    PLAN_DIR,
    PLAN_STEMS,
    RR_DIR,
    RRR_STATUS_NAME,
    STATUS_NAME,
    TRACK_DIR_RE,
)
from .models import Issue

_UNFROZEN_REV = "0.1.0?"
_DEFAULT_TRACK = "0.1"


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


def challenge_report_path(planning_dir: Path, stem: str) -> Path:
    return planning_doc_path(planning_dir, stem, suffix=".challenge.report.md")


def docs_root(repo_root: Path, *, override: Path | None = None) -> Path:
    if override is not None:
        return resolve_within_root(override, repo_root)
    return resolve_within_root(repo_root / DOCS_ROOT_NAME, repo_root)


def rr_root(docs: Path) -> Path:
    """``docs/pm/`` — product-manager-owned tree (parking + versioned phase dirs)."""
    return docs / RR_DIR


def rrr_status_path(docs: Path) -> Path:
    """Canonical summary path: ``docs/pm/pm-status.yaml``."""
    return rr_root(docs) / RRR_STATUS_NAME


def track_phase_dir(docs: Path, track: str, phase: str) -> Path:
    """``docs/pm/{track}/{phase}/`` (phase is ``discovery`` or ``plan``)."""
    return rr_root(docs) / track / phase


def find_rrr_status_path(docs: Path) -> Path | None:
    """Prefer ``docs/pm/pm-status.yaml``; else legacy ``docs/pm-status.yaml``."""
    for path in (rrr_status_path(docs), docs / RRR_STATUS_NAME):
        if path.is_file():
            return path
    return None


def current_track(docs: Path) -> str:
    """Track from pm-status (new or legacy path); default ``0.1``."""
    path = find_rrr_status_path(docs)
    if path is not None:
        data, _ = load_status(path)
        if data is not None:
            raw = data.get("track")
            if raw is not None and str(raw).strip():
                return str(raw).strip()
    return _DEFAULT_TRACK


def phase_root(planning_dir: Path) -> Path:
    """Phase directory that owns ``status.yaml`` (``discovery/`` or ``plan/``).

    Walks up until ``status.yaml`` exists. Under version-first layout the phase
    parent is a track dir matching ``TRACK_DIR_RE``. Accepts legacy
    ``docs/plans/`` and phase-first ``docs/{phase}/`` when those still have a
    local status.yaml.
    """
    current = planning_dir.resolve()
    for candidate in (current, *current.parents):
        if (candidate / STATUS_NAME).is_file():
            return candidate
    return planning_dir


def plans_root(planning_dir: Path) -> Path:
    """Alias for :func:`phase_root` (legacy name kept for callers/tests)."""
    return phase_root(planning_dir)


def track_for_phase(planning_dir: Path) -> str | None:
    """Track dir name when phase lives under ``docs/pm/{track}/{phase}/``."""
    root = phase_root(planning_dir)
    parent = root.parent
    if TRACK_DIR_RE.fullmatch(parent.name):
        return parent.name
    return None


def find_phase_status_path(phase_dir: Path) -> Path | None:
    path = phase_root(phase_dir) / STATUS_NAME
    return path if path.is_file() else None


def find_status_path(planning_dir: Path) -> Path | None:
    return find_phase_status_path(planning_dir)


def phase_name(planning_dir: Path) -> str | None:
    root = phase_root(planning_dir)
    if root.name in PHASE_DIRS:
        return root.name
    if root.name == LEGACY_PLANS_DIR:
        return LEGACY_PLANS_DIR
    return None


def stems_for_dir(planning_dir: Path) -> tuple[str, ...]:
    name = phase_name(planning_dir)
    if name == DISCOVERY_DIR:
        return DISCOVERY_STEMS
    if name == PLAN_DIR:
        return PLAN_STEMS
    return DOC_STEMS


def discovery_dir_for(planning_dir: Path) -> Path | None:
    """Sibling discovery phase under the same track (or legacy phase-first).

    Version-first: ``docs/pm/{track}/plan`` → ``docs/pm/{track}/discovery``.
    Legacy phase-first: ``docs/plan`` → ``docs/discovery`` (migration window).
    """
    root = phase_root(planning_dir)
    if root.name == PLAN_DIR:
        candidate = root.parent / DISCOVERY_DIR
        return candidate if candidate.is_dir() else None
    if root.name == DISCOVERY_DIR:
        return root
    return None


def default_rrr_status(
    injection_version: int,
    *,
    phase: str = "discovery",
    summary: str = "Discovering — not started",
) -> dict[str, Any]:
    return {
        "claude_config_version": injection_version,
        "track": _DEFAULT_TRACK,
        "phase": phase,
        "docs": _UNFROZEN_REV,
        "discovery_complete": False,
        "next": None,
        "summary": summary,
    }


def load_status(path: Path) -> tuple[dict[str, Any] | None, list[Issue]]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return None, [Issue.error("HAND_BUMP", f"{path.name}: {exc}")]
    if not isinstance(data, dict):
        return None, [Issue.error("HAND_BUMP", f"{path.name} must be a mapping")]
    return data, []


def write_status_yaml(path: Path, data: dict[str, Any]) -> None:
    dumped = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    path.write_text(dumped, encoding="utf-8")
