#!/usr/bin/env python3
"""Merge epoch-scoped assess partials into epoch-{NNN}-assess.json with summary.

  python3 merge_assess.py --refactor-dir .ai/refactor/<id> --epoch N
    [--scope-file PATH ...] | [--scope-json PATH]

Globs only epochs/epoch-{NNN}-assess-partial-*.json (current epoch).
Stdout: path of written assess.json. Exit 0 ok; 1 usage/IO; 2 no partials.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def _summary(findings: list[dict[str, Any]]) -> dict[str, int]:
    auto = sum(1 for f in findings if f.get("auto_fixable") is True)
    clarify = sum(1 for f in findings if f.get("disposition") == "clarify")
    escalated = sum(1 for f in findings if f.get("disposition") == "escalate_human")
    return {
        "total": len(findings),
        "auto_fixable": auto,
        "clarify": clarify,
        "escalated": escalated,
        "remaining_fix": auto,
    }


def _load_partial(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return [x for x in raw if isinstance(x, dict)]
    if isinstance(raw, dict):
        findings = raw.get("findings")
        if isinstance(findings, list):
            return [x for x in findings if isinstance(x, dict)]
    raise ValueError(f"unrecognized partial shape: {path}")


def merge(refactor_dir: Path, epoch: int, scope_files: list[str]) -> Path:
    epochs = refactor_dir / "epochs"
    pad = f"{epoch:03d}"
    pattern = f"epoch-{pad}-assess-partial-*.json"
    paths = sorted(epochs.glob(pattern))
    if not paths:
        raise FileNotFoundError(f"no partials matching {pattern}")

    by_fp: dict[str, dict[str, Any]] = {}
    for path in paths:
        for finding in _load_partial(path):
            fp = finding.get("fingerprint")
            if not isinstance(fp, str) or not fp:
                continue
            by_fp[fp] = finding
    findings = sorted(by_fp.values(), key=lambda f: str(f.get("fingerprint", "")))

    assess = {
        "epoch": epoch,
        "scope_files": scope_files,
        "phases": [1, 2, 3, 4, 5, 6, 7, 8],
        "findings": findings,
        "summary": _summary(findings),
        "assess_pass": "complete",
    }
    out = epochs / f"epoch-{pad}-assess.json"
    out.write_text(json.dumps(assess, indent=2) + "\n", encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refactor-dir", type=Path, required=True)
    parser.add_argument("--epoch", type=int, required=True)
    parser.add_argument("--scope-file", action="append", default=[])
    parser.add_argument("--scope-json", type=Path, default=None)
    args = parser.parse_args(argv)

    scope_files = list(args.scope_file)
    if args.scope_json is not None:
        data = json.loads(args.scope_json.read_text(encoding="utf-8"))
        expanded = data.get("expanded_files") or data.get("initial_files") or []
        if isinstance(expanded, list):
            scope_files.extend(str(x) for x in expanded)
    if not scope_files and (args.refactor_dir / "scope.json").is_file():
        data = json.loads(
            (args.refactor_dir / "scope.json").read_text(encoding="utf-8")
        )
        expanded = data.get("expanded_files") or data.get("initial_files") or []
        if isinstance(expanded, list):
            scope_files.extend(str(x) for x in expanded)

    try:
        out = merge(args.refactor_dir, args.epoch, scope_files)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
