#!/usr/bin/env python3
"""Recompute s-refactor state.json counters from assess (+ optional scope change).

  python3 update_state.py --refactor-dir .ai/refactor/<id> --assess PATH
    [--scope-changed yes|no] [--epoch N] [--epoch-cap N] [--write]

Without --write: print updated state JSON to stdout.
With --write: merge into refactor-dir/state.json (create if missing).

Exit 0 ok; 1 usage/IO.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def remaining_fix(assess: dict[str, Any]) -> int:
    summary = assess.get("summary") or {}
    if isinstance(summary, dict) and "remaining_fix" in summary:
        return int(summary["remaining_fix"])
    findings = assess.get("findings") or []
    return sum(
        1 for f in findings if isinstance(f, dict) and f.get("auto_fixable") is True
    )


def apply_counters(
    state: dict[str, Any],
    *,
    rem: int,
    scope_changed: bool,
    epoch: int | None,
    epoch_cap: int | None,
) -> dict[str, Any]:
    out = dict(state)
    if epoch is not None:
        out["current_epoch"] = epoch
    if epoch_cap is not None:
        out["epoch_cap"] = epoch_cap
    out["last_assess_remaining_fix"] = rem
    if scope_changed:
        out["consecutive_zero_fix_assessments"] = 0
    elif rem == 0:
        out["consecutive_zero_fix_assessments"] = (
            int(out.get("consecutive_zero_fix_assessments") or 0) + 1
        )
    else:
        out["consecutive_zero_fix_assessments"] = 0
    if "status" not in out:
        out["status"] = "in_progress"
    if "terminal_reason" not in out:
        out["terminal_reason"] = None
    return out


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refactor-dir", type=Path, required=True)
    parser.add_argument("--assess", type=Path, required=True)
    parser.add_argument(
        "--scope-changed",
        choices=("yes", "no"),
        default="no",
        help="yes when verified edits changed expanded_files",
    )
    parser.add_argument("--epoch", type=int, default=None)
    parser.add_argument("--epoch-cap", type=int, default=None)
    parser.add_argument("--write", action="store_true")
    return parser


def _load_or_init_state(
    state_path: Path, *, epoch: int | None, epoch_cap: int | None
) -> dict[str, Any]:
    if state_path.is_file():
        data = json.loads(state_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
        raise ValueError(f"state.json must be a JSON object: {state_path}")
    return {
        "epoch_cap": epoch_cap or 5,
        "current_epoch": epoch or 1,
        "consecutive_zero_fix_assessments": 0,
        "last_assess_remaining_fix": None,
        "status": "in_progress",
        "terminal_reason": None,
    }


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        assess = json.loads(args.assess.read_text(encoding="utf-8"))
        state_path = args.refactor_dir / "state.json"
        state = _load_or_init_state(
            state_path, epoch=args.epoch, epoch_cap=args.epoch_cap
        )
        updated = apply_counters(
            state,
            rem=remaining_fix(assess),
            scope_changed=args.scope_changed == "yes",
            epoch=args.epoch,
            epoch_cap=args.epoch_cap,
        )
        payload = json.dumps(updated, indent=2) + "\n"
        if args.write:
            args.refactor_dir.mkdir(parents=True, exist_ok=True)
            state_path.write_text(payload, encoding="utf-8")
            print(state_path)
        else:
            sys.stdout.write(payload)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
