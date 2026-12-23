"""Decide which area owns the state files a flat ``docs/plans/`` shares."""

from __future__ import annotations

from pathlib import Path

from .constants import (
    BUSINESS_DIR,
    REQUIREMENTS_DIR,
    SLICE_NAME,
    SLICES_DIR,
    SOLUTION_DIR,
    STATE_DIR,
)
from .layout_model import WHY_OWNER, Candidate, Source
from .layout_routes import (
    JUNK_NAMES,
    owner_evidence,
    possible_routes,
    rank,
    split_state,
)
from .layout_scan import track_from_status_file
from .workspace import rr_root


def _evidence(candidates: list[Candidate], source: Source, track_dir: Path) -> set[str]:
    """Areas of ``track_dir`` that one source's destinations prove to have docs."""
    slices = track_dir.parent / SLICES_DIR
    found: set[str] = set()
    for dest in (dest for item in candidates for dest in (item.dest, *item.claims)):
        if dest.is_relative_to(track_dir):
            owner = owner_evidence(dest.relative_to(track_dir).parts)
            if owner is not None:
                found.add(owner)
        elif dest.is_relative_to(slices) and source.track in (None, track_dir.name):
            found.add(REQUIREMENTS_DIR)
    return found


def _existing_evidence(track_dir: Path) -> set[str]:
    found: set[str] = set()
    for area in (BUSINESS_DIR, REQUIREMENTS_DIR, SOLUTION_DIR):
        area_dir = track_dir / area
        if not area_dir.is_dir():
            continue
        for child in area_dir.iterdir():
            owner = owner_evidence((area, child.name))
            if owner is not None and child.name not in JUNK_NAMES:
                found.add(owner)
    if REQUIREMENTS_DIR not in found and _has_slice(track_dir):
        found.add(REQUIREMENTS_DIR)
    return found


def _has_slice(track_dir: Path) -> bool:
    """True when a global slice belongs to this track."""
    slices = track_dir.parent / SLICES_DIR
    return any(
        track_from_status_file(path) == track_dir.name
        for path in slices.glob(f"*/{SLICE_NAME}")
    )


def _state_areas(candidates: list[Candidate], track_dir: Path) -> set[str]:
    """Areas that have state files in this track, now or once these files moved."""
    areas = (BUSINESS_DIR, REQUIREMENTS_DIR)
    dests = [dest for item in candidates for dest in (item.dest, *item.claims)]
    return {
        area
        for area in areas
        if (track_dir / area / STATE_DIR).is_dir()
        or any(dest.is_relative_to(track_dir / area / STATE_DIR) for dest in dests)
    }


def _shared_owner(own: set[str], others: set[str], with_state: set[str]) -> str | None:
    """Area that owns a flat dir's shared state files, or None when unclear.

    ``own`` is what the flat dir itself holds, ``others`` what the rest of the
    track holds. Once the docs of a flat dir have moved, only ``others`` is left,
    so any answer that could differ between two runs has to be None.
    """
    if BUSINESS_DIR in own:
        return BUSINESS_DIR
    if REQUIREMENTS_DIR in own:
        return None if BUSINESS_DIR in others else REQUIREMENTS_DIR
    if others:
        return next(iter(others)) if len(others) == 1 else None
    if len(with_state) > 1:
        return None
    return next(iter(with_state), BUSINESS_DIR)


def shared_candidates(
    sources: list[Source], planned: list[tuple[list[Candidate], list[Path]]], docs: Path
) -> list[Candidate]:
    """Place the state files of flat dirs in the area that owns their docs."""
    routed = [item for own, _ in planned for item in own]
    found: list[Candidate] = []
    for index, source in enumerate(sources):
        own, files = planned[index]
        if not files or source.track is None:
            continue
        track_dir = rr_root(docs) / source.track
        others = _existing_evidence(track_dir)
        for other, (theirs, _) in enumerate(planned):
            if other != index:
                others |= _evidence(theirs, sources[other], track_dir)
        owner = _shared_owner(
            _evidence(own, source, track_dir), others, _state_areas(routed, track_dir)
        )
        found.extend(_owned_state(src, source, track_dir, owner) for src in files)
    return found


def _owned_state(
    src: Path, source: Source, track_dir: Path, owner: str | None
) -> Candidate:
    parts = src.relative_to(source.root).parts
    if owner is None:
        claims = [track_dir.joinpath(*rel) for rel in possible_routes(parts, None)]
        return Candidate(src, track_dir, WHY_OWNER, claims=tuple(claims))
    rel = (owner, STATE_DIR, *split_state(parts)[1])
    return Candidate(src, track_dir.joinpath(*rel), None, rank(rel))
