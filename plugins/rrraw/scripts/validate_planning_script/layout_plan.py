"""Plan a layout migration: every legacy file -> its final path. Writes nothing."""

from __future__ import annotations

import os
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import yaml

from .constants import (
    AGENT_PLAN_NAME,
    BUSINESS_DIR,
    DOC_STEMS,
    EXECUTE_SLICE_NAME,
    INBOX_DIR,
    INBOX_NAMES,
    LEGACY_DOC_STEMS,
    REQUIREMENTS_DIR,
    RRR_STATUS_NAME,
    SLICE_NAME,
    SLICES_DIR,
    SOLUTION_DIR,
    canonicalize_doc_stem,
    is_safe_slice_id,
)
from .layout_model import (
    RANK_AREA_STATUS,
    RANK_DOC,
    RANK_NESTED,
    RANK_STATUS,
    RANK_UNMARKED,
    WHY_EXISTS,
    WHY_FOREIGN,
    WHY_GENERATED,
    WHY_MARKER,
    WHY_SHARED_DEST,
    WHY_SYMLINK,
    WHY_TRACK,
    WHY_TWIN,
    Candidate,
    Conflict,
    LayoutPlan,
    Move,
    Source,
)
from .layout_ownership import shared_candidates
from .layout_routes import (
    DOC_SUFFIXES,
    FLAT_DIRS,
    JUNK_NAMES,
    is_flat_marker,
    possible_routes,
    rank,
    route_area,
    route_flat,
    route_parking,
)
from .layout_scan import (
    DEFAULT_TRACK,
    is_nested,
    legacy_files,
    legacy_sources,
    nested_tracks,
    resolve_migrate_track,
    source_dirs,
    symlinked_roots,
    track_dirs,
    walk,
)
from .workspace import rr_root, rrr_status_path, scalar_text, slices_dir


def _unrouted(source: Source, src: Path, docs: Path, tracks: set[str]) -> Candidate:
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
            for rel in possible_routes(parts, source.area)
        ]
    return Candidate(src, rr, WHY_TRACK, claims=tuple(claims))


def _slice_candidate(
    src: Path, docs: Path, track: str, problem: str | None = None
) -> Candidate:
    """``execute-slice.yaml`` -> ``docs/rr/slices/{slice_id}/slice.yaml``."""
    slices = slices_dir(docs)

    def refuse(reason: str) -> Candidate:
        return Candidate(src, slices, reason, RANK_DOC)

    if problem is not None:
        return refuse(problem)
    try:
        payload = yaml.safe_load(src.read_text(encoding="utf-8"))
    # ValueError: bad UTF-8 or bad date. RecursionError: absurd nesting.
    except yaml.YAMLError, ValueError, RecursionError:
        return refuse("not valid YAML, so slice_id is unknown")
    if not isinstance(payload, dict):
        return refuse("not a YAML mapping, so slice_id is unknown")
    slice_id = payload.get("slice_id")
    if not is_safe_slice_id(slice_id):
        shown = repr(scalar_text(slice_id))
        return refuse(f"slice_id {shown} is missing or not a safe directory name")
    slice_track = scalar_text(payload.get("track"))
    if slice_track != track:
        return refuse(
            f"track field {slice_track!r} does not match its directory "
            f"({track}); slices are global, so the field must be right"
        )
    return Candidate(src, slices / slice_id / SLICE_NAME, None, RANK_DOC)


def _file_candidate(
    source: Source, src: Path, problem: str | None, docs: Path, tracks: set[str]
) -> Candidate | None:
    """Where one legacy file goes; None when its owning area is not decided yet."""
    rr = rr_root(docs)
    parts = src.relative_to(source.root).parts
    if source.area is None and len(parts) == 1:
        parking = route_parking(parts[0], nested=source.root.parent != docs)
        if parking is not None:
            return Candidate(src, rr.joinpath(*parking), problem)
    if source.track is None:
        if problem is not None:
            return Candidate(src, rr, problem)
        return _unrouted(source, src, docs, tracks)
    if parts == (EXECUTE_SLICE_NAME,) and source.area != BUSINESS_DIR:
        return _slice_candidate(src, docs, source.track, problem)
    track_dir = rr / source.track
    rel = route_flat(parts) if source.area is None else route_area(parts, source.area)
    if rel is not None:
        return Candidate(src, track_dir.joinpath(*rel), problem, rank(rel))
    return None if problem is None else Candidate(src, track_dir, problem)


def _foreign_files(source: Source, docs: Path) -> list[Path]:
    """Files in a flat dir that belong to someone else. They never move."""
    owned = {src for src, _ in legacy_files(source, docs)}
    leaves = walk(source.root, skip_tracks=source.root.parent == docs)
    return [src for src, _ in leaves if src not in owned and src.name not in JUNK_NAMES]


def _plan_source(
    source: Source, docs: Path, tracks: set[str]
) -> tuple[list[Candidate], list[Path]]:
    """(candidates, shared state files whose owner still has to be decided)."""
    candidates: list[Candidate] = []
    shared: list[Path] = []
    for src, problem in legacy_files(source, docs):
        candidate = _file_candidate(source, src, problem, docs, tracks)
        if candidate is None:
            shared.append(src)
            continue
        if source.area is not None and candidate.rank == RANK_STATUS:
            candidate.rank = RANK_AREA_STATUS
        elif source.area is None and not is_flat_marker(
            src.relative_to(source.root).parts
        ):
            candidate.rank = RANK_UNMARKED
        candidates.append(candidate)
    return candidates, shared


def _split_generated(
    candidates: list[Candidate], docs: Path
) -> tuple[list[Candidate], list[Path]]:
    """Set aside old tripwire copies: rrraw writes that file, so nothing is lost."""
    current = rr_root(docs) / AGENT_PLAN_NAME
    if current.is_symlink() or not current.is_file():
        return candidates, []
    old = [c.src for c in candidates if c.dest == current and c.reason is None]
    return [c for c in candidates if c.src not in old], old


def _parking_candidates(docs: Path) -> Iterator[Candidate]:
    """Loose summary/tripwire/inbox files in ``docs/`` and ``docs/rr/``."""
    rr = rr_root(docs)
    parents = [docs] if rr.is_symlink() else [rr, docs]
    for parent in parents:
        for name in (RRR_STATUS_NAME, AGENT_PLAN_NAME, *INBOX_NAMES):
            src = parent / name
            rel = route_parking(name)
            if rel is None or src == rr.joinpath(*rel):
                continue
            if src.is_symlink():
                yield Candidate(src, rr.joinpath(*rel), WHY_SYMLINK)
            elif src.is_file():
                yield Candidate(src, rr.joinpath(*rel))


def dest_problem(dest: Path, docs: Path) -> str | None:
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
    return WHY_EXISTS if os.path.lexists(dest) else None


def _twin_names(dest: Path) -> tuple[str, ...]:
    """Every name one cascade doc may have in its area, preferred first.

    ``--rewrite`` folds these names into ``{stem}.md``, so two of them in
    one directory would cost the user a file.
    """
    if dest.parent.name not in (BUSINESS_DIR, REQUIREMENTS_DIR):
        return ()
    stem = canonicalize_doc_stem(dest.stem)
    if stem not in DOC_STEMS or dest.suffix not in DOC_SUFFIXES:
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


def _mark_dest_problems(candidates: list[Candidate], docs: Path) -> None:
    counts = Counter(item.dest for item in candidates if item.reason is None)
    counts.update(claim for item in candidates for claim in item.claims)
    nested = {parent for dest in counts for parent in dest.parents if parent in counts}
    planned = set(counts)
    for item in candidates:
        if item.reason is not None:
            continue
        if counts[item.dest] > 1:
            item.reason = WHY_SHARED_DEST
        elif item.dest in nested or not nested.isdisjoint(item.dest.parents):
            item.reason = "one source needs a file where another needs a directory"
        else:
            item.reason = dest_problem(item.dest, docs)
        if item.reason is None and _has_better_twin(item.dest, planned):
            item.reason = WHY_TWIN


def _hold_nested(candidates: list[Candidate], docs: Path) -> None:
    """Keep ``plan/{track}/`` in place while files next to it have no clear track.

    Moving it would remove the proof that its track is not the current one. OS
    litter needs no right track: on its own it goes with the first one.
    """
    unclear = [item for item in candidates if item.reason == WHY_TRACK]
    if all(item.src.name in JUNK_NAMES for item in unclear):
        for item in unclear:
            if item.claims:
                item.dest, item.reason, item.claims = item.claims[0], None, ()
        return
    for item in candidates:
        if item.reason is None and is_nested(item.src, docs):
            item.reason, item.claims = WHY_TRACK, (item.dest,)


def _hold_marker(candidates: list[Candidate], docs: Path) -> None:
    """Keep one marker in a flat dir while a file with a common name is stuck there.

    ``candidates`` is in move order. Without a marker the next run would take the
    stuck file for another tool's and stop reporting it.
    """
    for name in FLAT_DIRS:
        inside = [c for c in candidates if c.src.is_relative_to(docs / name)]
        markers = [c for c in inside if c.rank != RANK_UNMARKED]
        stuck = any(
            c.rank == RANK_UNMARKED and c.reason and c.src.name not in JUNK_NAMES
            for c in inside
        )
        if stuck and markers and all(c.reason is None for c in markers):
            markers[-1].reason = WHY_MARKER


def _has_new_layout(docs: Path) -> bool:
    rr = rr_root(docs)
    if rrr_status_path(docs).is_file():
        return True
    if any((rr / name).is_dir() for name in (SLICES_DIR, INBOX_DIR)):
        return True
    return any(
        (track_dir / area).is_dir()
        for track_dir in track_dirs(docs)
        for area in (BUSINESS_DIR, REQUIREMENTS_DIR, SOLUTION_DIR)
    )


def plan_migration(docs: Path) -> LayoutPlan:
    """Map every legacy file to its final path. Reads only; raises OSError."""
    if not docs.is_dir():
        return LayoutPlan(track=DEFAULT_TRACK)
    track = resolve_migrate_track(docs)
    sources = list(legacy_sources(docs, track))
    tracks = {path.name for path in track_dirs(docs)} | nested_tracks(docs)
    planned = [_plan_source(source, docs, tracks) for source in sources]
    loose = [*_parking_candidates(docs), *symlinked_roots(docs, track)]

    routed = [item for own, _ in planned for item in own]
    shared = shared_candidates(sources, planned, docs)
    candidates, generated = _split_generated([*loose, *routed, *shared], docs)
    _hold_nested(candidates, docs)
    _mark_dest_problems(candidates, docs)
    for item in candidates:
        if item.rank != RANK_UNMARKED and is_nested(item.src, docs):
            item.rank += RANK_NESTED
    candidates.sort(key=lambda item: (item.rank, str(item.src)))
    _hold_marker(candidates, docs)
    roots = [source.root for source in sources]
    return LayoutPlan(
        track=track,
        moves=tuple(Move(c.src, c.dest) for c in candidates if c.reason is None),
        conflicts=tuple(
            Conflict(c.src, c.dest, c.reason)
            for c in candidates
            if c.reason is not None and c.src.name not in JUNK_NAMES
        ),
        source_dirs=tuple(dict.fromkeys(d for r in roots for d in source_dirs(r))),
        empty_roots=tuple(
            root for root in roots if not any(walk(root, skip_tracks=False))
        ),
        has_new_layout=_has_new_layout(docs),
        left=(
            *((src, WHY_GENERATED) for src in generated),
            *((src, WHY_FOREIGN) for s in sources for src in _foreign_files(s, docs)),
        ),
    )
