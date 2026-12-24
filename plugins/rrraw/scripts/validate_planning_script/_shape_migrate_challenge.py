"""Split legacy single challenge-report.md into per-doc challenge reports."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from .constants import DOC_STEMS, FRONTMATTER_RE
from .models import Issue
from .workspace import challenge_doc_stem, challenge_report_path

CHALLENGE_REPORT_NAME = "challenge-report.md"
FINDING_HEADING_BASE_RE = re.compile(r"^##\s+(bs-\d+)(?:\s+(.*))?$", re.IGNORECASE)
FINDING_HEADING_DOC_RE = re.compile(r"^[—-]\s*([^\s(]+)")
FINDING_HEADING_SEVERITY_RE = re.compile(r"\(([^)]+)\)\s*$")
FINDING_FIELD_RE = re.compile(r"^-\s+\*\*([^*]+):\*\*\s*([^\n]*)$")


def _parse_finding_heading(
    line: str,
) -> tuple[str, str | None, str | None] | None:
    base = FINDING_HEADING_BASE_RE.match(line)
    if not base:
        return None
    finding_id = base.group(1)
    remainder = (base.group(2) or "").strip()
    heading_doc: str | None = None
    severity: str | None = None
    if remainder:
        doc_match = FINDING_HEADING_DOC_RE.match(remainder)
        if doc_match:
            heading_doc = doc_match.group(1)
            remainder = remainder[doc_match.end() :].strip()
        severity_match = FINDING_HEADING_SEVERITY_RE.search(remainder)
        if severity_match:
            severity = severity_match.group(1)
    return finding_id, heading_doc, severity


def _finding_doc_stem(fields: dict[str, str], heading_doc: str | None) -> str | None:
    for key in ("doc", "target_doc", "doc_ref"):
        stem = challenge_doc_stem(fields.get(key))
        if stem is not None:
            return stem
    return challenge_doc_stem(heading_doc)


def _render_per_doc_challenge_report(
    stem: str,
    findings: list[tuple[str, list[str], dict[str, str]]],
    shared_front: dict[str, str],
) -> str:
    front = dict(shared_front)
    front["doc"] = stem
    dumped = yaml.safe_dump(front, sort_keys=False, allow_unicode=True).rstrip()
    out = ["---", dumped, "---", "", f"# Challenge: {stem}", ""]
    for finding_id, body_lines, fields in findings:
        severity = fields.get("severity", "").strip()
        title = fields.get("finding") or finding_id
        heading = f"## {finding_id}"
        if severity:
            heading += f" ({severity})"
        out.append(heading)
        out.append("")
        if title and title != finding_id:
            out.append(title)
            out.append("")
        for line in body_lines:
            out.append(line)
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def _load_challenge_shared_front(text: str) -> tuple[dict[str, str], str]:
    shared_front: dict[str, str] = {}
    body = text
    match = FRONTMATTER_RE.match(text)
    if match:
        loaded = yaml.safe_load(match.group(1))
        if isinstance(loaded, dict):
            shared_front = {
                key: str(value) for key, value in loaded.items() if key != "doc"
            }
        body = text[match.end() :]
    return shared_front, body


def _flush_challenge_finding(
    grouped: dict[str, list[tuple[str, list[str], dict[str, str]]]],
    finding_id: str | None,
    heading_doc: str | None,
    body_lines: list[str],
    fields: dict[str, str],
) -> None:
    if finding_id is None:
        return
    stem = _finding_doc_stem(fields, heading_doc) or "prd"
    grouped.setdefault(stem, []).append((finding_id, list(body_lines), dict(fields)))


def _record_finding_line(
    line: str, current_body: list[str], current_fields: dict[str, str]
) -> None:
    field_match = FINDING_FIELD_RE.match(line.strip())
    if field_match:
        current_fields[field_match.group(1).strip().lower()] = field_match.group(
            2
        ).strip()
    current_body.append(line)


def _collect_challenge_findings(
    body: str,
) -> dict[str, list[tuple[str, list[str], dict[str, str]]]]:
    grouped: dict[str, list[tuple[str, list[str], dict[str, str]]]] = {
        stem: [] for stem in DOC_STEMS
    }
    current_id: str | None = None
    current_heading_doc: str | None = None
    current_body: list[str] = []
    current_fields: dict[str, str] = {}

    for raw_line in body.splitlines():
        line = raw_line.rstrip()
        parsed = _parse_finding_heading(line)
        if parsed is not None:
            _flush_challenge_finding(
                grouped, current_id, current_heading_doc, current_body, current_fields
            )
            current_id, current_heading_doc, severity = parsed
            current_body = []
            current_fields = {"severity": severity} if severity else {}
            continue
        if current_id is not None:
            _record_finding_line(line, current_body, current_fields)
    _flush_challenge_finding(
        grouped, current_id, current_heading_doc, current_body, current_fields
    )
    return grouped


def _write_split_challenge_reports(
    planning_dir: Path,
    grouped: dict[str, list[tuple[str, list[str], dict[str, str]]]],
    shared_front: dict[str, str],
    report_path: Path,
) -> list[Issue]:
    targets = {
        stem: challenge_report_path(planning_dir, stem)
        for stem, findings in grouped.items()
        if findings and stem in DOC_STEMS
    }
    taken = sorted(path.name for path in targets.values() if path.exists())
    if taken:
        return [
            Issue.warn(
                "MIGRATE_CHALLENGE_COLLISION",
                f"{', '.join(taken)} already exist(s); left {CHALLENGE_REPORT_NAME} "
                "in place",
            )
        ]
    written = 0
    for stem, target in targets.items():
        findings = grouped[stem]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            _render_per_doc_challenge_report(stem, findings, shared_front),
            encoding="utf-8",
        )
        written += 1
    if not written:
        return []
    report_path.unlink()
    return [
        Issue.warn(
            "MIGRATE_CHALLENGE_REPORT",
            f"split {CHALLENGE_REPORT_NAME} into {written} per-doc "
            f"{{stem}}.challenge.report.md file(s)",
        )
    ]


def split_challenge_report(planning_dir: Path) -> list[Issue]:
    report_path = planning_dir / CHALLENGE_REPORT_NAME
    if not report_path.is_file():
        return []
    text = report_path.read_text(encoding="utf-8")
    shared_front, body = _load_challenge_shared_front(text)
    grouped = _collect_challenge_findings(body)
    return _write_split_challenge_reports(
        planning_dir, grouped, shared_front, report_path
    )
