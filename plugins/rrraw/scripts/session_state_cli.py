#!/usr/bin/env python3
"""Session-state checkpoint CLI — project and mutate without loading the whole file."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path
from typing import Any

from session_state_mutations import cmd_append_assumption as cmd_append_assumption
from session_state_mutations import cmd_append_completed as cmd_append_completed
from session_state_mutations import cmd_append_decision as cmd_append_decision
from session_state_mutations import cmd_append_level_fact as cmd_append_level_fact
from session_state_mutations import cmd_append_note_index as cmd_append_note_index
from session_state_mutations import cmd_rename_decision as cmd_rename_decision
from session_state_mutations import cmd_replace_level_fact as cmd_replace_level_fact
from session_state_mutations import cmd_set_checkpoint as cmd_set_checkpoint
from session_state_mutations import cmd_set_metadata as cmd_set_metadata
from session_state_mutations import cmd_set_resolution as cmd_set_resolution
from session_state_parser import build_parser as _build_parser_with_handlers
from session_state_store import _DEFAULT_ASSUMPTIONS_TAIL as _DEFAULT_ASSUMPTIONS_TAIL
from session_state_store import _DEFAULT_DECISIONS_TAIL as _DEFAULT_DECISIONS_TAIL
from session_state_store import _atomic_write as _atomic_write
from session_state_store import _envelope as _envelope
from session_state_store import _fail as _fail
from session_state_store import _find_single_fact_index as _find_single_fact_index
from session_state_store import _load as _load
from session_state_store import _load_json_object_cmd as _load_json_object_cmd
from session_state_store import _missing_checkpoint as _missing_checkpoint
from session_state_store import _parse_json_arg as _parse_json_arg
from session_state_store import _project_view as _project_view
from session_state_store import _tail as _tail
from session_state_store import _touch_metadata as _touch_metadata
from session_state_store import _upsert_note_index_row as _upsert_note_index_row


def cmd_view(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if (rc := _missing_checkpoint("view", path)) is not None:
        return rc
    data = _load(path)
    preset = args.preset
    result = _project_view(data, preset, args.decisions, args.assumptions)
    return _envelope(
        "view",
        ok=True,
        result={"path": str(path), "preset": preset, "projection": result},
    )


def cmd_get(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if (rc := _missing_checkpoint("get", path)) is not None:
        return rc
    data = _load(path)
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
    path = Path(args.path)
    if (rc := _missing_checkpoint("dump", path)) is not None:
        return rc
    data = _load(path)
    return _envelope(
        "dump",
        ok=True,
        result={"path": str(path), "data": data, "warning": "full dump"},
    )


def build_parser() -> argparse.ArgumentParser:
    return _build_parser_with_handlers(
        {
            "view": cmd_view,
            "get": cmd_get,
            "dump": cmd_dump,
            "append-decision": cmd_append_decision,
            "append-assumption": cmd_append_assumption,
            "set-checkpoint": cmd_set_checkpoint,
            "append-level-fact": cmd_append_level_fact,
            "rename-decision": cmd_rename_decision,
            "replace-level-fact": cmd_replace_level_fact,
            "append-note-index": cmd_append_note_index,
            "append-completed": cmd_append_completed,
            "set-resolution": cmd_set_resolution,
            "set-metadata": cmd_set_metadata,
        },
        description=__doc__ or "",
    )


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
