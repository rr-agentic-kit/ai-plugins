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


# Report tests run with jinja2 and with the stdlib fallback.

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


def test_optional_keys_may_be_missing(tmp_path: Path, last_line: str) -> None:
    payload = _payload()
    for key in ("scratch", "brief_path", "goal_source"):
        del payload[key]
    head = _render(tmp_path, payload).split("\n## Code\n")[0]
    assert head == (
        "# Review report\n\n"
        "- **Scope:** MR\n"
        "- **Mode:** report\n"
        "- **Run id:** 20261206-01\n"
        "- **Brief path:** REVIEW_DIR/brief.md\n"
        "- **Goal source:** unresolved\n"
        "- **Review decision:** pass\n"
    )


@pytest.mark.parametrize(
    ("epochs", "line"),
    [
        ({"epoch": 0, "max_epochs": 5}, "- **Epoch:** 0 of 5\n"),
        ({"epoch": 1}, "- **Epoch:** 1 of ?\n"),
    ],
)
def test_epoch_line(tmp_path: Path, last_line: str, epochs: dict, line: str) -> None:
    assert line in _render(tmp_path, {**_payload(), **epochs})


def test_null_epoch_and_empty_fix_plan_print_nothing(
    tmp_path: Path, last_line: str
) -> None:
    plain = _render(tmp_path, _payload())
    for extra in ({"epoch": None}, {"fix_plan": None}, {"fix_plan": ""}):
        assert _render(tmp_path, {**_payload(), **extra}) == plain
    assert "Epoch" not in plain
    assert "Fix plan" not in plain


def test_valid_report_renders_without_jsonschema(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, last_line: str
) -> None:
    monkeypatch.setitem(sys.modules, "jsonschema", None)
    assert _render(tmp_path, _epoch_payload()) == _HEAD + last_line


def test_key_named_self_is_no_traceback(tmp_path: Path, last_line: str) -> None:
    payload = {**_epoch_payload(), "self": "x"}
    assert _render(tmp_path, payload) == _HEAD + last_line


def test_new_output_folder_is_created(tmp_path: Path) -> None:
    inp = tmp_path / "in.json"
    out = tmp_path / "a" / "b" / "out.md"
    inp.write_text(
        json.dumps({**_epoch_payload(), "mode": "endless-fix"}), encoding="utf-8"
    )
    assert render_review_report.main(["--in", str(inp), "--out", str(out)]) == 0
    assert "- **Mode:** endless-fix\n" in out.read_text(encoding="utf-8")


# --- input that is refused


def _assert_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str, message: str
) -> str:
    """Return what the script wrote to stderr."""
    inp = tmp_path / "bad.json"
    out = tmp_path / "out.md"
    inp.write_text(text, encoding="utf-8")
    assert render_review_report.main(["--in", str(inp), "--out", str(out)]) == 2
    err = capsys.readouterr().err
    assert message in err
    assert not out.exists()
    return err


def _without_security() -> dict:
    lanes = {k: v for k, v in _payload()["lanes"].items() if k != "security"}
    return {**_payload(), "lanes": lanes}


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (_without_security(), "$.lanes: 'security' is a required property"),
        ({**_payload(), "decision": "fine"}, "$.decision: 'fine' is not one of"),
        ({**_payload(), "mode": "fine"}, "$.mode: 'fine' is not one of"),
        (
            {**_payload(), "lanes": {**_payload()["lanes"], "ux": None}},
            "$.lanes.ux: None is not of type 'string'",
        ),
        (
            {**_payload(), "lanes": {**_payload()["lanes"], "design": "x"}},
            "$.lanes: Additional properties are not allowed ('design'",
        ),
    ],
)
def test_schema_error_names_the_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], payload: dict, message: str
) -> None:
    _assert_refused(tmp_path, capsys, json.dumps(payload), message)


@pytest.mark.parametrize("text", ["{", "[]"])
def test_input_that_is_no_json_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    _assert_refused(tmp_path, capsys, text, "error: ")


@pytest.mark.parametrize(
    ("payload", "problems"),
    [
        (
            {"scope": "MR", "mode": "report", "run_id": "1"},
            "$.decision: required property missing\n"
            "$.lanes: required property missing\n",
        ),
        (_without_security(), "$.lanes.security: required property missing\n"),
        (
            {"scope": "MR", "mode": "report", "run_id": "1", "lanes": None},
            "$.decision: required property missing\n$.lanes: must be an object\n",
        ),
        (
            {
                "scope": "MR",
                "mode": "report",
                "run_id": "1",
                "lanes": {"code": ["x"], "test": "", "ux": None},
            },
            "$.decision: required property missing\n"
            "$.lanes.security: required property missing\n"
            "$.lanes.code: must be a string\n"
            "$.lanes.ux: must be a string\n",
        ),
    ],
)
def test_refused_without_jsonschema(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    last_line: str,
    payload: dict,
    problems: str,
) -> None:
    monkeypatch.setitem(sys.modules, "jsonschema", None)
    assert _assert_refused(tmp_path, capsys, json.dumps(payload), "$.") == problems
