#!/usr/bin/env python3
"""Normalize Checkstyle / Biome / Spotless / change-context output into finding JSON.

  python3 tool_seed.py checkstyle --xml <path> [--repo-root PATH]
  python3 tool_seed.py biome --json <path> [--repo-root PATH]
  python3 tool_seed.py spotless --text <path> [--repo-root PATH]
  python3 tool_seed.py crg --json <change_context dead-code|hotspots output> [--repo-root PATH]

Stdout: JSON array of findings (artifacts.md finding shape).
Exit 0 on success; 1 on usage/parse error; 2 on empty/unsupported input shape.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Rule → (phase, type). Keep aligned with refs/packs/tools.md.
CHECKSTYLE_MAP: dict[str, tuple[int, str]] = {
    "MagicNumber": (1, "magic_number"),
    "AvoidLiteralsInIfCondition": (1, "magic_number"),
    "SimplifyBooleanExpression": (1, "nesting"),
    "SimplifyBooleanReturn": (1, "nesting"),
    "MethodLength": (2, "god_method"),
    "ClassDataAbstractionCoupling": (3, "god_class"),
    "ClassFanOutComplexity": (3, "god_class"),
    "HiddenField": (5, "dry"),
    "ParameterAssignment": (5, "dry"),
    "UnusedImports": (7, "dead_code"),
    "UnusedLocalVariable": (7, "dead_code"),
    "ConstantName": (7, "naming"),
    "LocalVariableName": (7, "naming"),
    "MethodName": (7, "naming"),
}

BIOME_MAP: dict[str, tuple[int, str]] = {
    "lint/style/noMagicNumbers": (1, "magic_number"),
    "lint/complexity/useSimplifiedLogicExpression": (1, "nesting"),
    "lint/complexity/noExcessiveCognitiveComplexity": (2, "god_method"),
    "lint/correctness/noDuplicateParameters": (5, "dry"),
    "lint/correctness/noUnusedImports": (7, "dead_code"),
    "lint/correctness/noUnusedVariables": (7, "dead_code"),
    "lint/style/useNamingConvention": (7, "naming"),
    "noMagicNumbers": (1, "magic_number"),
    "useSimplifiedLogicExpression": (1, "nesting"),
    "noExcessiveCognitiveComplexity": (2, "god_method"),
    "noDuplicateParameters": (5, "dry"),
    "noUnusedImports": (7, "dead_code"),
    "noUnusedVariables": (7, "dead_code"),
    "useNamingConvention": (7, "naming"),
}

# change_context.py hotspots: Class below this size is not a god_class seed.
GOD_CLASS_MIN_LINES = 300

TYPE_DEFAULT_FIX = frozenset(
    {
        "magic_number",
        "nesting",
        "god_method",
        "god_class",
        "dry",
        "dead_code",
        "naming",
        "format",
    }
)


def _rel(path: str, repo_root: Path | None) -> str:
    p = Path(path)
    if repo_root is not None:
        try:
            return str(p.resolve().relative_to(repo_root.resolve()))
        except ValueError:
            pass
    return str(p).lstrip("./")


def _rule_tail(source: str) -> str:
    # Checkstyle source often ends with .MagicNumberCheck → MagicNumber
    tail = source.rsplit(".", 1)[-1] if source else "unknown"
    if tail.endswith("Check") and len(tail) > len("Check"):
        return tail[: -len("Check")]
    return tail


def _finding(
    *,
    phase: int,
    ftype: str,
    file: str,
    line: int,
    description: str,
    disposition: str = "fix",
) -> dict[str, object]:
    auto = disposition == "fix"
    return {
        "fingerprint": f"{phase}:{file}:{line}:{ftype}",
        "file": file,
        "line": line,
        "phase": phase,
        "type": ftype,
        "description": description,
        "disposition": disposition,
        "auto_fixable": auto,
    }


def parse_checkstyle(xml_path: Path, repo_root: Path | None) -> list[dict[str, object]]:
    root = ET.parse(xml_path).getroot()
    out: list[dict[str, object]] = []
    for file_el in root.iter("file"):
        file_path = _rel(file_el.attrib.get("name", ""), repo_root)
        for err in file_el.iter("error"):
            source = err.attrib.get("source", "")
            rule = _rule_tail(source)
            phase, ftype = CHECKSTYLE_MAP.get(rule, (7, "naming"))
            line = int(err.attrib.get("line") or 0)
            msg = err.attrib.get("message") or rule
            out.append(
                _finding(
                    phase=phase,
                    ftype=ftype,
                    file=file_path,
                    line=line,
                    description=msg,
                )
            )
    return out


def parse_biome(json_path: Path, repo_root: Path | None) -> list[dict[str, object]]:
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    diagnostics = raw.get("diagnostics") if isinstance(raw, dict) else raw
    if not isinstance(diagnostics, list):
        raise ValueError("biome JSON missing diagnostics array")
    out: list[dict[str, object]] = []
    for diag in diagnostics:
        if not isinstance(diag, dict):
            continue
        rule = str(diag.get("category") or diag.get("rule") or diag.get("ruleId") or "")
        phase, ftype = BIOME_MAP.get(rule, (7, "naming"))
        loc = diag.get("location") or diag.get("span") or {}
        path = ""
        line = 0
        if isinstance(loc, dict):
            path = str(loc.get("path") or loc.get("filename") or "")
            start = loc.get("span") or loc.get("start") or {}
            if isinstance(start, dict):
                # Biome may nest start under span, or put line on location directly
                nested = (
                    start.get("start")
                    if isinstance(start.get("start"), dict)
                    else start
                )
                line = int(
                    nested.get("line")
                    or nested.get("lineIndex")
                    or loc.get("line")
                    or 0
                )
            elif loc.get("line") is not None:
                line = int(loc.get("line") or 0)
        path = _rel(path or str(diag.get("file") or ""), repo_root)
        msg = str(diag.get("message") or diag.get("description") or rule)
        out.append(
            _finding(phase=phase, ftype=ftype, file=path, line=line, description=msg)
        )
    return out


_SPOTLESS_FILE = re.compile(
    r"(?:Spotless|Formatting)\s+(?:of|check)\s+[\"']?([^\s\"']+)"
)


def parse_spotless(text_path: Path, repo_root: Path | None) -> list[dict[str, object]]:
    text = text_path.read_text(encoding="utf-8", errors="replace")
    out: list[dict[str, object]] = []
    for match in _SPOTLESS_FILE.finditer(text):
        file_path = _rel(match.group(1), repo_root)
        out.append(
            _finding(
                phase=7,
                ftype="format",
                file=file_path,
                line=0,
                description="Spotless format violation",
            )
        )
    if not out and text.strip():
        # Fallback: one file-level polish finding when output is non-empty but unparsed
        out.append(
            _finding(
                phase=7,
                ftype="format",
                file=".",
                line=0,
                description="Spotless reported format violations (unparsed detail)",
            )
        )
    return out


def _crg_findings(payload: object) -> list[dict[str, object]]:
    if isinstance(payload, dict) and "result" in payload:
        if not payload.get("ok", True):
            raise ValueError("change-context envelope is not ok")
        payload = payload["result"]
    if not isinstance(payload, dict) or not isinstance(payload.get("findings"), list):
        raise ValueError("expected change-context dead-code/hotspots result")
    return [row for row in payload["findings"] if isinstance(row, dict)]


def _as_int(value: object) -> int:
    return value if isinstance(value, int) else 0


def _dead_code_disposition(name: str) -> str:
    """Private symbols: fix (verify catches dynamic use). Others: uncertain liveness."""
    private = name.startswith("_") and not name.startswith("__")
    return "fix" if private else "escalate_human"


def parse_crg(json_path: Path, repo_root: Path | None) -> list[dict[str, object]]:
    rows = _crg_findings(json.loads(json_path.read_text(encoding="utf-8")))
    out: list[dict[str, object]] = []
    for row in rows:
        file = _rel(str(row.get("file") or "."), repo_root)
        line = _as_int(row.get("line_start"))
        name = str(row.get("name") or "?")
        kind = row.get("kind")
        size = row.get("line_count")
        if size is None:
            out.append(
                _finding(
                    phase=7,
                    ftype="dead_code",
                    file=file,
                    line=line,
                    description=f"graph: {kind} `{name}` has no callers or test references",
                    disposition=_dead_code_disposition(name),
                )
            )
        elif kind == "Function":
            out.append(
                _finding(
                    phase=2,
                    ftype="god_method",
                    file=file,
                    line=line,
                    description=f"graph: function `{name}` spans {size} lines",
                )
            )
        elif kind == "Class" and _as_int(size) >= GOD_CLASS_MIN_LINES:
            out.append(
                _finding(
                    phase=3,
                    ftype="god_class",
                    file=file,
                    line=line,
                    description=f"graph: class `{name}` spans {size} lines",
                )
            )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=None)
    sub = parser.add_subparsers(dest="tool", required=True)

    p_cs = sub.add_parser("checkstyle")
    p_cs.add_argument("--xml", type=Path, required=True)

    p_biome = sub.add_parser("biome")
    p_biome.add_argument("--json", type=Path, required=True)

    p_sp = sub.add_parser("spotless")
    p_sp.add_argument("--text", type=Path, required=True)

    p_crg = sub.add_parser("crg")
    p_crg.add_argument("--json", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.tool == "checkstyle":
            findings = parse_checkstyle(args.xml, args.repo_root)
        elif args.tool == "biome":
            findings = parse_biome(args.json, args.repo_root)
        elif args.tool == "crg":
            findings = parse_crg(args.json, args.repo_root)
        else:
            findings = parse_spotless(args.text, args.repo_root)
    except (OSError, ET.ParseError, json.JSONDecodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(findings, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
