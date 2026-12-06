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
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return _fail(str(exc))

    manifest = assess.get("scope_manifest") or {}
    production = list(manifest.get("production_files") or [])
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
        kind = sig.get("kind")
        path = sig.get("path") or sig.get("production_path") or ""
        if not path:
            continue
        if kind in {"missing_test", "missing_coverage"}:
            missing_paths.add(path)
        elif kind == "non_testable":
            excluded_paths.add(path)

    adequately = [
        p for p in production if p not in missing_paths and p not in excluded_paths
    ]
    uncovered = [
        p
        for p in production
        if p not in missing_paths and p not in excluded_paths and p not in adequately
    ]
    # adequately already = production - missing - excluded; uncovered should be empty
    uncovered = []
    for p in production:
        in_missing = p in missing_paths
        in_excluded = p in excluded_paths
        in_adequate = p in adequately
        buckets = sum([in_missing, in_excluded, in_adequate])
        if buckets != 1:
            uncovered.append(p)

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

    if args.missing is not None:
        try:
            missing_data = _load(args.missing)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return _fail(str(exc))
        items = missing_data.get("items") or []
        excl = missing_data.get("excluded") or []
        item_paths = {
            (it.get("production_path") or it.get("path") or "")
            for it in items
            if isinstance(it, dict)
        }
        item_paths.discard("")
        excl_paths = {
            (it.get("production_path") or it.get("path") or "")
            for it in excl
            if isinstance(it, dict)
        }
        excl_paths.discard("")
        if item_paths & excl_paths:
            errors.append("identify-missing items∩excluded non-empty")
            equation_ok = False
        reported_uncovered = list(missing_data.get("uncovered_production_paths") or [])
        if reported_uncovered:
            errors.append(f"identify-missing uncovered non-empty: {reported_uncovered}")
            equation_ok = False

    payload = {
        "ok": equation_ok and not errors,
        "enumeration_complete": equation_ok and not errors,
        "equation": {
            "items": len(missing_paths),
            "excluded": len(excluded_paths),
            "adequately_covered": len(adequately),
            "production_files": right,
        },
        "uncovered_production_paths": uncovered,
        "errors": errors,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
