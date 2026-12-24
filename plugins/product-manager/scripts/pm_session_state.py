#!/usr/bin/env python3
"""Session-state checkpoint CLI — project and mutate without loading
the whole file into agent context.

Invoke (from plugin root, with PYTHONPATH=scripts or via session_state.sh):
  python3 scripts/pm_session_state.py view --path <phase>/session-state.json
  python3 scripts/pm_session_state.py get --path ... --keys checkpoint,metadata
  python3 scripts/pm_session_state.py append-decision --path ... --json '{...}'
  python3 scripts/pm_session_state.py rename-decision --path ... --from d-1 --to d-2
  python3 scripts/pm_session_state.py replace-level-fact --path ... --level mrd \
      --match 'stale phrase' --text 'corrected fact'
  python3 scripts/pm_session_state.py append-note-index --path ... --level prd \
      --json '{"id": "n-001", "sidecar": "../plan/prd.notes.yaml"}'

Stdout: one JSON envelope per call. Agents MUST NOT Read the checkpoint file whole;
use this CLI (or an equivalent projection). Full dump requires --i-know (anti-pattern).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any


def _envelope(
    command: str, *, ok: bool, result: Any = None, error: dict[str, Any] | None = None
) -> int:
    json.dump(
        {"command": command, "ok": ok, "result": result, "error": error}, sys.stdout
    )
    sys.stdout.write("\n")
    sys.stdout.flush()
    return 0 if ok else 1


def _fail(command: str, code: str, message: str) -> int:
    return _envelope(command, ok=False, error={"code": code, "message": message})


def _load(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("session-state root must be an object")
    return data


def _upsert_by_id(rows: list[Any], obj: dict[str, Any]) -> bool:
    """Merge obj into the first dict row with the same id; True when merged."""
    for i, row in enumerate(rows):
        if isinstance(row, dict) and row.get("id") == obj.get("id"):
            rows[i] = {**row, **obj}
            return True
    return False


def _atomic_write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".session-state.", suffix=".json", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


def _tail(items: Any, n: int) -> list[Any]:
    if not isinstance(items, list):
        return []
    if n <= 0:
        return []
    return items[-n:]


def _project_view(
    data: dict[str, Any], preset: str, decisions_n: int, assumptions_n: int
) -> dict[str, Any]:
    """Projection for the view command (never includes item_registry: bloat)."""
    if preset == "status":
        return {
            "metadata": data.get("metadata"),
            "checkpoint": data.get("checkpoint"),
            "preferences": data.get("preferences"),
        }
    if preset == "tail":
        return {
            "decisions_tail": _tail(data.get("decisions"), decisions_n),
            "assumptions_tail": _tail(data.get("assumptions"), assumptions_n),
            "level_facts_tail": {
                k: _tail(v, assumptions_n) if isinstance(v, list) else v
                for k, v in (data.get("level_facts") or {}).items()
            },
        }
    return {  # resume (default)
        "metadata": data.get("metadata"),
        "checkpoint": data.get("checkpoint"),
        "preferences": data.get("preferences"),
        "resolution": data.get("resolution"),
        "cuts": data.get("cuts"),
        "project_posture": data.get("project_posture"),
        "discovery_complete": data.get("discovery_complete"),
        "frozen_levels": data.get("frozen_levels"),
        "decisions_tail": _tail(data.get("decisions"), decisions_n),
        "assumptions_tail": _tail(data.get("assumptions"), assumptions_n),
        "composed_docs": data.get("composed_docs"),
        "note_sessions": data.get("note_sessions"),
    }


def _load_checkpoint(
    args: argparse.Namespace, command: str
) -> tuple[Path, dict[str, Any] | None, int | None]:
    path = Path(args.path)
    if not path.is_file():
        return path, None, _fail(command, "MISSING_CHECKPOINT", f"not found: {path}")
    return path, _load(path), None


def cmd_view(args: argparse.Namespace) -> int:
    path, data, err = _load_checkpoint(args, "view")
    if err is not None or data is None:
        return err if err is not None else 1
    preset = args.preset
    result = _project_view(data, preset, args.decisions, args.assumptions)
    return _envelope(
        "view",
        ok=True,
        result={"path": str(path), "preset": preset, "projection": result},
    )


def cmd_get(args: argparse.Namespace) -> int:
    path, data, err = _load_checkpoint(args, "get")
    if err is not None or data is None:
        return err if err is not None else 1
    keys = [k.strip() for k in args.keys.split(",") if k.strip()]
    if not keys:
        return _fail("get", "INVALID_ARGS", "provide --keys a,b,c")
    blocked = {"item_registry"} if not args.allow_registry else set()
    out: dict[str, Any] = {}
    for key in keys:
        if key in blocked:
            return _fail(
                "get",
                "READ_BUDGET",
                "item_registry blocked by default "
                "(use --allow-registry only when minting ids)",
            )
        if key not in data:
            return _fail("get", "KEY_MISSING", f"missing top-level key: {key}")
        out[key] = data[key]
    return _envelope(
        "get", ok=True, result={"path": str(path), "keys": keys, "projection": out}
    )


def cmd_dump(args: argparse.Namespace) -> int:
    if not args.i_know:
        return _fail(
            "dump",
            "READ_BUDGET",
            "full dump forbidden for agents; use view/get, "
            "or pass --i-know (anti-pattern)",
        )
    path, data, err = _load_checkpoint(args, "dump")
    if err is not None or data is None:
        return err if err is not None else 1
    return _envelope(
        "dump",
        ok=True,
        result={"path": str(path), "data": data, "warning": "full dump"},
    )


def _parse_json_arg(raw: str, command: str) -> tuple[Any | None, int | None]:
    try:
        return json.loads(raw), None
    except json.JSONDecodeError as e:
        return None, _fail(command, "INVALID_JSON", str(e))


def cmd_append_decision(args: argparse.Namespace) -> int:
    path, data, err = _load_checkpoint(args, "append-decision")
    if err is not None or data is None:
        return err if err is not None else 1
    obj, j_err = _parse_json_arg(args.json, "append-decision")
    if j_err is not None:
        return j_err
    if not isinstance(obj, dict):
        return _fail(
            "append-decision", "INVALID_JSON", "decision must be a JSON object"
        )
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
    if args.updated:
        meta = data.setdefault("metadata", {})
        if isinstance(meta, dict):
            meta["updated"] = args.updated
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
    path, data, err = _load_checkpoint(args, "append-assumption")
    if err is not None or data is None:
        return err if err is not None else 1
    obj, j_err = _parse_json_arg(args.json, "append-assumption")
    if j_err is not None:
        return j_err
    if not isinstance(obj, dict):
        return _fail(
            "append-assumption", "INVALID_JSON", "assumption must be a JSON object"
        )
    assumptions = data.setdefault("assumptions", [])
    if not isinstance(assumptions, list):
        return _fail("append-assumption", "SHAPE", "assumptions is not a list")
    # upsert by id when present
    aid = obj.get("id")
    if aid and _upsert_by_id(assumptions, obj):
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
    path, data, err = _load_checkpoint(args, "set-checkpoint")
    if err is not None or data is None:
        return err if err is not None else 1
    patch, j_err = _parse_json_arg(args.json, "set-checkpoint")
    if j_err is not None:
        return j_err
    if not isinstance(patch, dict):
        return _fail(
            "set-checkpoint", "INVALID_JSON", "checkpoint patch must be an object"
        )
    cp = data.setdefault("checkpoint", {})
    if not isinstance(cp, dict):
        return _fail("set-checkpoint", "SHAPE", "checkpoint is not an object")
    # shallow merge; lists replace when provided
    for k, v in patch.items():
        cp[k] = v
    if args.updated:
        meta = data.setdefault("metadata", {})
        if isinstance(meta, dict):
            meta["updated"] = args.updated
    if args.raw_history_path:
        meta = data.setdefault("metadata", {})
        if isinstance(meta, dict):
            meta["raw_history_path"] = args.raw_history_path
    _atomic_write(path, data)
    return _envelope(
        "set-checkpoint", ok=True, result={"path": str(path), "checkpoint": cp}
    )


def cmd_append_level_fact(args: argparse.Namespace) -> int:
    path, data, err = _load_checkpoint(args, "append-level-fact")
    if err is not None or data is None:
        return err if err is not None else 1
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
    path, data, err = _load_checkpoint(args, "append-completed")
    if err is not None or data is None:
        return err if err is not None else 1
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
    path, data, err = _load_checkpoint(args, "set-resolution")
    if err is not None or data is None:
        return err if err is not None else 1
    obj, j_err = _parse_json_arg(args.json, "set-resolution")
    if j_err is not None:
        return j_err
    if not isinstance(obj, dict):
        return _fail("set-resolution", "INVALID_JSON", "resolution must be an object")
    data["resolution"] = obj
    _atomic_write(path, data)
    return _envelope(
        "set-resolution", ok=True, result={"path": str(path), "resolution": obj}
    )


def cmd_set_metadata(args: argparse.Namespace) -> int:
    path, data, err = _load_checkpoint(args, "set-metadata")
    if err is not None or data is None:
        return err if err is not None else 1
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
    path, data, err = _load_checkpoint(args, command)
    if err is not None or data is None:
        return err if err is not None else 1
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


def _find_single_fact_index(
    bucket: list[Any], level: str, match: str, command: str
) -> tuple[int | None, int | None]:
    hits = [i for i, row in enumerate(bucket) if isinstance(row, str) and match in row]
    if not hits:
        return None, _fail(command, "NO_MATCH", f"no level_facts.{level} entry matches")
    if len(hits) > 1:
        return None, _fail(
            command, "AMBIGUOUS_MATCH", f"{len(hits)} entries match; narrow --match"
        )
    return hits[0], None


def cmd_replace_level_fact(args: argparse.Namespace) -> int:
    command = "replace-level-fact"
    path, data, err = _load_checkpoint(args, command)
    if err is not None or data is None:
        return err if err is not None else 1
    if args.text is None and not args.remove:
        return _fail(command, "INVALID_ARGS", "provide --text or --remove")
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


def _note_sessions_bucket(
    data: dict[str, Any], level: str, command: str
) -> tuple[list[Any] | None, int | None]:
    sessions = data.setdefault("note_sessions", {})
    if not isinstance(sessions, dict):
        return None, _fail(command, "SHAPE", "note_sessions is not an object")
    bucket = sessions.setdefault(level, [])
    if not isinstance(bucket, list):
        return None, _fail(command, "SHAPE", f"note_sessions.{level} is not a list")
    return bucket, None


def cmd_append_note_index(args: argparse.Namespace) -> int:
    command = "append-note-index"
    path, data, err = _load_checkpoint(args, command)
    if err is not None or data is None:
        return err if err is not None else 1
    obj, j_err = _parse_json_arg(args.json, command)
    if j_err is not None:
        return j_err
    if not isinstance(obj, dict) or not obj.get("id"):
        return _fail(
            command, "INVALID_JSON", "note index entry must be an object with id"
        )
    bucket, b_err = _note_sessions_bucket(data, args.level, command)
    if b_err is not None or bucket is None:
        return b_err if b_err is not None else 1
    upserted = _upsert_by_id(bucket, obj)
    if not upserted:
        bucket.append(obj)
    _atomic_write(path, data)
    extra = {"upserted": True} if upserted else {"len": len(bucket)}
    return _envelope(
        command,
        ok=True,
        result={"path": str(path), "level": args.level, "id": obj["id"], **extra},
    )


def _add_path(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("--path", required=True, help="Path to session-state.json")


def _register_read_commands(sub: Any) -> None:
    v = sub.add_parser(
        "view", help="Project resume/status/tail preset (default resume)"
    )
    _add_path(v)
    v.add_argument("--preset", choices=("resume", "status", "tail"), default="resume")
    v.add_argument("--decisions", type=int, default=3, help="Tail length for decisions")
    v.add_argument(
        "--assumptions", type=int, default=5, help="Tail length for assumptions"
    )
    v.set_defaults(func=cmd_view)

    g = sub.add_parser("get", help="Project named top-level keys")
    _add_path(g)
    g.add_argument("--keys", required=True, help="Comma-separated top-level keys")
    g.add_argument("--allow-registry", action="store_true")
    g.set_defaults(func=cmd_get)

    d = sub.add_parser("dump", help="Full file (anti-pattern; requires --i-know)")
    _add_path(d)
    d.add_argument("--i-know", action="store_true")
    d.set_defaults(func=cmd_dump)


def _register_append_commands(sub: Any) -> None:
    ad = sub.add_parser(
        "append-decision", help="Append one decisions[] object (rejects duplicate id)"
    )
    _add_path(ad)
    ad.add_argument("--json", required=True)
    ad.add_argument("--updated", default=None)
    ad.set_defaults(func=cmd_append_decision)

    aa = sub.add_parser(
        "append-assumption", help="Append or upsert assumptions[] by id"
    )
    _add_path(aa)
    aa.add_argument("--json", required=True)
    aa.set_defaults(func=cmd_append_assumption)

    sc = sub.add_parser("set-checkpoint", help="Shallow-merge into checkpoint")
    _add_path(sc)
    sc.add_argument("--json", required=True)
    sc.add_argument("--updated", default=None)
    sc.add_argument("--raw-history-path", default=None)
    sc.set_defaults(func=cmd_set_checkpoint)

    alf = sub.add_parser(
        "append-level-fact", help="Append string to level_facts[level]"
    )
    _add_path(alf)
    alf.add_argument("--level", required=True)
    alf.add_argument("--text", required=True)
    alf.set_defaults(func=cmd_append_level_fact)


def _register_decision_fact_updates(sub: Any) -> None:
    rd = sub.add_parser(
        "rename-decision", help="Rename a decision id (latest occurrence)"
    )
    _add_path(rd)
    rd.add_argument("--from", dest="from_id", required=True)
    rd.add_argument("--to", dest="to_id", required=True)
    rd.set_defaults(func=cmd_rename_decision)

    rlf = sub.add_parser(
        "replace-level-fact",
        help="Replace or --remove the one level_facts[level] entry matching --match",
    )
    _add_path(rlf)
    rlf.add_argument("--level", required=True)
    rlf.add_argument("--match", required=True, help="Substring; must hit exactly one")
    rlf_mode = rlf.add_mutually_exclusive_group()
    rlf_mode.add_argument("--text", default=None)
    rlf_mode.add_argument("--remove", action="store_true")
    rlf.set_defaults(func=cmd_replace_level_fact)


def _register_metadata_updates(sub: Any) -> None:
    ani = sub.add_parser(
        "append-note-index", help="Append or upsert note_sessions[level] entry by id"
    )
    _add_path(ani)
    ani.add_argument("--level", required=True)
    ani.add_argument("--json", required=True)
    ani.set_defaults(func=cmd_append_note_index)

    ac = sub.add_parser(
        "append-completed", help="Append id to checkpoint.levels_completed"
    )
    _add_path(ac)
    ac.add_argument("--id", required=True)
    ac.set_defaults(func=cmd_append_completed)

    sr = sub.add_parser("set-resolution", help="Replace resolution object")
    _add_path(sr)
    sr.add_argument("--json", required=True)
    sr.set_defaults(func=cmd_set_resolution)

    sm = sub.add_parser("set-metadata", help="Patch metadata fields")
    _add_path(sm)
    sm.add_argument("--updated", default=None)
    sm.add_argument("--raw-history-path", default=None)
    sm.add_argument("--json", default=None)
    sm.set_defaults(func=cmd_set_metadata)


def _register_update_commands(sub: Any) -> None:
    _register_decision_fact_updates(sub)
    _register_metadata_updates(sub)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pm_session_state", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    _register_read_commands(sub)
    _register_append_commands(sub)
    _register_update_commands(sub)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        func: Callable[[argparse.Namespace], int] = args.func
        return func(args)
    except Exception as e:
        return _fail(getattr(args, "command", "session_state"), "EXCEPTION", str(e))


if __name__ == "__main__":
    raise SystemExit(main())
