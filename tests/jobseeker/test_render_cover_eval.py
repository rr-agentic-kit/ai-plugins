"""Tests for cover-letter-specialist render_cover_eval.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILL_ROOT = REPO_ROOT / "plugins/jobseeker/skills/cover-letter-specialist"
SCRIPT = SKILL_ROOT / "scripts/render_cover_eval.py"

VALID_PAYLOAD = {
    "kind": "cover-eval",
    "verdict": "PASS",
    "static": {
        "verdict": "PASS",
        "failing_ids": [],
        "summary": "all mechanical checks ok",
    },
    "judgment": [
        {"id": "j.experience", "score": 2, "evidence": "named systems"},
        {"id": "j.tailored", "score": 2, "evidence": "company token"},
        {"id": "j.read_posting", "score": 2, "evidence": "JD requirement tied"},
        {"id": "j.complement", "score": 1, "evidence": "mostly fresh"},
        {"id": "j.structure", "score": 2, "evidence": "four blocks"},
        {"id": "j.voice", "score": 1, "evidence": "minor hedging"},
        {"id": "j.cta", "score": 2, "evidence": "clear ask"},
    ],
    "weakest_sentence": "I am passionate about synergy.",
    "interview_probes": ["Walk me through the latency win you cite."],
}


def run_render(payload: dict, outfile: Path) -> tuple[int, str, str]:
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--in",
            "-",
            "--out",
            str(outfile),
        ],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
        cwd=SKILL_ROOT,
    )
    return result.returncode, result.stdout, result.stderr


class TestRenderCoverEval(unittest.TestCase):
    def test_valid_payload_writes_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.md"
            code, stdout, stderr = run_render(VALID_PAYLOAD, out)
            self.assertEqual(code, 0, msg=stderr)
            self.assertIn("wrote", stdout)
            body = out.read_text(encoding="utf-8")
            self.assertIn("Verdict: PASS", body)
            self.assertIn("Static: PASS", body)
            self.assertIn("`j.experience`: 2", body)
            self.assertIn("Weakest sentence:", body)
            self.assertIn("Interview probes:", body)

    def test_missing_judgment_exits_2(self) -> None:
        bad = dict(VALID_PAYLOAD)
        bad["judgment"] = bad["judgment"][:3]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.md"
            code, _stdout, stderr = run_render(bad, out)
            self.assertEqual(code, 2)
            self.assertIn("$.judgment", stderr)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
