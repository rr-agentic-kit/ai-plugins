#!/usr/bin/env python3
"""Seed CE improve apply-plan lanes from the two lean audit payloads.

The lane rules are fixed set logic, so the script owns them and the agent only
fills each row's `intent` before rendering:

  fix      = compliance checks with result FAIL (all severities)
             + ranked opportunities with absorb `fix` and impact high|medium
  redesign = ranked opportunities with absorb `redesign` and impact high|medium
  dropped  = everything else (keep, defer, deferred, impact low)

Usage (from the user-project root; paths are confined to the cwd):

  python3 <plugin_root>/scripts/seed_apply_plan.py .ai/learning/ce-improve/<run-id>

Reads `compliance.json` + `opportunity.json` in that directory and writes
`apply-plan.json` there (refuses to overwrite unless --force, so filled intents
survive a re-run). Stdout: `wrote <path>`. Exit 0 on success; exit 2 on I/O or
JSON errors (stderr message for the agent to fix).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

_APPLY_IMPACT = frozenset({"high", "medium"})


def _safe_cli_path(path: Path) -> Path:
    """Canonicalize CLI paths and confine them to the process cwd."""
    resolved = Path(os.path.realpath(path))
    base = Path(os.path.realpath(os.getcwd()))
    if resolved != base and not resolved.is_relative_to(base):
        raise ValueError(f"path {str(path)!r} is outside the allowed directory")
    return resolved


def _load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: payload must be a JSON object")
    return data


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def _collect_compliance_fixes(
    compliance: dict[str, Any], seen: set[str]
) -> list[dict[str, str]]:
    fix: list[dict[str, str]] = []
    for row in compliance.get("checks", []):
        row_id = str(row.get("id", ""))
        if _norm(row.get("result")) == "fail" and row_id not in seen:
            seen.add(row_id)
            fix.append(
                {"source": "compliance", "id": row_id, "absorb": "fix", "intent": ""}
            )
    return fix


def _partition_opportunities(
    opportunity: dict[str, Any],
    fix: list[dict[str, str]],
    seen: set[str],
) -> tuple[list[dict[str, str]], int]:
    redesign: list[dict[str, str]] = []
    dropped = 0
    for row in opportunity.get("ranked", []):
        row_id = str(row.get("id", ""))
        absorb = _norm(row.get("absorb"))
        lane = {"fix": fix, "redesign": redesign}.get(absorb)
        if lane is None or _norm(row.get("impact")) not in _APPLY_IMPACT:
            dropped += 1
            continue
        if row_id in seen:
            continue
        seen.add(row_id)
        lane.append(
            {"source": "opportunity", "id": row_id, "absorb": absorb, "intent": ""}
        )
    return redesign, dropped


def build_plan(
    compliance: dict[str, Any], opportunity: dict[str, Any], scratch: Path
) -> dict[str, Any]:
    """Return a lean apply-plan payload with empty intents."""
    seen: set[str] = set()
    fix = _collect_compliance_fixes(compliance, seen)
    redesign, dropped = _partition_opportunities(opportunity, fix, seen)
    deferred = len(opportunity.get("deferred", []) or [])
    keep = len(opportunity.get("keep", []) or [])
    return {
        "kind": "apply-plan",
        "status": "ok",
        "reports": {
            "compliance": str(scratch / "compliance.md"),
            "opportunity": str(scratch / "opportunity.md"),
            "apply_plan": str(scratch / "apply-plan.md"),
        },
        "fix": fix,
        "redesign": redesign,
        "dropped": (
            f"Ranked not applied: {dropped}; Deferred: {deferred}; Keep: {keep}"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path, help="Improve run scratch dir")
    parser.add_argument(
        "--force", action="store_true", help="Overwrite an existing apply-plan.json"
    )
    args = parser.parse_args()
    try:
        scratch = _safe_cli_path(args.scratch)
        out = scratch / "apply-plan.json"
        if out.exists() and not args.force:
            raise FileExistsError(f"{out} exists; pass --force to overwrite")
        plan = build_plan(
            _load(scratch / "compliance.json"),
            _load(scratch / "opportunity.json"),
            Path(os.path.relpath(scratch)),
        )
        out.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, AttributeError) as exc:
        print(f"seed_apply_plan error: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
