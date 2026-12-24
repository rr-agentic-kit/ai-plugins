"""Find legacy files on disk and the track they belong to. Reads only."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from .constants import (
    DEFAULT_TRACK as DEFAULT_TRACK,
)
from .constants import (
    LEGACY_AREA_ALIASES,
    RR_DIR,
    RRR_STATUS_NAME,
    STATUS_NAME,
    TRACK_DIR_RE,
)
from .layout_model import WHY_SPECIAL, WHY_SYMLINK, Candidate, Source
from .layout_routes import (
    FLAT_DIRS,
    JUNK_NAMES,
    PHASE_DIRS,
    is_flat_file,
    is_flat_marker,
)
from .workspace import (
    load_status,
    rr_root,
    rrr_status_path,
    scalar_text,
    state_path,
)


def track_from_status_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    data, _ = load_status(path)
    track = scalar_text((data or {}).get("track"))
    return track if track and TRACK_DIR_RE.fullmatch(track) else None


def track_dirs(docs: Path) -> list[Path]:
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
    summaries += [docs / name / RRR_STATUS_NAME for name in FLAT_DIRS]
    for path in summaries:
        track = track_from_status_file(path)
        if track is not None:
            return track
    nested = nested_tracks(docs)
    details = {
        track
        for name in (*PHASE_DIRS, *FLAT_DIRS)
        if (track := track_from_status_file(state_path(docs / name, STATUS_NAME)))
    }
    if details:
        return details.pop() if len(details) == 1 and not details & nested else None
    tracks = {path.name for path in track_dirs(docs)}
    if not tracks and not nested:
        return DEFAULT_TRACK
    current = tracks - nested
    return current.pop() if len(current) == 1 else None


def nested_tracks(docs: Path) -> set[str]:
    """Tracks that still sit in ``docs/{plan,discovery,plans,planning}/{track}/``.

    In a flat dir ``1.0/`` may be another tool's: it is no track when it holds only
    foreign files. An empty one still counts, a stopped run leaves it like that.
    """
    roots = [docs / name for name in (*PHASE_DIRS, *FLAT_DIRS)]
    return {
        child.name
        for root in roots
        if root.is_dir() and not root.is_symlink()
        for child in root.iterdir()
        if _is_track_subdir(child)
        and (root.name in PHASE_DIRS or not _is_foreign_dir(child, root))
    }


def _is_foreign_dir(track_dir: Path, flat_root: Path) -> bool:
    leaves = [src for src, _ in walk(track_dir, skip_tracks=False)]
    if not leaves:
        return False
    if not is_marked(flat_root):
        return True
    files = [src for src in leaves if src.name not in JUNK_NAMES]
    return bool(files) and not any(
        is_flat_file(src.relative_to(track_dir).parts) for src in files
    )


def is_marked(flat_root: Path) -> bool:
    """True when a flat dir, or a track dir in it, holds a file only rrraw writes."""
    return any(
        is_flat_marker(src.relative_to(root).parts)
        for root in (flat_root, *filter(_is_track_subdir, flat_root.iterdir()))
        for src, _ in walk(root, skip_tracks=root == flat_root)
    )


def legacy_files(source: Source, docs: Path) -> Iterator[tuple[Path, str | None]]:
    """(leaf, problem) of every file the migration owns under one source."""
    at_top = source.root.parent == docs
    leaves = walk(source.root, skip_tracks=at_top)
    if source.area is not None:
        yield from leaves
    elif is_marked(source.root if at_top else source.root.parent):
        for src, problem in leaves:
            if is_flat_file(src.relative_to(source.root).parts):
                yield src, problem


def is_nested(src: Path, docs: Path) -> bool:
    parts = src.relative_to(docs).parts
    return parts[0] != RR_DIR and _is_track_subdir(docs.joinpath(*parts[:2]))


def legacy_sources(docs: Path, track: str | None) -> Iterator[Source]:
    """Every legacy root that exists, one entry per track it holds."""
    roots: list[tuple[Path, str | None]] = [
        *((docs / name, LEGACY_AREA_ALIASES[name]) for name in PHASE_DIRS),
        *((docs / name, None) for name in FLAT_DIRS),
    ]
    for root, area in roots:
        if root.is_symlink() or not root.is_dir():
            continue
        yield Source(root, track, area)
        for child in sorted(root.iterdir()):
            if _is_track_subdir(child):
                yield Source(child, child.name, area)
    yield from _phase_sources(docs)


def _phase_sources(docs: Path) -> Iterator[Source]:
    """``docs/rr/{track}/{discovery,plan}/`` roots."""
    if rr_root(docs).is_symlink():
        return
    for track_dir in track_dirs(docs):
        if track_dir.is_symlink():
            continue
        for name in PHASE_DIRS:
            root = track_dir / name
            if root.is_dir() and not root.is_symlink():
                yield Source(root, track_dir.name, LEGACY_AREA_ALIASES[name])


def _is_track_subdir(path: Path) -> bool:
    return (
        TRACK_DIR_RE.fullmatch(path.name) is not None
        and path.is_dir()
        and not path.is_symlink()
    )


def symlinked_roots(docs: Path, track: str | None) -> Iterator[Candidate]:
    """Legacy content reachable only through a symlink: report, never follow."""
    rr = rr_root(docs)
    for name in (*PHASE_DIRS, *FLAT_DIRS):
        if (docs / name).is_symlink():
            area = LEGACY_AREA_ALIASES.get(name)
            dest = rr.joinpath(*(part for part in (track, area) if part))
            yield Candidate(docs / name, dest if track else rr, WHY_SYMLINK)
    legacy_phases = [
        track_dir / name
        for track_dir in track_dirs(docs)
        for name in PHASE_DIRS
        if (track_dir / name).is_dir()
    ]
    if rr.is_symlink():
        if legacy_phases or (rr / RRR_STATUS_NAME).is_file():
            yield Candidate(rr, rr, WHY_SYMLINK)
        return
    for phase in legacy_phases:
        area_dir = phase.parent / LEGACY_AREA_ALIASES[phase.name]
        if phase.parent.is_symlink():
            yield Candidate(phase.parent, area_dir, WHY_SYMLINK)
        elif phase.is_symlink():
            yield Candidate(phase, area_dir, WHY_SYMLINK)


def walk(root: Path, *, skip_tracks: bool) -> Iterator[tuple[Path, str | None]]:
    """Yield (leaf, problem) under root; symlinks are leaves, dirs are not."""
    for child in sorted(root.iterdir()):
        if skip_tracks and _is_track_subdir(child):
            continue
        if child.is_symlink():
            yield child, WHY_SYMLINK
        elif child.is_dir():
            yield from walk(child, skip_tracks=False)
        else:
            yield child, None if child.is_file() else WHY_SPECIAL


def source_dirs(root: Path) -> list[Path]:
    """root and every directory below it, deepest first (symlinks excluded)."""
    found = [root]
    for child in root.iterdir():
        if child.is_dir() and not child.is_symlink():
            found.extend(source_dirs(child))
    return sorted(found, key=lambda p: (-len(p.parts), str(p)))
