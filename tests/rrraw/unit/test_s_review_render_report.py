"""Unit tests for s-review render_review_report helper."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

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


# --- optional UX lane, with jinja2 and with the stdlib fallback

_HEAD = """# Review report

- **Scope:** MR
- **Mode:** report
- **Run id:** 20261206-01
- **Epoch:** 1 of 5
- **Brief path:** REVIEW_DIR/brief.md
- **Goal source:** brief
- **Review decision:** pass
- **Scratch:** `.ai/review/20261206-01/`

## Code
no keeps

## Test
no keeps

## Security
no keeps
"""


@pytest.fixture(params=["jinja2", "stdlib"])
def last_line(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> str:
    """Select one of the two render paths; return what it puts at the very end."""
    if request.param == "stdlib":
        # None in sys.modules makes the import raise ImportError.
        monkeypatch.setitem(sys.modules, "jinja2", None)
        return ""
    return "\n"


def _epoch_payload() -> dict:
    return {**_payload(), "epoch": 1, "max_epochs": 5}


def _render(tmp_path: Path, payload: dict) -> str:
    inp = tmp_path / "in.json"
    out = tmp_path / "out.md"
    inp.write_text(json.dumps(payload), encoding="utf-8")
    assert render_review_report.main(["--in", str(inp), "--out", str(out)]) == 0
    return out.read_text(encoding="utf-8")


def test_report_without_ux_lane_is_unchanged(tmp_path: Path, last_line: str) -> None:
    assert _render(tmp_path, _epoch_payload()) == _HEAD + last_line


def test_empty_ux_lane_prints_no_section(tmp_path: Path, last_line: str) -> None:
    payload = _epoch_payload()
    payload["lanes"]["ux"] = ""
    assert _render(tmp_path, payload) == _HEAD + last_line


def test_ux_lane_comes_after_security_and_before_fix_plan(
    tmp_path: Path, last_line: str
) -> None:
    payload = _epoch_payload()
    payload["lanes"]["ux"] = "incomplete\n\nnot checked: ux, bar 6 (no browser)"
    payload["fix_plan"] = "fixing-plan.md"
    assert _render(tmp_path, payload) == (
        _HEAD
        + "\n## UX\nincomplete\n\nnot checked: ux, bar 6 (no browser)\n"
        + "\n## Fix plan\nfixing-plan.md\n"
        + last_line
    )


def test_ux_lane_without_fix_plan(tmp_path: Path, last_line: str) -> None:
    payload = _epoch_payload()
    payload["lanes"]["ux"] = "pass"
    assert _render(tmp_path, payload) == _HEAD + "\n## UX\npass\n" + last_line


def test_unknown_lane_is_still_rejected(tmp_path: Path) -> None:
    payload = _epoch_payload()
    payload["lanes"]["design"] = "x"
    inp = tmp_path / "in.json"
    out = tmp_path / "out.md"
    inp.write_text(json.dumps(payload), encoding="utf-8")
    assert render_review_report.main(["--in", str(inp), "--out", str(out)]) == 2
    assert not out.exists()
