"""Value types shared by the layout migration modules."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .constants import STATE_DIR, STATUS_NAME

WHY_EXISTS = "destination exists"
WHY_SHARED_DEST = "more than one source maps to this destination"
WHY_TWIN = "the same doc exists here under another name or format: keep one"
WHY_SYMLINK = "source is a symlink (not followed)"
WHY_SPECIAL = "source is not a regular file"
WHY_TRACK = f"track is unclear: set `track` in docs/rr/{STATUS_NAME} and re-run"
WHY_MARKER = (
    "waits for the other conflicts in its directory: without this file they would "
    "no longer be known as rrraw files"
)
WHY_FOREIGN = "not an rrraw file"
WHY_GENERATED = "generated file, docs/rr/ already has one"
WHY_OWNER = "cannot tell which area owns this file: move it by hand"


# Move order. Files whose presence decides where others go leave last, so a run
# that stops part-way still resolves the same destinations next time. Unmarked
# files of a flat dir leave while a marker is still there; the status of an area
# dir, which names the track of the files next to it, leaves after them. The rest
# of a nested ``{track}/`` dir, the proof that this track is a later one, goes last.
(
    RANK_UNMARKED,
    RANK_DEFAULT,
    RANK_SESSION,
    RANK_STATUS,
    RANK_DOC,
    RANK_AREA_STATUS,
) = range(6)
RANK_NESTED = 10  # added to the rank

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
    left: tuple[tuple[Path, str], ...] = ()  # (file nobody has to act on, why)


@dataclass(frozen=True)
class MigrationResult:
    status: str
    message: str
    track: str | None = None
    moves: tuple[Move, ...] = ()
    conflicts: tuple[Conflict, ...] = ()
    interrupted: bool = False

    def blocks(self, path: Path) -> bool:
        """True when a conflict still waits for ``path`` (do not mint there).

        A held-back state file waits for both areas of its track: a status minted
        in the other one would count as evidence for a different owner.
        """
        return any(
            c.dest == path
            or c.dest in path.parents
            or (
                c.reason == WHY_MARKER
                and STATE_DIR in c.dest.parts
                and path.parent.name == STATE_DIR
                and path.parents[2] in c.dest.parents
            )
            for c in self.conflicts
        )


@dataclass(frozen=True)
class Source:
    """One legacy root directory. ``area`` is None for the flat layouts."""

    root: Path
    track: str | None
    area: str | None


@dataclass
class Candidate:
    src: Path
    dest: Path
    reason: str | None = None
    rank: int = RANK_DEFAULT
    # Destinations a file with an unclear track or owner might still need. Nobody
    # else may take them, or a later run would decide differently.
    claims: tuple[Path, ...] = ()
