#!/usr/bin/env python3
"""Validate identify-missing three-bucket reconciliation over assess manifests.

Equation SoT: refs/shared-heuristics.md § identify-missing reconciliation.

  python3 skills/s-tester/scripts/reconcile_missing.py --assess assess.json
  python3 skills/s-tester/scripts/reconcile_missing.py --assess assess.json --missing missing.json

Stdout: { ok, enumeration_complete, equation, uncovered_production_paths, errors[] }.
Exit 0 when JSON emitted (ok may be false); 1 on I/O/arg error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def _fail(msg: str) -> int:
    print(msg, file=sys.stderr)
    return 1


def _load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected object")
    # Accept PhaseOutput wrapper or bare data
    if "data" in data and isinstance(data["data"], dict):
        return data["data"]
    return data


def _bucket_signals(assess: dict[str, Any]) -> tuple[set[str], set[str]]:
    """Return (missing_paths, excluded_paths) from assess signals."""
    signals = list(assess.get("signals") or [])
    # Also flatten scopes[].signals when present
    for scope in assess.get("scopes") or []:
        if isinstance(scope, dict):
            signals.extend(scope.get("signals") or [])
    missing_paths: set[str] = set()
    excluded_paths: set[str] = set()
    for sig in signals:
        if not isinstance(sig, dict):
            continue
        path = sig.get("path") or sig.get("production_path") or ""
        if not path:
            continue
        kind = sig.get("kind")
        if kind in {"missing_test", "missing_coverage"}:
            missing_paths.add(path)
        elif kind == "non_testable":
            excluded_paths.add(path)
    return missing_paths, excluded_paths


def _paths_of(rows: list[Any]) -> set[str]:
    paths = {
        (it.get("production_path") or it.get("path") or "")
        for it in rows
        if isinstance(it, dict)
    }
    paths.discard("")
    return paths


def _cross_check_missing(missing_data: dict[str, Any], errors: list[str]) -> bool:
    """Append cross-check errors; return False when the equation must fail."""
    ok = True
    item_paths = _paths_of(missing_data.get("items") or [])
    excl_paths = _paths_of(missing_data.get("excluded") or [])
    if item_paths & excl_paths:
        errors.append("identify-missing items∩excluded non-empty")
        ok = False
    reported_uncovered = list(missing_data.get("uncovered_production_paths") or [])
    if reported_uncovered:
        errors.append(f"identify-missing uncovered non-empty: {reported_uncovered}")
        ok = False
    return ok


def reconcile(
    assess: dict[str, Any], missing_data: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Pure reconciliation of assess production files into missing/excluded/covered."""
    manifest = assess.get("scope_manifest") or {}
    production = list(manifest.get("production_files") or [])
    missing_paths, excluded_paths = _bucket_signals(assess)
    adequately = [
        p for p in production if p not in missing_paths and p not in excluded_paths
    ]
    uncovered = [
        p
        for p in production
        if sum([p in missing_paths, p in excluded_paths, p in adequately]) != 1
    ]
    left = len(missing_paths) + len(excluded_paths) + len(adequately)
    right = len(production)
    equation_ok = left == right and not uncovered
    errors: list[str] = []
    if left != right:
        errors.append(
            f"equation mismatch: items({len(missing_paths)})+"
            f"excluded({len(excluded_paths)})+"
            f"covered({len(adequately)})={left} !== production_files({right})"
        )
    if uncovered:
        errors.append(f"uncovered_production_paths: {uncovered}")
    if missing_data is not None and not _cross_check_missing(missing_data, errors):
        equation_ok = False
    ok = equation_ok and not errors
    return {
        "ok": ok,
        "enumeration_complete": ok,
        "equation": {
            "items": len(missing_paths),
            "excluded": len(excluded_paths),
            "adequately_covered": len(adequately),
            "production_files": right,
        },
        "uncovered_production_paths": uncovered,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--assess", type=Path, required=True, help="assess PhaseOutput/data JSON"
    )
    parser.add_argument(
        "--missing",
        type=Path,
        help="optional identify-missing PhaseOutput/data to cross-check",
    )
    args = parser.parse_args()
    try:
        assess = _load(args.assess)
        missing_data = _load(args.missing) if args.missing is not None else None
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return _fail(str(exc))
    print(json.dumps(reconcile(assess, missing_data), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
