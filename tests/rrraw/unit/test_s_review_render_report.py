"""Unit tests for s-review render_review_report helper."""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPTS = (
    Path(__file__).resolve().parents[3]
    / "plugins"
    / "rrraw"
    / "skills"
    / "s-review"
    / "scripts"
)
sys.path.insert(0, str(SCRIPTS))

import render_review_report  # noqa: E402


def _payload() -> dict:
    return {
        "scope": "MR",
        "mode": "report",
        "run_id": "20261206-01",
        "decision": "pass",
        "lanes": {
            "code": "no keeps",
            "test": "no keeps",
            "security": "no keeps",
        },
        "brief_path": "REVIEW_DIR/brief.md",
        "goal_source": "brief",
        "scratch": ".ai/review/20261206-01/",
    }


def test_render_writes_sections(tmp_path: Path) -> None:
    inp = tmp_path / "in.json"
    out = tmp_path / "out.md"
    inp.write_text(json.dumps(_payload()), encoding="utf-8")
    rc = render_review_report.main(["--in", str(inp), "--out", str(out)])
    assert rc == 0
    body = out.read_text(encoding="utf-8")
    assert "# Review report" in body
    assert "## Code" in body
    assert "## Test" in body
    assert "## Security" in body
    assert "20261206-01" in body


def test_missing_required_exits_2(tmp_path: Path) -> None:
    inp = tmp_path / "bad.json"
    out = tmp_path / "out.md"
    inp.write_text(json.dumps({"scope": "x"}), encoding="utf-8")
    rc = render_review_report.main(["--in", str(inp), "--out", str(out)])
    assert rc == 2
    assert not out.exists()
