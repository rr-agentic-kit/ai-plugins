"""Move older docs layouts to ``docs/rr/{track}/{business,requirements,solution}/``.

Two steps. :func:`plan_migration` reads the tree and maps every legacy file
straight to its final path; it writes nothing. :func:`migrate_layout` executes
that plan one file at a time.

Safety contract: a file moves only when its destination is free. An occupied
destination, two sources for one destination, a symlink, or an unclear owner is a
conflict: the source stays where it is and is reported. Nothing is deleted except
source directories that end up empty. ``docs/rr/tasks/`` is never read or moved.
``docs/plans/`` and ``docs/planning/`` are common names, so only files rrraw is
known to write there move; everything else in them is left alone.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import tempfile
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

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
    LEGACY_AREA_ALIASES,
    LEGACY_DOC_STEMS,
    LEGACY_PLANNING_DIR,
    LEGACY_PLANS_DIR,
    NOTES_SUFFIX,
    PLAN_DIR,
    PLAN_STEMS,
    RAW_HISTORY_NAME,
    REQUIREMENTS_DIR,
    RR_DIR,
    RRR_STATUS_NAME,
    SESSION_STATE_NAME,
    SLICE_NAME,
    SLICES_DIR,
    SOLUTION_DIR,
    STATE_DIR,
    STATUS_NAME,
    TRACK_DIR_RE,
    canonicalize_doc_stem,
    is_safe_slice_id,
)
from .rewrite import rewrite_planning_dir
from .workspace import (
    load_status,
    resolve_within_root,
    rr_root,
    rrr_status_path,
    slices_dir,
    state_path,
)

_MSG_ALREADY_MIGRATED = "already migrated"
_MSG_NOTHING = "nothing to migrate"
_DEFAULT_TRACK = "0.1"
_FLAT_DIRS = (LEGACY_PLANS_DIR, LEGACY_PLANNING_DIR)
_PHASE_DIRS = (DISCOVERY_DIR, PLAN_DIR)
_STATE_FILES = frozenset({STATUS_NAME, SESSION_STATE_NAME, ITEMS_NAME, LEDGER_NAME})
_SOLUTION_DOCS = frozenset({"constitution.md", "architecture.md"})
_SOLUTION_SUBDIRS = frozenset({"deltas", "constitution", "adrs"})
_SOLUTION_STEMS = frozenset({"constitution", "architecture"})
_RESEARCH_REPORT = "research-report.md"
_BUSINESS_STEMS = frozenset({*DISCOVERY_STEMS, *LEGACY_DOC_STEMS})
_CASCADE_STEMS = frozenset({*DOC_STEMS, *LEGACY_DOC_STEMS})
_DOC_SUFFIXES = frozenset({".md", ".yaml"})
# Flat dirs are shared with other tools: only names rrraw wrote there may move.
_FLAT_NAMES = frozenset(
    {
        BUSINESS_CASE_NAME,
        EXECUTE_SLICE_NAME,
        _RESEARCH_REPORT,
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
_JUNK_NAMES = frozenset({".DS_Store", "Thumbs.db", "desktop.ini"})

_WHY_EXISTS = "destination exists"
_WHY_SHARED_DEST = "more than one source maps to this destination"
_WHY_TWIN = "the same doc exists here under another name or format: keep one"
_WHY_SYMLINK = "source is a symlink (not followed)"
_WHY_SPECIAL = "source is not a regular file"
_WHY_TRACK = f"track is unclear: set `track` in docs/rr/{STATUS_NAME} and re-run"
_WHY_OWNER = "cannot tell which area owns this file: move it by hand"

# Move order. Files whose presence decides where others go leave last, so a run
# that stops part-way still resolves the same destinations next time. Everything
# in a ``plan/{track}/`` subdir goes after that: such a subdir proves its track is
# a later one, not the track of the files next to it.
_RANK_DEFAULT, _RANK_SESSION, _RANK_STATUS, _RANK_DOC = range(4)
_RANK_NESTED = 10

type Parts = tuple[str, ...]


@dataclass(frozen=True)
class Move:
    src: Path
    dest: Path

    def describe(self) -> str:
        return f"{self.src} → {self.dest}"


@dataclass(frozen=True)
class Conflict:
    src: Path
    dest: Path
    reason: str

    def describe(self) -> str:
        return f"{self.src} → {self.dest}: {self.reason}"


@dataclass(frozen=True)
class LayoutPlan:
    """What a migration would do. Building it never writes."""

    track: str | None
    moves: tuple[Move, ...] = ()
    conflicts: tuple[Conflict, ...] = ()
    source_dirs: tuple[Path, ...] = ()  # deepest first
    empty_roots: tuple[Path, ...] = ()
    has_new_layout: bool = False
    foreign: tuple[Path, ...] = ()  # files in a flat dir that rrraw did not write


@dataclass(frozen=True)
class MigrationResult:
    status: str
    message: str
    track: str | None = None
    moves: tuple[Move, ...] = ()
    conflicts: tuple[Conflict, ...] = ()
    interrupted: bool = False

    def blocks(self, path: Path) -> bool:
        """True when a conflict still waits for ``path`` (do not mint there)."""
        return any(c.dest == path or c.dest in path.parents for c in self.conflicts)


@dataclass(frozen=True)
class _Source:
    """One legacy root directory. ``area`` is None for the flat layouts."""

    root: Path
    track: str | None
    area: str | None


@dataclass
class _Candidate:
    src: Path
    dest: Path
    reason: str | None = None
    rank: int = _RANK_DEFAULT
    # Destinations a file with an unclear track or owner might still need. Nobody
    # else may take them, or a later run would decide differently.
    claims: tuple[Path, ...] = ()


# --- track --------------------------------------------------------------------


def _track_from_status_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    data, _ = load_status(path)
    track = str((data or {}).get("track") or "").strip()
    return track if TRACK_DIR_RE.fullmatch(track) else None


def _track_dirs(docs: Path) -> list[Path]:
    rr = rr_root(docs)
    if not rr.is_dir():
        return []
    return sorted(
        child
        for child in rr.iterdir()
        if TRACK_DIR_RE.fullmatch(child.name) and child.is_dir()
    )


def resolve_migrate_track(docs: Path) -> str | None:
    """Track for legacy files that carry none in their path.

    Summary status, then the legacy detail statuses, then the only track dir, then
    ``0.1`` for a project without tracks. A track that also sits in a
    ``plan/{track}/`` fork is a later one, so only the summary can make it current.
    None when the evidence is missing or contradicts itself: guessing could mix
    two tracks.
    """
    rr = rr_root(docs)
    summaries = [rrr_status_path(docs), rr / RRR_STATUS_NAME, docs / RRR_STATUS_NAME]
    summaries += [docs / name / RRR_STATUS_NAME for name in _FLAT_DIRS]
    for path in summaries:
        track = _track_from_status_file(path)
        if track is not None:
            return track
    nested = _nested_tracks(docs)
    details = {
        track
        for name in (*_PHASE_DIRS, *_FLAT_DIRS)
        if (track := _track_from_status_file(state_path(docs / name, STATUS_NAME)))
    }
    if details:
        return details.pop() if len(details) == 1 and not details & nested else None
    tracks = {path.name for path in _track_dirs(docs)}
    if not tracks and not nested:
        return _DEFAULT_TRACK
    current = tracks - nested
    return current.pop() if len(current) == 1 else None


def _nested_tracks(docs: Path) -> set[str]:
    """Tracks that still sit in ``docs/{plan,discovery,plans,planning}/{track}/``."""
    roots = [docs / name for name in (*_PHASE_DIRS, *_FLAT_DIRS)]
    return {
        child.name
        for root in roots
        if root.is_dir() and not root.is_symlink()
        for child in root.iterdir()
        if _is_track_subdir(child)
    }


def _is_nested(src: Path, docs: Path) -> bool:
    parts = src.relative_to(docs).parts
    return parts[0] != RR_DIR and _is_track_subdir(docs.joinpath(*parts[:2]))


# --- routing: legacy relative path -> path under docs/rr ----------------------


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


def _split_state(parts: Parts) -> tuple[bool, Parts]:
    if len(parts) > 1 and parts[0] == STATE_DIR:
        return True, parts[1:]
    return False, parts


def _route_area(parts: Parts, area: str) -> Parts:
    """``{discovery|plan}/<parts>`` -> ``{area}/...`` inside the track."""
    in_state, parts = _split_state(parts)
    sidecar = _sidecar_stem(parts)
    if sidecar in _SOLUTION_STEMS:
        return (SOLUTION_DIR, STATE_DIR, *parts)
    if in_state or sidecar is not None or _is_shared_state(parts):
        return (area, STATE_DIR, *parts)
    if area == REQUIREMENTS_DIR and _is_solution_doc(parts):
        return (SOLUTION_DIR, *parts)
    return (area, *parts)


def _route_flat(parts: Parts) -> Parts | None:
    """``plans/<parts>`` -> path inside the track; None when the owner is shared."""
    in_state, parts = _split_state(parts)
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


def _is_flat_file(parts: Parts) -> bool:
    """True when rrraw wrote this file in ``docs/plans/`` or ``docs/planning/``."""
    in_state, parts = _split_state(parts)
    if in_state or _sidecar_stem(parts) is not None or _is_shared_state(parts):
        return True
    if _is_solution_doc(parts):
        return True
    if len(parts) != 1:
        return False
    path = Path(parts[0])
    return (
        path.name in _FLAT_NAMES
        or _route_parking(path.name) is not None
        or (path.stem in _CASCADE_STEMS and path.suffix in _DOC_SUFFIXES)
    )


def _route_parking(name: str, *, nested: bool = False) -> Parts | None:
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


def _rank(rel: Parts) -> int:
    """Move order for a destination relative to ``docs/rr/{track}``."""
    if rel[-1] == SESSION_STATE_NAME and STATE_DIR in rel:
        return _RANK_SESSION
    if rel[-1] == STATUS_NAME and STATE_DIR in rel:
        return _RANK_STATUS
    if _owner_evidence(rel) is not None:
        return _RANK_DOC
    return _RANK_DEFAULT


def _owner_evidence(rel: Parts) -> str | None:
    """Area whose docs this destination proves are present, if any."""
    if len(rel) < 2 or STATE_DIR in rel:
        return None
    area, name = rel[0], rel[1]
    if area == SOLUTION_DIR:
        return REQUIREMENTS_DIR
    path = Path(name)
    if len(rel) == 2 and path.suffix in _DOC_SUFFIXES:
        if area == BUSINESS_DIR and path.stem in _BUSINESS_STEMS:
            return BUSINESS_DIR
        if area == REQUIREMENTS_DIR and (
            path.stem in PLAN_STEMS or name == _RESEARCH_REPORT
        ):
            return REQUIREMENTS_DIR
    return None


# --- enumeration --------------------------------------------------------------


def _legacy_sources(docs: Path, track: str | None) -> Iterator[_Source]:
    """Every legacy root that exists, one entry per track it holds."""
    roots: list[tuple[Path, str | None]] = [
        *((docs / name, LEGACY_AREA_ALIASES[name]) for name in _PHASE_DIRS),
        *((docs / name, None) for name in _FLAT_DIRS),
    ]
    for root, area in roots:
        if root.is_symlink() or not root.is_dir():
            continue
        yield _Source(root, track, area)
        for child in sorted(root.iterdir()):
            if _is_track_subdir(child):
                yield _Source(child, child.name, area)
    if rr_root(docs).is_symlink():
        return
    for track_dir in _track_dirs(docs):
        if track_dir.is_symlink():
            continue
        for name in _PHASE_DIRS:
            root = track_dir / name
            if root.is_dir() and not root.is_symlink():
                yield _Source(root, track_dir.name, LEGACY_AREA_ALIASES[name])


def _is_track_subdir(path: Path) -> bool:
    return (
        TRACK_DIR_RE.fullmatch(path.name) is not None
        and path.is_dir()
        and not path.is_symlink()
    )


def _symlinked_roots(docs: Path, track: str | None) -> Iterator[_Candidate]:
    """Legacy content reachable only through a symlink: report, never follow."""
    rr = rr_root(docs)
    for name in (*_PHASE_DIRS, *_FLAT_DIRS):
        if (docs / name).is_symlink():
            area = LEGACY_AREA_ALIASES.get(name)
            dest = rr.joinpath(*(part for part in (track, area) if part))
            yield _Candidate(docs / name, dest if track else rr, _WHY_SYMLINK)
    legacy_phases = [
        track_dir / name
        for track_dir in _track_dirs(docs)
        for name in _PHASE_DIRS
        if (track_dir / name).is_dir()
    ]
    if rr.is_symlink():
        if legacy_phases or (rr / RRR_STATUS_NAME).is_file():
            yield _Candidate(rr, rr, _WHY_SYMLINK)
        return
    for phase in legacy_phases:
        area_dir = phase.parent / LEGACY_AREA_ALIASES[phase.name]
        if phase.parent.is_symlink():
            yield _Candidate(phase.parent, area_dir, _WHY_SYMLINK)
        elif phase.is_symlink():
            yield _Candidate(phase, area_dir, _WHY_SYMLINK)


def _walk(root: Path, *, skip_tracks: bool) -> Iterator[tuple[Path, str | None]]:
    """Yield (leaf, problem) under root; symlinks are leaves, dirs are not."""
    for child in sorted(root.iterdir()):
        if skip_tracks and _is_track_subdir(child):
            continue
        if child.is_symlink():
            yield child, _WHY_SYMLINK
        elif child.is_dir():
            yield from _walk(child, skip_tracks=False)
        else:
            yield child, None if child.is_file() else _WHY_SPECIAL


def _source_dirs(root: Path) -> list[Path]:
    """root and every directory below it, deepest first (symlinks excluded)."""
    found = [root]
    for child in root.iterdir():
        if child.is_dir() and not child.is_symlink():
            found.extend(_source_dirs(child))
    return sorted(found, key=lambda p: (-len(p.parts), str(p)))


# --- planning -----------------------------------------------------------------


def _unrouted(source: _Source, src: Path, docs: Path, tracks: set[str]) -> _Candidate:
    """A file whose track is unclear, with every destination it might need."""
    rr = rr_root(docs)
    parts = src.relative_to(source.root).parts
    if parts == (EXECUTE_SLICE_NAME,) and source.area != BUSINESS_DIR:
        options = [_slice_candidate(src, docs, track) for track in sorted(tracks)]
        claims = [option.dest for option in options if option.reason is None]
    else:
        claims = [
            (rr / track).joinpath(*rel)
            for track in sorted(tracks)
            for rel in _possible_routes(parts, source.area)
        ]
    return _Candidate(src, rr, _WHY_TRACK, claims=tuple(claims))


def _possible_routes(parts: Parts, area: str | None) -> list[Parts]:
    rel = _route_flat(parts) if area is None else _route_area(parts, area)
    if rel is not None:
        return [rel]
    _, state_parts = _split_state(parts)
    return [(a, STATE_DIR, *state_parts) for a in (BUSINESS_DIR, REQUIREMENTS_DIR)]


def _slice_candidate(src: Path, docs: Path, track: str) -> _Candidate:
    """``execute-slice.yaml`` -> ``docs/rr/slices/{slice_id}/slice.yaml``."""
    slices = slices_dir(docs)

    def refuse(reason: str) -> _Candidate:
        return _Candidate(src, slices, reason, _RANK_DOC)

    try:
        payload = yaml.safe_load(src.read_text(encoding="utf-8"))
    except yaml.YAMLError, ValueError:  # ValueError: bad UTF-8 or bad date
        return refuse("not valid YAML, so slice_id is unknown")
    if not isinstance(payload, dict):
        return refuse("not a YAML mapping, so slice_id is unknown")
    slice_id = payload.get("slice_id")
    if not is_safe_slice_id(slice_id):
        return refuse(f"slice_id {slice_id!r} is missing or not a safe directory name")
    if str(payload.get("track")) != track:
        return refuse(
            f"track field {payload.get('track')!r} does not match its directory "
            f"({track}); slices are global, so the field must be right"
        )
    return _Candidate(src, slices / slice_id / SLICE_NAME, None, _RANK_DOC)


def _file_candidate(
    source: _Source, src: Path, problem: str | None, docs: Path, tracks: set[str]
) -> _Candidate | None:
    """Where one legacy file goes; None when its owning area is not decided yet."""
    rr = rr_root(docs)
    parts = src.relative_to(source.root).parts
    if source.area is None and len(parts) == 1:
        parking = _route_parking(parts[0], nested=source.root.parent != docs)
        if parking is not None:
            return _Candidate(src, rr.joinpath(*parking), problem)
    if source.track is None:
        if problem is not None:
            return _Candidate(src, rr, problem)
        return _unrouted(source, src, docs, tracks)
    if parts == (EXECUTE_SLICE_NAME,) and source.area != BUSINESS_DIR:
        if problem is not None:
            return _Candidate(src, slices_dir(docs), problem)
        return _slice_candidate(src, docs, source.track)
    track_dir = rr / source.track
    rel = _route_flat(parts) if source.area is None else _route_area(parts, source.area)
    if rel is not None:
        return _Candidate(src, track_dir.joinpath(*rel), problem, _rank(rel))
    return None if problem is None else _Candidate(src, track_dir, problem)


def _legacy_files(source: _Source, docs: Path) -> Iterator[tuple[Path, str | None]]:
    """(leaf, problem) of every file the migration owns under one source."""
    for src, problem in _walk(source.root, skip_tracks=source.root.parent == docs):
        if source.area or _is_flat_file(src.relative_to(source.root).parts):
            yield src, problem


def _foreign_files(source: _Source, docs: Path) -> list[Path]:
    """Files in a flat dir that belong to someone else. They never move."""
    owned = {src for src, _ in _legacy_files(source, docs)}
    leaves = _walk(source.root, skip_tracks=source.root.parent == docs)
    return [
        src for src, _ in leaves if src not in owned and src.name not in _JUNK_NAMES
    ]


def _plan_source(
    source: _Source, docs: Path, tracks: set[str]
) -> tuple[list[_Candidate], list[Path]]:
    """(candidates, shared state files whose owner still has to be decided)."""
    candidates: list[_Candidate] = []
    shared: list[Path] = []
    for src, problem in _legacy_files(source, docs):
        candidate = _file_candidate(source, src, problem, docs, tracks)
        if candidate is None:
            shared.append(src)
        else:
            candidates.append(candidate)
    return candidates, shared


def _evidence(
    candidates: list[_Candidate], source: _Source, track_dir: Path
) -> set[str]:
    """Areas of ``track_dir`` that one source's destinations prove to have docs."""
    slices = track_dir.parent / SLICES_DIR
    found: set[str] = set()
    for dest in (dest for item in candidates for dest in (item.dest, *item.claims)):
        if dest.is_relative_to(track_dir):
            owner = _owner_evidence(dest.relative_to(track_dir).parts)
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
            owner = _owner_evidence((area, child.name))
            if owner is not None and child.name not in _JUNK_NAMES:
                found.add(owner)
    if REQUIREMENTS_DIR not in found and _has_slice(track_dir):
        found.add(REQUIREMENTS_DIR)
    return found


def _has_slice(track_dir: Path) -> bool:
    """True when a global slice belongs to this track."""
    slices = track_dir.parent / SLICES_DIR
    return any(
        _track_from_status_file(path) == track_dir.name
        for path in slices.glob(f"*/{SLICE_NAME}")
    )


def _state_areas(candidates: list[_Candidate], track_dir: Path) -> set[str]:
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


def _shared_candidates(
    sources: list[_Source],
    planned: list[tuple[list[_Candidate], list[Path]]],
    docs: Path,
) -> list[_Candidate]:
    """Place the state files of flat dirs in the area that owns their docs."""
    routed = [item for own, _ in planned for item in own]
    found: list[_Candidate] = []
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
    src: Path, source: _Source, track_dir: Path, owner: str | None
) -> _Candidate:
    parts = src.relative_to(source.root).parts
    if owner is None:
        claims = [track_dir.joinpath(*rel) for rel in _possible_routes(parts, None)]
        return _Candidate(src, track_dir, _WHY_OWNER, claims=tuple(claims))
    rel = (owner, STATE_DIR, *_split_state(parts)[1])
    return _Candidate(src, track_dir.joinpath(*rel), None, _rank(rel))


def _parking_candidates(docs: Path) -> Iterator[_Candidate]:
    """Loose summary/tripwire/inbox files in ``docs/`` and ``docs/rr/``."""
    rr = rr_root(docs)
    parents = [docs] if rr.is_symlink() else [rr, docs]
    for parent in parents:
        for name in (RRR_STATUS_NAME, AGENT_PLAN_NAME, *INBOX_NAMES):
            src = parent / name
            rel = _route_parking(name)
            if rel is None or src == rr.joinpath(*rel):
                continue
            if src.is_symlink():
                yield _Candidate(src, rr.joinpath(*rel), _WHY_SYMLINK)
            elif src.is_file():
                yield _Candidate(src, rr.joinpath(*rel))


def _dest_problem(dest: Path, docs: Path) -> str | None:
    """Why ``dest`` cannot be created, or None. A dangling symlink occupies it."""
    parent = docs
    for part in dest.relative_to(docs).parts[:-1]:
        parent = parent / part
        if parent.is_symlink():
            return f"{parent} is a symlink (not followed)"
        if not os.path.lexists(parent):
            return None
        if not parent.is_dir():
            return f"{parent} is not a directory"
    return _WHY_EXISTS if os.path.lexists(dest) else None


def _twin_names(dest: Path) -> tuple[str, ...]:
    """Every name one cascade doc may have in its area, preferred first.

    The canonical rewrite folds these names into ``{stem}.md``, so two of them in
    one directory would cost the user a file.
    """
    if dest.parent.name not in (BUSINESS_DIR, REQUIREMENTS_DIR):
        return ()
    stem = canonicalize_doc_stem(dest.stem)
    if stem not in DOC_STEMS or dest.suffix not in _DOC_SUFFIXES:
        return ()
    stems = [stem, *(old for old, new in LEGACY_DOC_STEMS.items() if new == stem)]
    return tuple(f"{name}{suffix}" for suffix in (".md", ".yaml") for name in stems)


def _has_better_twin(dest: Path, planned: set[Path]) -> bool:
    names = _twin_names(dest)
    if not names:
        return False
    preferred = names[: names.index(dest.name)]
    return any(dest.with_name(name) in planned for name in preferred) or any(
        os.path.lexists(dest.with_name(name)) for name in names if name != dest.name
    )


def _mark_dest_problems(candidates: list[_Candidate], docs: Path) -> None:
    counts = Counter(item.dest for item in candidates if item.reason is None)
    counts.update(claim for item in candidates for claim in item.claims)
    nested = {parent for dest in counts for parent in dest.parents if parent in counts}
    planned = set(counts)
    for item in candidates:
        if item.reason is not None:
            continue
        if counts[item.dest] > 1:
            item.reason = _WHY_SHARED_DEST
        elif item.dest in nested or not nested.isdisjoint(item.dest.parents):
            item.reason = "one source needs a file where another needs a directory"
        else:
            item.reason = _dest_problem(item.dest, docs)
        if item.reason is None and _has_better_twin(item.dest, planned):
            item.reason = _WHY_TWIN


def _hold_nested(candidates: list[_Candidate], docs: Path) -> None:
    """Keep ``plan/{track}/`` in place while files next to it have no clear track.

    Moving it would remove the proof that its track is not the current one. OS
    litter needs no right track: on its own it goes with the first one.
    """
    unclear = [item for item in candidates if item.reason == _WHY_TRACK]
    if all(item.src.name in _JUNK_NAMES for item in unclear):
        for item in unclear:
            if item.claims:
                item.dest, item.reason, item.claims = item.claims[0], None, ()
        return
    for item in candidates:
        if item.reason is None and _is_nested(item.src, docs):
            item.reason, item.claims = _WHY_TRACK, (item.dest,)


def _has_new_layout(docs: Path) -> bool:
    rr = rr_root(docs)
    if rrr_status_path(docs).is_file():
        return True
    if any((rr / name).is_dir() for name in (SLICES_DIR, INBOX_DIR)):
        return True
    return any(
        (track_dir / area).is_dir()
        for track_dir in _track_dirs(docs)
        for area in (BUSINESS_DIR, REQUIREMENTS_DIR, SOLUTION_DIR)
    )


def plan_migration(docs: Path) -> LayoutPlan:
    """Map every legacy file to its final path. Reads only; raises OSError."""
    if not docs.is_dir():
        return LayoutPlan(track=_DEFAULT_TRACK)
    track = resolve_migrate_track(docs)
    sources = list(_legacy_sources(docs, track))
    tracks = {path.name for path in _track_dirs(docs)} | _nested_tracks(docs)
    planned = [_plan_source(source, docs, tracks) for source in sources]
    loose = [*_parking_candidates(docs), *_symlinked_roots(docs, track)]

    routed = [item for own, _ in planned for item in own]
    shared = _shared_candidates(sources, planned, docs)
    candidates = [*loose, *routed, *shared]
    _hold_nested(candidates, docs)
    _mark_dest_problems(candidates, docs)
    for item in candidates:
        if _is_nested(item.src, docs):
            item.rank += _RANK_NESTED
    candidates.sort(key=lambda item: (item.rank, str(item.src)))
    roots = [source.root for source in sources]
    return LayoutPlan(
        track=track,
        moves=tuple(Move(c.src, c.dest) for c in candidates if c.reason is None),
        conflicts=tuple(
            Conflict(c.src, c.dest, c.reason)
            for c in candidates
            if c.reason is not None and c.src.name not in _JUNK_NAMES
        ),
        source_dirs=tuple(dict.fromkeys(d for r in roots for d in _source_dirs(r))),
        empty_roots=tuple(
            root for root in roots if not any(_walk(root, skip_tracks=False))
        ),
        has_new_layout=_has_new_layout(docs),
        foreign=tuple(src for s in sources for src in _foreign_files(s, docs)),
    )


# --- session-state pointers ---------------------------------------------------


def _docs_pointer_re(docs: Path) -> re.Pattern[str]:
    """``[prefix/]docs/<rest>`` where the prefix may be another checkout."""
    return re.compile(rf"^(?P<prefix>(?:.*/)?{re.escape(docs.name)}/)(?P<rest>.+)$")


def _split_legacy(rest: Parts) -> tuple[str, str | None, Parts] | None:
    """(legacy dir name, track, remaining parts) of a path under ``docs/``."""
    if not rest or ".." in rest:
        return None
    if rest[0] == RR_DIR:
        if len(rest) < 3 or not TRACK_DIR_RE.fullmatch(rest[1]):
            return None
        return (rest[2], rest[1], rest[3:]) if rest[2] in _PHASE_DIRS else None
    if rest[0] not in (*_PHASE_DIRS, *_FLAT_DIRS):
        return None
    if len(rest) > 1 and TRACK_DIR_RE.fullmatch(rest[1]):
        return rest[0], rest[1], rest[2:]
    return rest[0], None, rest[1:]


def _new_rel(rest: Parts, own_dest: Parts) -> Parts | None:
    """New path under ``docs/`` for a legacy one; ``own_dest`` is (track, area)."""
    legacy = _split_legacy(rest)
    if legacy is None:
        return None
    name, track, parts = legacy
    base = (RR_DIR, track or own_dest[0])
    area = LEGACY_AREA_ALIASES.get(name)
    if not parts:
        return (*base, area or own_dest[1])
    routed = _route_flat(parts) if area is None else _route_area(parts, area)
    return None if routed is None else (*base, *routed)


def _new_output_dir(raw: str, docs: Path, own_dest: Parts) -> str:
    match = _docs_pointer_re(docs).match(raw)
    if match is None:
        return raw
    new = _new_rel(Path(match["rest"]).parts, own_dest)
    if new is None:
        return raw
    return f"{match['prefix']}{'/'.join(new)}{'/' if raw.endswith('/') else ''}"


def _new_sidecar(raw: str, move: Move, docs: Path, own_dest: Parts) -> str:
    """Repoint one notes sidecar; it follows the file, moved or left behind."""
    match = _docs_pointer_re(docs).match(raw)
    if match is not None:
        rest = Path(match["rest"]).parts
    else:
        old = Path(os.path.normpath(move.src.parent / raw))
        if not old.is_relative_to(docs) or old == docs:
            return raw
        rest = old.relative_to(docs).parts
    new = _new_rel(rest, own_dest)
    if new is None:
        return raw
    old, target = docs.joinpath(*rest), docs.joinpath(*new)
    if old.is_file() and not target.is_file():
        target = old
    if match is not None:
        return match["prefix"] + target.relative_to(docs).as_posix()
    return Path(os.path.relpath(target, move.dest.parent)).as_posix()


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate JSON key")
    return data


def _repointed_session(move: Move, docs: Path) -> bytes | None:
    """New bytes for a session-state.json, or None to move it unchanged.

    Only ``metadata.output_dir`` and ``note_sessions[*][].sidecar`` may change.
    ``raw_history_path`` is relative to the file itself, so it stays valid.
    """
    try:
        data = json.loads(
            move.src.read_text(encoding="utf-8"), object_pairs_hook=_unique_object
        )
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    own_dest = move.dest.relative_to(rr_root(docs)).parts[:2]
    changed = False

    def repoint(row: Any, key: str, new: str) -> None:
        nonlocal changed
        if row[key] != new:
            row[key] = new
            changed = True

    metadata = data.get("metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("output_dir"), str):
        raw = metadata["output_dir"]
        repoint(metadata, "output_dir", _new_output_dir(raw, docs, own_dest))
    sessions = data.get("note_sessions")
    for rows in sessions.values() if isinstance(sessions, dict) else ():
        for row in rows if isinstance(rows, list) else ():
            if isinstance(row, dict) and isinstance(row.get("sidecar"), str):
                new = _new_sidecar(row["sidecar"], move, docs, own_dest)
                repoint(row, "sidecar", new)
    if not changed:
        return None
    try:
        return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()
    except UnicodeEncodeError:
        return None


# --- execution ----------------------------------------------------------------


def _move_session(move: Move, docs: Path) -> None:
    """Move and repoint as one step: the destination never holds a partial file."""
    content = _repointed_session(move, docs)
    if content is None:
        os.rename(move.src, move.dest)
        return
    fd, tmp = tempfile.mkstemp(prefix=".session-state.", dir=move.dest.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.chmod(tmp, move.src.stat().st_mode & 0o777)
        os.rename(move.src, move.dest)
        try:
            os.replace(tmp, move.dest)
        except OSError:
            os.rename(move.dest, move.src)
            raise
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def _execute_move(move: Move, docs: Path) -> Conflict | None:
    """Move one file. Re-checks the destination; raises OSError on I/O failure."""
    problem = _dest_problem(move.dest, docs)
    if problem is None and (move.src.is_symlink() or not move.src.is_file()):
        problem = "source changed while migrating"
    if problem is not None:
        return Conflict(move.src, move.dest, problem)
    try:
        parent = resolve_within_root(move.dest.parent, docs)
    except ValueError as exc:
        return Conflict(move.src, move.dest, str(exc))
    parent.mkdir(parents=True, exist_ok=True)
    if move.dest.name == SESSION_STATE_NAME and parent.name == STATE_DIR:
        _move_session(move, docs)
    else:
        os.rename(move.src, move.dest)
    return None


def rewrite_dirs(moves: tuple[Move, ...]) -> tuple[Path, ...]:
    """Area dirs that received cascade docs, in move order."""
    return tuple(
        dict.fromkeys(
            move.dest.parent
            for move in moves
            if move.dest.parent.name in (BUSINESS_DIR, REQUIREMENTS_DIR)
            and move.dest.stem in _CASCADE_STEMS
            and move.dest.suffix in _DOC_SUFFIXES
        )
    )


def _rewrite_moved_docs(moves: tuple[Move, ...]) -> list[str]:
    problems: list[str] = []
    for area_dir in rewrite_dirs(moves):
        try:
            rewrite_planning_dir(area_dir, empty_ok=True)
        except (OSError, ValueError, yaml.YAMLError) as exc:
            problems.append(f"moved, but canonical rewrite of {area_dir} failed: {exc}")
    return problems


def _summarize(plan: LayoutPlan) -> tuple[str, str]:
    """Status and message when nothing had to move and nothing is in the way."""
    if plan.empty_roots:
        names = "; ".join(f"removed empty {root}" for root in plan.empty_roots)
        return "fixed", names
    return "ok", _MSG_ALREADY_MIGRATED if plan.has_new_layout else _MSG_NOTHING


def migrate_layout(docs: Path) -> MigrationResult:
    """Plan and execute. Safe to re-run: finished work is never repeated."""
    try:
        plan = plan_migration(docs)
    except OSError as exc:
        return MigrationResult(
            "failed",
            f"cannot read the docs tree, nothing moved: {exc}",
            interrupted=True,
        )
    done: list[Move] = []
    conflicts = list(plan.conflicts)
    stopped: str | None = None
    for move in plan.moves:
        try:
            conflict = _execute_move(move, docs)
        except OSError as exc:
            stopped = f"stopped at {move.src}: {exc}; fix the cause and re-run"
            break
        if conflict is None:
            done.append(move)
        elif move.src.name not in _JUNK_NAMES:
            conflicts.append(conflict)
    moves = tuple(done)
    problems = [stopped] if stopped else _rewrite_moved_docs(moves)
    if stopped is None:
        for source_dir in plan.source_dirs:
            with contextlib.suppress(OSError):
                source_dir.rmdir()
    problems += [f"conflict {conflict.describe()}" for conflict in conflicts]
    lines = [*problems, *(f"moved {move.describe()}" for move in moves)]
    if problems:
        status, message = "failed", "; ".join(lines)
    elif moves:
        status, message = "fixed", "; ".join(lines)
    else:
        status, message = _summarize(plan)
    return MigrationResult(
        status=status,
        message=message,
        track=plan.track,
        moves=moves,
        conflicts=tuple(conflicts),
        interrupted=stopped is not None,
    )
