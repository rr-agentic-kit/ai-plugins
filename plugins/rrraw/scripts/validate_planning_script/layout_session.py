"""Repoint a moved ``session-state.json`` at the new layout."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .constants import LEGACY_AREA_ALIASES, RR_DIR, TRACK_DIR_RE
from .layout_model import Move, Parts
from .layout_routes import FLAT_DIRS, PHASE_DIRS, route_area, route_flat
from .workspace import rr_root


def _docs_pointer_re(docs: Path) -> re.Pattern[str]:
    """``[prefix/]docs/<rest>`` where the prefix may be another checkout."""
    return re.compile(rf"^(?P<prefix>(?:.*/)?{re.escape(docs.name)}/)(?P<rest>.+)$")


def _split_legacy(rest: Parts) -> tuple[str, str | None, Parts] | None:
    """(legacy dir name, track, remaining parts) of a path under ``docs/``."""
    if not rest or ".." in rest:
        return None
    if rest[0] == RR_DIR:
        match rest[1:]:
            case (
                track,
                phase,
                *parts,
            ) if phase in PHASE_DIRS and TRACK_DIR_RE.fullmatch(track):
                return phase, track, tuple(parts)
        return None
    if rest[0] not in (*PHASE_DIRS, *FLAT_DIRS):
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
    routed = route_flat(parts) if area is None else route_area(parts, area)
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
    """Repoint one notes sidecar at the place where that file belongs now.

    A note that a conflict still holds back is pointed at its new place too: the
    session does not move again, so nothing would correct the path later.
    """
    match = _docs_pointer_re(docs).match(raw)
    if match is not None:
        new = _new_rel(Path(match["rest"]).parts, own_dest)
        return raw if new is None else match["prefix"] + "/".join(new)
    if os.path.isabs(raw):
        return raw
    target = Path(os.path.normpath(move.src.parent / raw))
    new = None
    if target.is_relative_to(docs):
        new = _new_rel(target.relative_to(docs).parts, own_dest)
    if new is not None:
        target = docs.joinpath(*new)
    elif not target.is_file():
        return raw
    return Path(os.path.relpath(target, move.dest.parent)).as_posix()


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate JSON key")
    return data


def _repoint_output_dir(metadata: Any, docs: Path, own_dest: Parts) -> bool:
    if not isinstance(metadata, dict) or not isinstance(
        metadata.get("output_dir"), str
    ):
        return False
    old = metadata["output_dir"]
    metadata["output_dir"] = _new_output_dir(old, docs, own_dest)
    return bool(metadata["output_dir"] != old)


def _note_rows(sessions: Any) -> Iterator[dict[str, Any]]:
    """Rows of ``note_sessions`` that carry a sidecar path."""
    for rows in sessions.values() if isinstance(sessions, dict) else ():
        for row in rows if isinstance(rows, list) else ():
            if isinstance(row, dict) and isinstance(row.get("sidecar"), str):
                yield row


def repointed_session(move: Move, docs: Path) -> bytes | None:
    """New bytes for a session-state.json, or None to move it unchanged.

    Only ``metadata.output_dir`` and ``note_sessions[*][].sidecar`` may change.
    ``raw_history_path`` is relative to the file itself, so it stays valid.
    """
    try:
        data = json.loads(
            move.src.read_text(encoding="utf-8"), object_pairs_hook=_unique_object
        )
    except ValueError, RecursionError:
        return None
    if not isinstance(data, dict):
        return None
    own_dest = move.dest.relative_to(rr_root(docs)).parts[:2]
    changed = _repoint_output_dir(data.get("metadata"), docs, own_dest)
    for row in _note_rows(data.get("note_sessions")):
        new = _new_sidecar(row["sidecar"], move, docs, own_dest)
        changed |= new != row["sidecar"]
        row["sidecar"] = new
    if not changed:
        return None
    try:
        return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()
    except UnicodeEncodeError:
        return None
