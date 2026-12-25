"""Argparse subcommand registration for session_state_cli."""

from __future__ import annotations

import argparse
from typing import Any

from session_state_store import _DEFAULT_ASSUMPTIONS_TAIL, _DEFAULT_DECISIONS_TAIL


def _add_path(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("--path", required=True, help="Path to session-state.json")


def build_parser(
    handlers: dict[str, Any], *, description: str = ""
) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="session_state_cli", description=description)
    sub = p.add_subparsers(dest="command", required=True)
    _register_read_commands(sub, handlers)
    _register_append_commands(sub, handlers)
    _register_update_commands(sub, handlers)
    return p


def _register_read_commands(sub: Any, h: dict[str, Any]) -> None:
    v = sub.add_parser(
        "view", help="Project resume/status/tail preset (default resume)"
    )
    _add_path(v)
    v.add_argument("--preset", choices=("resume", "status", "tail"), default="resume")
    v.add_argument("--decisions", type=int, default=_DEFAULT_DECISIONS_TAIL)
    v.add_argument("--assumptions", type=int, default=_DEFAULT_ASSUMPTIONS_TAIL)
    v.set_defaults(func=h["view"])
    g = sub.add_parser("get", help="Project named top-level keys")
    _add_path(g)
    g.add_argument("--keys", required=True, help="Comma-separated top-level keys")
    g.add_argument("--allow-registry", action="store_true")
    g.set_defaults(func=h["get"])
    d = sub.add_parser("dump", help="Full file (anti-pattern; requires --i-know)")
    _add_path(d)
    d.add_argument("--i-know", action="store_true")
    d.set_defaults(func=h["dump"])


def _register_append_commands(sub: Any, h: dict[str, Any]) -> None:
    ad = sub.add_parser(
        "append-decision", help="Append one decisions[] object (rejects duplicate id)"
    )
    _add_path(ad)
    ad.add_argument("--json", required=True)
    ad.add_argument("--updated", default=None)
    ad.set_defaults(func=h["append-decision"])
    aa = sub.add_parser(
        "append-assumption", help="Append or upsert assumptions[] by id"
    )
    _add_path(aa)
    aa.add_argument("--json", required=True)
    aa.set_defaults(func=h["append-assumption"])
    sc = sub.add_parser("set-checkpoint", help="Shallow-merge into checkpoint")
    _add_path(sc)
    sc.add_argument("--json", required=True)
    sc.add_argument("--updated", default=None)
    sc.add_argument("--raw-history-path", default=None)
    sc.set_defaults(func=h["set-checkpoint"])
    alf = sub.add_parser(
        "append-level-fact", help="Append string to level_facts[level]"
    )
    _add_path(alf)
    alf.add_argument("--level", required=True)
    alf.add_argument("--text", required=True)
    alf.set_defaults(func=h["append-level-fact"])


def _register_decision_fact_updates(sub: Any, h: dict[str, Any]) -> None:
    rd = sub.add_parser(
        "rename-decision", help="Rename a decision id (latest occurrence)"
    )
    _add_path(rd)
    rd.add_argument("--from", dest="from_id", required=True)
    rd.add_argument("--to", dest="to_id", required=True)
    rd.set_defaults(func=h["rename-decision"])
    rlf = sub.add_parser(
        "replace-level-fact", help="Replace or --remove level_facts[level]"
    )
    _add_path(rlf)
    rlf.add_argument("--level", required=True)
    rlf.add_argument("--match", required=True)
    mode = rlf.add_mutually_exclusive_group()
    mode.add_argument("--text", default=None)
    mode.add_argument("--remove", action="store_true")
    rlf.set_defaults(func=h["replace-level-fact"])


def _register_meta_updates(sub: Any, h: dict[str, Any]) -> None:
    ani = sub.add_parser(
        "append-note-index", help="Append or upsert note_sessions[level]"
    )
    _add_path(ani)
    ani.add_argument("--level", required=True)
    ani.add_argument("--json", required=True)
    ani.set_defaults(func=h["append-note-index"])
    ac = sub.add_parser(
        "append-completed", help="Append id to checkpoint.levels_completed"
    )
    _add_path(ac)
    ac.add_argument("--id", required=True)
    ac.set_defaults(func=h["append-completed"])
    sr = sub.add_parser("set-resolution", help="Replace resolution object")
    _add_path(sr)
    sr.add_argument("--json", required=True)
    sr.set_defaults(func=h["set-resolution"])
    sm = sub.add_parser("set-metadata", help="Patch metadata fields")
    _add_path(sm)
    sm.add_argument("--updated", default=None)
    sm.add_argument("--raw-history-path", default=None)
    sm.add_argument("--json", default=None)
    sm.set_defaults(func=h["set-metadata"])


def _register_update_commands(sub: Any, h: dict[str, Any]) -> None:
    _register_decision_fact_updates(sub, h)
    _register_meta_updates(sub, h)
