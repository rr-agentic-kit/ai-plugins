"""Mutation subcommand handlers for session_state_cli."""

from __future__ import annotations

import argparse
from pathlib import Path

from session_state_store import (
    _atomic_write,
    _envelope,
    _fail,
    _find_single_fact_index,
    _load,
    _load_json_object_cmd,
    _missing_checkpoint,
    _parse_json_arg,
    _touch_metadata,
    _upsert_note_index_row,
)


def cmd_append_decision(args: argparse.Namespace) -> int:
    path = Path(args.path)
    data, obj, err = _load_json_object_cmd(
        path, args.json, "append-decision", "decision must be a JSON object"
    )
    if err is not None or data is None or obj is None:
        return err if err is not None else 1
    decisions = data.setdefault("decisions", [])
    if not isinstance(decisions, list):
        return _fail("append-decision", "SHAPE", "decisions is not a list")
    did = obj.get("id")
    if did and any(isinstance(r, dict) and r.get("id") == did for r in decisions):
        return _fail(
            "append-decision",
            "DUPLICATE_ID",
            f"decision id already exists: {did} (use rename-decision or a new id)",
        )
    decisions.append(obj)
    _touch_metadata(data, args.updated)
    _atomic_write(path, data)
    return _envelope(
        "append-decision",
        ok=True,
        result={
            "path": str(path),
            "id": obj.get("id"),
            "decisions_len": len(decisions),
        },
    )


def cmd_append_assumption(args: argparse.Namespace) -> int:
    path = Path(args.path)
    data, obj, err = _load_json_object_cmd(
        path, args.json, "append-assumption", "assumption must be a JSON object"
    )
    if err is not None or data is None or obj is None:
        return err if err is not None else 1
    assumptions = data.setdefault("assumptions", [])
    if not isinstance(assumptions, list):
        return _fail("append-assumption", "SHAPE", "assumptions is not a list")
    # upsert by id when present
    aid = obj.get("id")
    if aid:
        for i, row in enumerate(assumptions):
            if isinstance(row, dict) and row.get("id") == aid:
                assumptions[i] = {**row, **obj}
                _atomic_write(path, data)
                return _envelope(
                    "append-assumption",
                    ok=True,
                    result={"path": str(path), "id": aid, "upserted": True},
                )
    assumptions.append(obj)
    _atomic_write(path, data)
    return _envelope(
        "append-assumption",
        ok=True,
        result={"path": str(path), "id": aid, "assumptions_len": len(assumptions)},
    )


def cmd_set_checkpoint(args: argparse.Namespace) -> int:
    path = Path(args.path)
    data, patch, err = _load_json_object_cmd(
        path, args.json, "set-checkpoint", "checkpoint patch must be an object"
    )
    if err is not None or data is None or patch is None:
        return err if err is not None else 1
    cp = data.setdefault("checkpoint", {})
    if not isinstance(cp, dict):
        return _fail("set-checkpoint", "SHAPE", "checkpoint is not an object")
    # shallow merge; lists replace when provided
    for k, v in patch.items():
        cp[k] = v
    _touch_metadata(data, args.updated)
    if args.raw_history_path:
        meta = data.setdefault("metadata", {})
        if isinstance(meta, dict):
            meta["raw_history_path"] = args.raw_history_path
    _atomic_write(path, data)
    return _envelope(
        "set-checkpoint", ok=True, result={"path": str(path), "checkpoint": cp}
    )


def cmd_append_level_fact(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if (rc := _missing_checkpoint("append-level-fact", path)) is not None:
        return rc
    data = _load(path)
    facts = data.setdefault("level_facts", {})
    if not isinstance(facts, dict):
        return _fail("append-level-fact", "SHAPE", "level_facts is not an object")
    bucket = facts.setdefault(args.level, [])
    if not isinstance(bucket, list):
        return _fail(
            "append-level-fact", "SHAPE", f"level_facts.{args.level} is not a list"
        )
    bucket.append(args.text)
    _atomic_write(path, data)
    return _envelope(
        "append-level-fact",
        ok=True,
        result={"path": str(path), "level": args.level, "len": len(bucket)},
    )


def cmd_append_completed(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if (rc := _missing_checkpoint("append-completed", path)) is not None:
        return rc
    data = _load(path)
    cp = data.setdefault("checkpoint", {})
    if not isinstance(cp, dict):
        return _fail("append-completed", "SHAPE", "checkpoint is not an object")
    completed = cp.setdefault("levels_completed", [])
    if not isinstance(completed, list):
        return _fail("append-completed", "SHAPE", "levels_completed is not a list")
    if args.id not in completed:
        completed.append(args.id)
    _atomic_write(path, data)
    return _envelope(
        "append-completed",
        ok=True,
        result={
            "path": str(path),
            "id": args.id,
            "levels_completed_len": len(completed),
        },
    )


def cmd_set_resolution(args: argparse.Namespace) -> int:
    path = Path(args.path)
    data, obj, err = _load_json_object_cmd(
        path, args.json, "set-resolution", "resolution must be an object"
    )
    if err is not None or data is None or obj is None:
        return err if err is not None else 1
    data["resolution"] = obj
    _atomic_write(path, data)
    return _envelope(
        "set-resolution", ok=True, result={"path": str(path), "resolution": obj}
    )


def cmd_set_metadata(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if (rc := _missing_checkpoint("set-metadata", path)) is not None:
        return rc
    data = _load(path)
    meta = data.setdefault("metadata", {})
    if not isinstance(meta, dict):
        return _fail("set-metadata", "SHAPE", "metadata is not an object")
    if args.updated:
        meta["updated"] = args.updated
    if args.raw_history_path:
        meta["raw_history_path"] = args.raw_history_path
    if args.json:
        patch, err = _parse_json_arg(args.json, "set-metadata")
        if err is not None:
            return err
        if not isinstance(patch, dict):
            return _fail(
                "set-metadata", "INVALID_JSON", "metadata patch must be an object"
            )
        meta.update(patch)
    _atomic_write(path, data)
    return _envelope(
        "set-metadata", ok=True, result={"path": str(path), "metadata": meta}
    )


def cmd_rename_decision(args: argparse.Namespace) -> int:
    command = "rename-decision"
    path = Path(args.path)
    if (rc := _missing_checkpoint(command, path)) is not None:
        return rc
    data = _load(path)
    decisions = data.get("decisions")
    if not isinstance(decisions, list):
        return _fail(command, "SHAPE", "decisions is not a list")
    rows = [r for r in decisions if isinstance(r, dict)]
    if any(r.get("id") == args.to_id for r in rows):
        return _fail(command, "DUPLICATE_ID", f"target id already exists: {args.to_id}")
    matches = [r for r in rows if r.get("id") == args.from_id]
    if not matches:
        return _fail(command, "NO_MATCH", f"no decision with id: {args.from_id}")
    # Duplicate ids: rename the latest occurrence (the later, colliding append).
    matches[-1]["id"] = args.to_id
    _atomic_write(path, data)
    return _envelope(
        command,
        ok=True,
        result={
            "path": str(path),
            "from": args.from_id,
            "to": args.to_id,
            "occurrences": len(matches),
        },
    )


def cmd_replace_level_fact(args: argparse.Namespace) -> int:
    command = "replace-level-fact"
    path = Path(args.path)
    if (rc := _missing_checkpoint(command, path)) is not None:
        return rc
    if args.text is None and not args.remove:
        return _fail(command, "INVALID_ARGS", "provide --text or --remove")
    data = _load(path)
    facts = data.get("level_facts")
    bucket = facts.get(args.level) if isinstance(facts, dict) else None
    if not isinstance(bucket, list):
        return _fail(command, "SHAPE", f"level_facts.{args.level} is not a list")
    index, err = _find_single_fact_index(bucket, args.level, args.match, command)
    if err is not None or index is None:
        return err if err is not None else 1
    if args.remove:
        del bucket[index]
    else:
        bucket[index] = args.text
    _atomic_write(path, data)
    return _envelope(
        command,
        ok=True,
        result={
            "path": str(path),
            "level": args.level,
            "index": index,
            "removed": bool(args.remove),
            "len": len(bucket),
        },
    )


def cmd_append_note_index(args: argparse.Namespace) -> int:
    command = "append-note-index"
    path = Path(args.path)
    data, obj, err = _load_json_object_cmd(
        path, args.json, command, "note index entry must be an object with id"
    )
    if err is not None or data is None or obj is None:
        return err if err is not None else 1
    if not obj.get("id"):
        return _fail(
            command, "INVALID_JSON", "note index entry must be an object with id"
        )
    sessions = data.setdefault("note_sessions", {})
    if not isinstance(sessions, dict):
        return _fail(command, "SHAPE", "note_sessions is not an object")
    bucket = sessions.setdefault(args.level, [])
    if not isinstance(bucket, list):
        return _fail(command, "SHAPE", f"note_sessions.{args.level} is not a list")
    upserted = _upsert_note_index_row(bucket, obj)
    _atomic_write(path, data)
    extra = {"upserted": True} if upserted else {"len": len(bucket)}
    return _envelope(
        command,
        ok=True,
        result={"path": str(path), "level": args.level, "id": obj["id"], **extra},
    )
