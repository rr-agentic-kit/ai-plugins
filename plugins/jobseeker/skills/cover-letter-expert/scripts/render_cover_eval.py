#!/usr/bin/env python3
"""Render cover-letter evaluate reports from lean JSON.

Agent emits lean JSON per refs/templates/reports/cover-eval.schema.json;
this script validates required fields and prints the stable markdown report.
Does not invent judgment scores — only formats caller-supplied rows.

Usage (from skill root):

  python3 scripts/render_cover_eval.py --in lean.json --out report.md
  python3 scripts/render_cover_eval.py --in - --out report.md < lean.json

Stdout: one line `wrote <path>` on success. Exit 0 on success; exit 2 on
validation / I/O / JSON errors (stderr `path: message` lines for the LLM).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REQUIRED_TOP = (
    "kind",
    "verdict",
    "static",
    "judgment",
    "weakest_sentence",
    "interview_probes",
)
VERDICTS = {"PASS", "FAIL", "DRAFT-ONLY"}
STATIC_VERDICTS = {"PASS", "FAIL", "SKIPPED"}


def _err(path: str, message: str) -> None:
    print(f"{path}: {message}", file=sys.stderr)


def _load(path: Path | None) -> dict[str, Any]:
    if path is None or str(path) == "-":
        raw = sys.stdin.read()
    else:
        raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("payload must be a JSON object")
    return data


def _validate_static(static: Any) -> list[tuple[str, str]]:
    errors: list[tuple[str, str]] = []
    if not isinstance(static, dict):
        errors.append(("$.static", "must be an object"))
    else:
        if "verdict" not in static or static["verdict"] not in STATIC_VERDICTS:
            errors.append(
                ("$.static.verdict", f"must be one of {sorted(STATIC_VERDICTS)}")
            )
        if not isinstance(static.get("summary"), str) or not static["summary"].strip():
            errors.append(("$.static.summary", "must be a non-empty string"))
        failing = static.get("failing_ids", [])
        if failing is not None and (
            not isinstance(failing, list)
            or not all(isinstance(x, str) for x in failing)
        ):
            errors.append(("$.static.failing_ids", "must be an array of strings"))
    return errors


def _validate_judgment(judgment: Any) -> list[tuple[str, str]]:
    errors: list[tuple[str, str]] = []
    if not isinstance(judgment, list) or len(judgment) < 7:
        errors.append(("$.judgment", "must be an array with at least 7 rows"))
    else:
        for i, row in enumerate(judgment):
            base = f"$.judgment[{i}]"
            if not isinstance(row, dict):
                errors.append((base, "must be an object"))
                continue
            if not isinstance(row.get("id"), str) or not row["id"]:
                errors.append((f"{base}.id", "must be a non-empty string"))
            score = row.get("score")
            if (
                not isinstance(score, int)
                or isinstance(score, bool)
                or score not in (0, 1, 2)
            ):
                errors.append((f"{base}.score", "must be integer 0, 1, or 2"))
            if not isinstance(row.get("evidence"), str) or not row["evidence"].strip():
                errors.append((f"{base}.evidence", "must be a non-empty string"))
    return errors


def _validate(data: dict[str, Any]) -> list[tuple[str, str]]:
    errors: list[tuple[str, str]] = []
    for key in REQUIRED_TOP:
        if key not in data:
            errors.append((f"$.{key}", "required property missing"))

    if data.get("kind") != "cover-eval":
        errors.append(("$.kind", "must be 'cover-eval'"))

    if data.get("verdict") not in VERDICTS:
        errors.append(("$.verdict", f"must be one of {sorted(VERDICTS)}"))

    errors.extend(_validate_static(data.get("static")))
    errors.extend(_validate_judgment(data.get("judgment")))

    if (
        not isinstance(data.get("weakest_sentence"), str)
        or not data["weakest_sentence"].strip()
    ):
        errors.append(("$.weakest_sentence", "must be a non-empty string"))

    probes = data.get("interview_probes")
    if not isinstance(probes, list) or len(probes) < 1:
        errors.append(("$.interview_probes", "must be a non-empty array of strings"))
    elif not all(isinstance(p, str) and p.strip() for p in probes):
        errors.append(("$.interview_probes", "each item must be a non-empty string"))

    return errors


def _render(data: dict[str, Any]) -> str:
    static = data["static"]
    failing = static.get("failing_ids") or []
    fail_suffix = f" (failing: {', '.join(failing)})" if failing else ""
    judgment_lines = [
        f"- `{row['id']}`: {row['score']} — {row['evidence'].strip()}"
        for row in data["judgment"]
    ]
    probes = "\n".join(f"- {p.strip()}" for p in data["interview_probes"])
    return "\n".join(
        [
            f"Verdict: {data['verdict']}",
            f"Static: {static['verdict']} — {static['summary'].strip()}{fail_suffix}",
            "Judgment:",
            *judgment_lines,
            f"Weakest sentence: {data['weakest_sentence'].strip()}",
            "Interview probes:",
            probes,
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--in",
        dest="infile",
        type=Path,
        default=None,
        help="Lean JSON path (default: stdin; use - for stdin)",
    )
    parser.add_argument(
        "--out",
        dest="outfile",
        type=Path,
        required=True,
        help="Markdown output path",
    )
    args = parser.parse_args(argv)

    try:
        data = _load(args.infile)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"render_cover_eval error: {exc}", file=sys.stderr)
        return 2

    errors = _validate(data)
    if errors:
        print("render_cover_eval validation error:", file=sys.stderr)
        for path, message in errors:
            _err(path, message)
        return 2

    body = _render(data)
    try:
        args.outfile.parent.mkdir(parents=True, exist_ok=True)
        args.outfile.write_text(body, encoding="utf-8")
    except OSError as exc:
        print(f"render_cover_eval error: {exc}", file=sys.stderr)
        return 2

    print(f"wrote {args.outfile}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
