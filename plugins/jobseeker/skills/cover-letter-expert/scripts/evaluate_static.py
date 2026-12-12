#!/usr/bin/env python3
"""Static checks for cover letters. Emits JSON on stdout; exit 0 PASS, 1 FAIL, 2 usage."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BANNED = SKILL_ROOT / "refs/reference/banned-phrases.md"

FULL_WORD_MIN = 150
FULL_WORD_MAX = 300
SHORT_WORD_MIN = 40
SHORT_WORD_MAX = 100


@dataclass
class CheckResult:
    id: str
    severity: str
    status: str
    detail: str


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w']+\b", text))


def load_banned_phrases(path: Path) -> list[str]:
    if not path.is_file():
        return []
    phrases: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("|"):
            continue
        if line.startswith("- "):
            phrase = line[2:].strip()
            if phrase:
                phrases.append(phrase)
    return phrases


def read_letter_arg(letter: str) -> str:
    if letter == "-":
        return sys.stdin.read()
    path = Path(letter)
    if not path.is_file():
        raise FileNotFoundError(f"letter file not found: {letter}")
    return path.read_text(encoding="utf-8")


def check_word_count(text: str, channel: str) -> CheckResult:
    count = word_count(text)
    if channel == "short":
        lo, hi = SHORT_WORD_MIN, SHORT_WORD_MAX
        band = f"{lo}-{hi}"
    else:
        lo, hi = FULL_WORD_MIN, FULL_WORD_MAX
        band = f"{lo}-{hi}"
    ok = lo <= count <= hi
    return CheckResult(
        id="static.word_count",
        severity="major",
        status="PASS" if ok else "FAIL",
        detail=f"words={count} (expected {band} for channel={channel})",
    )


def check_banned(text: str, phrases: list[str]) -> CheckResult:
    lowered = text.lower()
    hits: list[str] = []
    for phrase in phrases:
        if phrase.lower() in lowered:
            hits.append(phrase)
    if hits:
        preview = "; ".join(hits[:5])
        if len(hits) > 5:
            preview += f"; +{len(hits) - 5} more"
        return CheckResult(
            id="static.banned_phrase",
            severity="major",
            status="FAIL",
            detail=f"hits: {preview}",
        )
    return CheckResult(
        id="static.banned_phrase",
        severity="major",
        status="PASS",
        detail="no banned phrases",
    )


def check_markdown_structure(text: str) -> CheckResult:
    issues: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            issues.append("markdown heading")
            break
    bullet_pattern = re.compile(r"^\s*([-*•]|\d+\.)\s+\S")
    for line in text.splitlines():
        if bullet_pattern.match(line):
            issues.append("bullet list")
            break
    if issues:
        return CheckResult(
            id="static.markdown_structure",
            severity="minor",
            status="FAIL",
            detail="found " + ", ".join(sorted(set(issues))),
        )
    return CheckResult(
        id="static.markdown_structure",
        severity="minor",
        status="PASS",
        detail="prose paragraphs only",
    )


def check_paragraph_count(text: str, channel: str) -> CheckResult:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    count = len(paragraphs)
    if channel == "short":
        ok = 1 <= count <= 3
        expected = "1-3"
    else:
        ok = 3 <= count <= 6
        expected = "3-6"
    return CheckResult(
        id="static.paragraph_count",
        severity="minor",
        status="PASS" if ok else "FAIL",
        detail=f"paragraphs={count} (expected {expected} for channel={channel})",
    )


def token_present(text: str, token: str | None, check_id: str) -> CheckResult | None:
    if not token:
        return None
    norm = token.strip()
    if not norm:
        return None
    found = norm.lower() in text.lower()
    return CheckResult(
        id=check_id,
        severity="major",
        status="PASS" if found else "FAIL",
        detail=f"token={norm!r} {'found' if found else 'missing'}",
    )


def run_checks(
    text: str,
    *,
    channel: str,
    banned_path: Path,
    company: str | None,
    role: str | None,
) -> list[CheckResult]:
    checks: list[CheckResult] = []
    checks.append(check_word_count(text, channel))
    checks.append(check_banned(text, load_banned_phrases(banned_path)))
    checks.append(check_markdown_structure(text))
    checks.append(check_paragraph_count(text, channel))

    if company:
        c = token_present(text, company, "static.company_token")
        if c:
            checks.append(c)
    if role:
        r = token_present(text, role, "static.role_token")
        if r:
            checks.append(r)

    return checks


def verdict_from(checks: list[CheckResult]) -> str:
    for check in checks:
        if check.status == "FAIL" and check.severity in ("critical", "major"):
            return "FAIL"
    for check in checks:
        if check.status == "FAIL":
            return "FAIL"
    return "PASS"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cover letter static evaluation")
    parser.add_argument(
        "--letter",
        required=True,
        help="Path to letter file, or - for stdin",
    )
    parser.add_argument(
        "--jd", help="Optional JD file for context (not auto-parsed yet)"
    )
    parser.add_argument("--company", help="Company name token expected in letter")
    parser.add_argument("--role", help="Role title token expected in letter")
    parser.add_argument(
        "--channel",
        choices=("full", "short"),
        default="full",
        help="Length band (default: full)",
    )
    parser.add_argument(
        "--banned-phrases",
        type=Path,
        default=DEFAULT_BANNED,
        help="Path to banned-phrases markdown list",
    )
    parser.add_argument(
        "--lean",
        action="store_true",
        help="Print only the lean report static object (verdict, failing_ids, summary)",
    )
    args = parser.parse_args(argv)

    try:
        letter_text = read_letter_arg(args.letter)
    except FileNotFoundError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stdout)
        return 2

    if args.jd:
        jd_path = Path(args.jd)
        if not jd_path.is_file():
            print(
                json.dumps({"error": f"jd file not found: {args.jd}"}), file=sys.stdout
            )
            return 2

    checks = run_checks(
        letter_text,
        channel=args.channel,
        banned_path=args.banned_phrases,
        company=args.company,
        role=args.role,
    )
    verdict = verdict_from(checks)
    payload: dict = {
        "checks": [asdict(c) for c in checks],
        "verdict": verdict,
    }
    if args.lean:
        failing = [c.id for c in checks if c.status == "FAIL"]
        payload = {
            "verdict": verdict,
            "failing_ids": failing,
            "summary": (
                f"{len(checks)} static checks passed"
                if not failing
                else f"{len(failing)} of {len(checks)} static checks failed: "
                + ", ".join(failing)
            ),
        }
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
