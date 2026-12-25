#!/usr/bin/env python3
"""Render s-tester md report from lean JSON (schema-validated when jsonschema present).

  python3 skills/s-tester/scripts/render_tester_report.py --in findings.json --out report.md

Agents Read refs/templates/reports/tester-report.schema.json only; do not Read *.md.j2
or invent findings-table scaffolding / status-merge IDs by hand.

Stdout: wrote <path>
Exit 0 success; 2 = validation/JSON/I/O — fix lean JSON; do not Write full md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_SKILL_ROOT = Path(__file__).resolve().parent.parent
_SCHEMA = _SKILL_ROOT / "refs" / "templates" / "reports" / "tester-report.schema.json"
_TEMPLATE = _SKILL_ROOT / "refs" / "templates" / "reports" / "tester-report.md.j2"


def _load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("payload must be a JSON object")
    return data


def _validate(data: dict[str, Any]) -> None:
    schema = json.loads(_SCHEMA.read_text(encoding="utf-8"))
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        required = schema.get("required", [])
        missing = [k for k in required if k not in data]
        if missing:
            for key in missing:
                print(f"$.{key}: required property missing", file=sys.stderr)
            raise SystemExit(2) from None
        return

    errors = sorted(
        Draft202012Validator(schema).iter_errors(data),
        key=lambda e: list(e.absolute_path),
    )
    if not errors:
        return
    print("render_tester_report validation error:", file=sys.stderr)
    for err in errors:
        parts = [str(p) for p in err.absolute_path]
        path = "$" if not parts else "$." + ".".join(parts)
        print(f"{path}: {err.message}", file=sys.stderr)
    raise SystemExit(2) from None


def _render_residuals_section(residuals: list[dict[str, Any]]) -> list[str]:
    if not residuals:
        return []
    lines = [
        "",
        "## Residuals",
        "",
        "| ID | Path | Kind | Severity | Status | Evidence |",
        "|----|------|------|----------|--------|----------|",
    ]
    for r in residuals:
        lines.append(
            f"| {r.get('id', '')} | {r.get('path', '')} | {r.get('kind', '')} | "
            f"{r.get('severity', '')} | {r.get('status', 'flagged')} | "
            f"{r.get('evidence', '')} |"
        )
    return lines


def _render_stdlib(data: dict[str, Any]) -> str:
    epoch = data.get("epoch")
    epoch_s = f"{epoch}/{data.get('max_epochs') or '?'}" if epoch is not None else "—"
    lines = [
        "# rr-test Report",
        "",
        f"**Action:** {data['action']} | **Scope:** {data['scope']} | "
        f"**Verdict:** {data.get('verdict') or '—'} | **Epoch:** {epoch_s}",
        f"**Status:** {data['final_status']} | **Residuals:** {data.get('residual_count', 0)}",
        "",
    ]
    if data.get("summary"):
        lines.extend([str(data["summary"]), ""])
    lines.extend(
        [
            "## Findings",
            "",
            "| ID | Path | Kind | Severity | Status | Evidence | Action |",
            "|----|------|------|----------|--------|----------|--------|",
        ]
    )
    for f in data.get("findings") or []:
        lines.append(
            f"| {f.get('id', '')} | {f.get('path', '')} | {f.get('kind', '')} | "
            f"{f.get('severity', '')} | {f.get('status', '')} | "
            f"{f.get('evidence', '')} | {f.get('action', '')} |"
        )
    lines.extend(_render_residuals_section(data.get("residuals") or []))
    return "\n".join(lines) + "\n"


def _render(data: dict[str, Any]) -> str:
    try:
        from jinja2 import BaseLoader, Environment, select_autoescape
    except ImportError:
        return _render_stdlib(data)

    env = Environment(
        loader=BaseLoader(),
        autoescape=select_autoescape(enabled_extensions=()),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.from_string(_TEMPLATE.read_text(encoding="utf-8"))
    return template.render(**data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="inp", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        data = _load_json(args.inp)
        _validate(data)
        text = _render(data)
        # smashed-table guard
        lines = text.splitlines()
        for i, line in enumerate(lines[:-1]):
            if line.startswith("|") and lines[i + 1].startswith("||"):
                print("smashed markdown table detected", file=sys.stderr)
                raise SystemExit(2)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    except SystemExit:
        raise
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
