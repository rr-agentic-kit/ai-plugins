"""Move older docs layouts to ``docs/rr/{track}/{business,requirements,solution}/``.

Two steps. :func:`plan_migration` reads the tree and maps every legacy file
straight to its final path; it writes nothing (``layout_plan``, with routing in
``layout_routes`` and discovery in ``layout_scan``). :func:`migrate_layout`
executes that plan one file at a time.

Safety contract: a file moves only when its destination is free. An occupied
destination, two sources for one destination, a symlink, or an unclear owner is a
conflict: the source stays where it is and is reported. Nothing is deleted except
source directories that end up empty. ``docs/rr/tasks/`` is never read or moved.
``docs/plans/`` and ``docs/planning/`` are common names, so only files rrraw is
known to write there move; everything else in them is left alone.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
from pathlib import Path

import yaml

from .constants import BUSINESS_DIR, REQUIREMENTS_DIR, SESSION_STATE_NAME, STATE_DIR
from .layout_model import Conflict, LayoutPlan, MigrationResult, Move
from .layout_plan import dest_problem, plan_migration
from .layout_routes import CASCADE_STEMS, DOC_SUFFIXES, JUNK_NAMES
from .layout_session import repointed_session
from .rewrite import rewrite_planning_dir
from .workspace import resolve_within_root

_MSG_ALREADY_MIGRATED = "already migrated"
_MSG_NOTHING = "nothing to migrate"


def _move_session(move: Move, docs: Path) -> None:
    """Move and repoint as one step: the destination never holds a partial file."""
    content = repointed_session(move, docs)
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
    problem = dest_problem(move.dest, docs)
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
            and move.dest.stem in CASCADE_STEMS
            and move.dest.suffix in DOC_SUFFIXES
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


def _execute(
    plan: LayoutPlan, docs: Path
) -> tuple[tuple[Move, ...], tuple[Conflict, ...], str | None]:
    """Run the plan: (moves done, conflicts, why it stopped early or None)."""
    done: list[Move] = []
    conflicts = list(plan.conflicts)
    for move in plan.moves:
        try:
            conflict = _execute_move(move, docs)
        except OSError as exc:
            stopped = f"stopped at {move.src}: {exc}; fix the cause and re-run"
            return tuple(done), tuple(conflicts), stopped
        if conflict is None:
            done.append(move)
        elif move.src.name not in JUNK_NAMES:
            conflicts.append(conflict)
    for source_dir in plan.source_dirs:
        with contextlib.suppress(OSError):
            source_dir.rmdir()
    return tuple(done), tuple(conflicts), None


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
    moves, conflicts, stopped = _execute(plan, docs)
    problems = [stopped] if stopped else _rewrite_moved_docs(moves)
    problems += [f"conflict {conflict.describe()}" for conflict in conflicts]
    status, message = _summarize(plan)
    if problems or moves:
        status = "failed" if problems else "fixed"
        message = "; ".join(
            [*problems, *(f"moved {move.describe()}" for move in moves)]
        )
    return MigrationResult(
        status=status,
        message=message,
        track=plan.track,
        moves=moves,
        conflicts=conflicts,
        interrupted=stopped is not None,
    )
