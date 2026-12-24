#!/usr/bin/env python3
"""Render s-review report.md from lean JSON (schema-validated when jsonschema present).

Usage (cwd = skill folder or pass absolute paths):

  python3 scripts/render_review_report.py --in findings.json --out report.md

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
_SCHEMA = _SKILL_ROOT / "refs" / "templates" / "reports" / "review-report.schema.json"
_TEMPLATE = _SKILL_ROOT / "refs" / "templates" / "reports" / "review-report.md.j2"


def _load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("payload must be a JSON object")
    return data


def _soft_problems(schema: dict[str, Any], data: dict[str, Any]) -> list[str]:
    """Check keys and lanes only, for installs without jsonschema."""
    problems = [
        f"$.{key}: required property missing"
        for key in schema["required"]
        if key not in data
    ]
    lanes = data.get("lanes", {})
    if not isinstance(lanes, dict):
        return [*problems, "$.lanes: must be an object"]
    if "lanes" in data:
        problems += [
            f"$.lanes.{key}: required property missing"
            for key in schema["properties"]["lanes"]["required"]
            if key not in lanes
        ]
    problems += [
        f"$.lanes.{key}: must be a string"
        for key, text in lanes.items()
        if not isinstance(text, str)
    ]
    return problems


def _validate(data: dict[str, Any]) -> None:
    schema = json.loads(_SCHEMA.read_text(encoding="utf-8"))
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        problems = _soft_problems(schema, data)
        for problem in problems:
            print(problem, file=sys.stderr)
        if problems:
            raise SystemExit(2) from None
        return

    errors = sorted(
        Draft202012Validator(schema).iter_errors(data),
        key=lambda e: list(e.absolute_path),
    )
    if not errors:
        return
    print("render_review_report validation error:", file=sys.stderr)
    for err in errors:
        parts = [str(p) for p in err.absolute_path]
        path = "$" if not parts else "$." + ".".join(parts)
        print(f"{path}: {err.message}", file=sys.stderr)
    raise SystemExit(2) from None


def _render_stdlib(data: dict[str, Any]) -> str:
    """Same shape as review-report.md.j2, for installs without jinja2."""
    epoch = data.get("epoch")
    epoch_line = (
        f"- **Epoch:** {epoch} of {data.get('max_epochs') or '?'}\n"
        if epoch is not None
        else ""
    )
    scratch = data.get("scratch")
    scratch_line = f"- **Scratch:** `{scratch}`\n" if scratch else ""
    fix = data.get("fix_plan")
    fix_block = f"\n## Fix plan\n{fix}\n" if fix else ""
    lanes = data["lanes"]
    ux = lanes.get("ux")
    ux_block = f"\n## UX\n{ux}\n" if ux else ""
    return (
        "# Review report\n\n"
        f"- **Scope:** {data['scope']}\n"
        f"- **Mode:** {data['mode']}\n"
        f"- **Run id:** {data['run_id']}\n"
        f"{epoch_line}"
        f"- **Brief path:** {data.get('brief_path') or 'REVIEW_DIR/brief.md'}\n"
        f"- **Goal source:** {data.get('goal_source') or 'unresolved'}\n"
        f"- **Review decision:** {data['decision']}\n"
        f"{scratch_line}\n"
        f"## Code\n{lanes['code']}\n\n"
        f"## Test\n{lanes['test']}\n\n"
        f"## Security\n{lanes['security']}\n"
        f"{ux_block}"
        f"{fix_block}"
    )


def _render(data: dict[str, Any]) -> str:
    try:
        from jinja2 import BaseLoader, Environment, select_autoescape
    except ImportError:
        return _render_stdlib(data)

    env = Environment(
        loader=BaseLoader(),
        autoescape=select_autoescape(enabled_extensions=()),
        keep_trailing_newline=True,
    )
    tmpl = env.from_string(_TEMPLATE.read_text(encoding="utf-8"))
    return tmpl.render(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render lean review report")
    parser.add_argument("--in", dest="inp", required=True, help="Lean JSON path")
    parser.add_argument("--out", required=True, help="Markdown output path")
    args = parser.parse_args(argv)
    inp = Path(args.inp)
    out = Path(args.out)
    try:
        data = _load_json(inp)
        _validate(data)
        body = _render(data)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body, encoding="utf-8")
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 2
        return code
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
