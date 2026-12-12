"""Tests for cover-letter-expert evaluate_static.py."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILL_ROOT = REPO_ROOT / "plugins/jobseeker/skills/cover-letter-expert"
SCRIPT = SKILL_ROOT / "scripts/evaluate_static.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def run_evaluate(*args: str) -> tuple[int, dict]:
    cmd = [sys.executable, str(SCRIPT), *args]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
        cwd=SKILL_ROOT,
    )
    if result.returncode == 2:
        raise RuntimeError(result.stderr or result.stdout)
    payload = json.loads(result.stdout)
    return result.returncode, payload


class TestEvaluateStatic(unittest.TestCase):
    def test_good_letter_passes(self) -> None:
        letter = FIXTURES / "cover_letter_good.txt"
        code, payload = run_evaluate(
            "--letter",
            str(letter),
            "--company",
            "Acme",
            "--role",
            "Staff Engineer",
            "--channel",
            "full",
        )
        self.assertEqual(payload["verdict"], "PASS")
        self.assertEqual(code, 0)
        ids = {c["id"] for c in payload["checks"]}
        self.assertIn("static.word_count", ids)
        self.assertTrue(all(c["status"] == "PASS" for c in payload["checks"]))

    def test_banned_phrases_fail(self) -> None:
        letter = FIXTURES / "cover_letter_banned.txt"
        code, payload = run_evaluate(
            "--letter",
            str(letter),
            "--company",
            "Acme",
            "--channel",
            "full",
        )
        self.assertEqual(payload["verdict"], "FAIL")
        self.assertEqual(code, 1)
        banned = next(c for c in payload["checks"] if c["id"] == "static.banned_phrase")
        self.assertEqual(banned["status"], "FAIL")

    def test_too_long_fail_word_count(self) -> None:
        letter = FIXTURES / "cover_letter_too_long.txt"
        code, payload = run_evaluate(
            "--letter",
            str(letter),
            "--company",
            "Acme",
            "--role",
            "Staff Engineer",
            "--channel",
            "full",
        )
        self.assertEqual(payload["verdict"], "FAIL")
        self.assertEqual(code, 1)
        wc = next(c for c in payload["checks"] if c["id"] == "static.word_count")
        self.assertEqual(wc["status"], "FAIL")

    def test_lean_flag_emits_static_object(self) -> None:
        letter = FIXTURES / "cover_letter_good.txt"
        code, payload = run_evaluate("--letter", str(letter), "--lean")
        self.assertEqual(code, 0)
        self.assertEqual(set(payload), {"verdict", "failing_ids", "summary"})
        self.assertEqual(payload["verdict"], "PASS")
        self.assertEqual(payload["failing_ids"], [])

    def test_lean_flag_lists_failing_ids(self) -> None:
        letter = FIXTURES / "cover_letter_banned.txt"
        code, payload = run_evaluate("--letter", str(letter), "--lean")
        self.assertEqual(code, 1)
        self.assertEqual(payload["verdict"], "FAIL")
        self.assertIn("static.banned_phrase", payload["failing_ids"])


if __name__ == "__main__":
    unittest.main()
