"""Tests for render_ce_report.py — main() units + thin subprocess smokes."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import deque
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
import render_ce_report as r
from jsonschema.exceptions import ValidationError

SCRIPT = (
    Path(__file__).resolve().parents[3]
    / "plugins"
    / "context-eng-hero"
    / "scripts"
    / "render_ce_report.py"
)

_COMPLIANCE: dict[str, Any] = {
    "status": "ok",
    "kind": "compliance",
    "target": {"path": "skills/x/SKILL.md", "type": "Skill+Ref", "title": "x"},
    "summary": {"verdict": "FAIL", "static": "PASS", "top_patterns": "FORMAT"},
    "severity": {
        "critical": {"pass": 2, "total": 2},
        "major": {"pass": 1, "total": 1},
        "minor": {"pass": 0, "total": 1},
    },
    "checks": [
        {
            "id": "skill-ref.readme.philosophy",
            "severity": "minor",
            "result": "FAIL",
            "evidence": "7 bullets",
        }
    ],
    "findings_narrative": "trim philosophy",
}

_APPLY_PLAN: dict[str, Any] = {
    "kind": "apply-plan",
    "reports": {
        "compliance": "a/compliance.md",
        "opportunity": "a/opportunity.md",
        "apply_plan": "a/apply-plan.md",
    },
    "fix": [
        {
            "source": "compliance",
            "id": "skill.x",
            "absorb": "fix",
            "intent": "one-line intent",
        },
        {
            "source": "opportunity",
            "id": "imp.load.y",
            "absorb": "fix",
            "intent": "second intent",
        },
    ],
    "redesign": [],
}

_OPPORTUNITY: dict[str, Any] = {
    "kind": "opportunity",
    "target": {"path": "skills/x/SKILL.md", "type": "Skill+Ref", "title": "x"},
    "compliance_blockers": "none",
    "keep": ["stable Purpose"],
    "challenge": "FN walked SCRIPTABLE.",
    "ranked": [
        {
            "rank": 1,
            "id": "imp.load.report-scaffold",
            "pattern": "SCRIPTABLE",
            "stance": "Improve",
            "impact": "high",
            "confidence": "observed",
            "absorb": "fix",
            "summary": "paste full markdown every turn",
        }
    ],
    "opportunity_detail": "lean JSON + render",
    "deferred": [],
}

_REFLECTION: dict[str, Any] = {
    "kind": "reflection",
    "target": "skills/x/SKILL.md",
    "type": "Skill+Ref",
    "result": "PASSED",
    "deep_reflect": ["signal clear", "no scaffold paste"],
    "harness_summary": {
        "reliable": "yes",
        "consistent": "yes",
        "deterministic": "yes",
    },
    "judgment": [
        {
            "id": "reflect.judgment.ok",
            "severity": "major",
            "result": "PASS",
            "evidence": "draft matches intent",
        }
    ],
    "harness": [
        {
            "id": "reflect.harness.ok",
            "severity": "minor",
            "result": "PASS",
            "evidence": "static reused",
        }
    ],
    "top_patterns": "(none)",
}


def _run_main(
    kind: str,
    payload: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    infile: str | None = None,
    out_arg: str | None = None,
) -> tuple[int, str, str]:
    src = tmp_path / f"{kind}.json"
    out = tmp_path / (out_arg or f"{kind}.md")
    src.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    argv = ["render_ce_report.py", kind, "--out", out_arg or out.name]
    if infile == "-":
        argv.extend(["--in", "-"])
        monkeypatch.setattr(sys, "stdin", src.open(encoding="utf-8"))
    else:
        argv.extend(["--in", src.name])
    monkeypatch.setattr(sys, "argv", argv)
    out_buf, err_buf = StringIO(), StringIO()
    monkeypatch.setattr(sys, "stdout", out_buf)
    monkeypatch.setattr(sys, "stderr", err_buf)
    try:
        code = r.main()
    except SystemExit as exc:
        code = int(exc.code) if isinstance(exc.code, int) else 1
    return code, out_buf.getvalue(), err_buf.getvalue()


@pytest.mark.parametrize(
    ("kind", "payload", "must_contain"),
    [
        (
            "compliance",
            _COMPLIANCE,
            ("Critical: 2/2", "skill-ref.readme.philosophy", "Verdict: FAIL"),
        ),
        ("apply-plan", _APPLY_PLAN, ("skill.x", "imp.load.y", "one-line intent")),
        (
            "opportunity",
            _OPPORTUNITY,
            ("imp.load.report-scaffold", "SCRIPTABLE", "stable Purpose"),
        ),
        (
            "reflection",
            _REFLECTION,
            (
                "Result: **PASSED**",
                "reflect.judgment.ok",
                "PASSED: proceed to pre-ship",
            ),
        ),
    ],
    ids=["compliance", "apply-plan", "opportunity", "reflection"],
)
def test_render_main_happy(
    kind: str,
    payload: dict[str, Any],
    must_contain: tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    code, stdout, stderr = _run_main(kind, payload, tmp_path, monkeypatch)
    assert code == 0, stderr
    assert "wrote" in stdout
    text = (tmp_path / f"{kind}.md").read_text(encoding="utf-8")
    for needle in must_contain:
        assert needle in text
    # GFM table rows must be newline-separated (not glued with '||')
    assert "||" not in text


def test_assert_rejects_smashed_table() -> None:
    smashed = "| Source | Id |\n" "|--------|----|| compliance | `x` | fix | one |\n"
    with pytest.raises(ValueError, match="smashed markdown table"):
        r._assert_markdown_tables_ok(smashed)


def test_render_main_stdin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, stdout, stderr = _run_main(
        "compliance", _COMPLIANCE, tmp_path, monkeypatch, infile="-"
    )
    assert code == 0, stderr
    assert "wrote" in stdout


def test_render_main_schema_miss(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = tmp_path / "empty_reports"
    empty.mkdir()
    monkeypatch.setattr(r, "_reports_dir", lambda _root: empty)
    code, _stdout, stderr = _run_main("compliance", _COMPLIANCE, tmp_path, monkeypatch)
    assert code == 2
    assert "render_ce_report error: missing schema:" in stderr
    assert str(empty / "compliance.schema.json") in stderr


def test_render_main_invalid_payload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = {
        "kind": "compliance",
        "target": {"path": "skills/x/SKILL.md", "type": "Skill"},
    }
    code, _stdout, stderr = _run_main("compliance", payload, tmp_path, monkeypatch)
    assert code == 2
    assert "validation error" in stderr


def test_render_subprocess_smoke(tmp_path: Path) -> None:
    """Keep one entry-script smoke for the __main__ shim."""
    src = tmp_path / "compliance.json"
    out = tmp_path / "compliance.md"
    src.write_text(json.dumps(_COMPLIANCE), encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "compliance",
            "--in",
            src.name,
            "--out",
            out.name,
        ],
        check=False,
        capture_output=True,
        cwd=tmp_path,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert "wrote" in proc.stdout
    assert "Critical: 2/2" in out.read_text(encoding="utf-8")


def test_render_rejects_path_outside_cwd(tmp_path: Path) -> None:
    outside = tmp_path.parent / "escape-payload.json"
    outside.write_text("{}", encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "compliance",
            "--in",
            str(outside),
            "--out",
            "out.md",
        ],
        check=False,
        capture_output=True,
        cwd=tmp_path,
        text=True,
    )
    assert proc.returncode == 2
    assert "outside the allowed directory" in proc.stderr


# --- _load -----------------------------------------------------------------


def _run_raw(
    raw: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    kind: str = "compliance",
    out_arg: str = "out.md",
) -> tuple[int, str, str]:
    """Run main() with arbitrary raw text (not necessarily valid JSON) as payload."""
    (tmp_path / "raw.json").write_text(raw, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ce_report.py", kind, "--in", "raw.json", "--out", out_arg],
    )
    out_buf, err_buf = StringIO(), StringIO()
    monkeypatch.setattr(sys, "stdout", out_buf)
    monkeypatch.setattr(sys, "stderr", err_buf)
    try:
        code = r.main()
    except SystemExit as exc:
        code = int(exc.code) if isinstance(exc.code, int) else 1
    return code, out_buf.getvalue(), err_buf.getvalue()


def test_load_invalid_json_text_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, stdout, stderr = _run_raw("{not json", tmp_path, monkeypatch)
    assert code == 2
    assert stdout == ""
    assert stderr.startswith("render_ce_report error: ")
    assert "Expecting property name" in stderr
    assert not (tmp_path / "out.md").exists()


@pytest.mark.parametrize("raw", ["[1, 2]", '"text"', "42", "null"])
def test_load_non_object_json_exit_2(
    raw: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, stdout, stderr = _run_raw(raw, tmp_path, monkeypatch)
    assert code == 2
    assert stdout == ""
    assert "render_ce_report error: payload must be a JSON object" in stderr
    assert not (tmp_path / "out.md").exists()


# --- _json_path / _print_validation_errors ---------------------------------


def test_json_path_empty_is_root() -> None:
    assert r._json_path(ValidationError("boom")) == "$"


def test_json_path_nested_keys_and_indexes() -> None:
    assert r._json_path(ValidationError("m", path=deque(["a", "b"]))) == "$.a.b"
    assert r._json_path(ValidationError("m", path=deque(["checks", 0, "id"]))) == (
        "$.checks.0.id"
    )


def test_validation_error_stderr_reports_field_addresses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = {
        "target": {"path": "skills/x/SKILL.md"},
        "summary": {"verdict": "MAYBE", "static": "PASS", "top_patterns": "X"},
        "severity": {
            "critical": {"pass": 1, "total": 1},
            "major": {"pass": 1, "total": 1},
            "minor": {"pass": 0, "total": 1},
        },
        "checks": [{"id": "a", "severity": "minor", "result": "FAIL"}],
    }
    code, stdout, stderr = _run_main("compliance", payload, tmp_path, monkeypatch)
    assert code == 2
    assert stdout == ""
    lines = stderr.splitlines()
    assert lines[0] == "render_ce_report validation error:"
    addresses = [ln.split(": ", 1)[0] for ln in lines[1:]]
    assert addresses == ["$.checks.0", "$.summary.verdict", "$.target"]
    assert "'evidence' is a required property" in lines[1]
    assert "'MAYBE' is not one of" in lines[2]
    assert "'type' is a required property" in lines[3]
    assert not (tmp_path / "compliance.md").exists()


def test_print_validation_errors_one_line_each_ascending_sort(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # NOTE: the source comment says "deeper paths first", but the sort key is
    # (list(path), message), i.e. ascending: parents precede children.
    errors = [
        ValidationError("zeta", path=deque(["a", "b"])),
        ValidationError("beta", path=deque(["a"])),
        ValidationError("alpha", path=deque(["a"])),
        ValidationError("root"),
    ]
    r._print_validation_errors(errors)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.splitlines() == [
        "render_ce_report validation error:",
        "$: root",
        "$.a: alpha",
        "$.a: beta",
        "$.a.b: zeta",
    ]


# --- _assert_markdown_tables_ok --------------------------------------------


def test_assert_rejects_glued_data_rows() -> None:
    glued = "| id | sev |\n|----|-----|\n| a | b || c | d |\n"
    with pytest.raises(ValueError, match="data rows glued with '\\|\\|'"):
        r._assert_markdown_tables_ok(glued)


def test_assert_accepts_clean_table() -> None:
    clean = "| id | sev |\n|----|-----|\n| a | b |\n| c | d |\n"
    assert r._assert_markdown_tables_ok(clean) is None


# --- main: --out handling and error mapping --------------------------------


def test_main_creates_missing_out_subdirectory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, stdout, stderr = _run_main(
        "compliance", _COMPLIANCE, tmp_path, monkeypatch, out_arg="a/b/report.md"
    )
    assert code == 0, stderr
    target = tmp_path / "a" / "b" / "report.md"
    assert target.is_file()
    assert stdout.strip() == f"wrote {target.resolve()}"
    assert target.read_text(encoding="utf-8").endswith("\n")


def test_main_rejects_out_outside_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    work = tmp_path / "work"
    work.mkdir()
    code, stdout, stderr = _run_main(
        "compliance", _COMPLIANCE, work, monkeypatch, out_arg="../escape.md"
    )
    assert code == 2
    assert stdout == ""
    assert "outside the allowed directory" in stderr
    assert not (tmp_path / "escape.md").exists()


def _fake_reports_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, template: str
) -> None:
    reports = tmp_path / "fake_reports"
    reports.mkdir()
    (reports / "compliance.schema.json").write_text("{}", encoding="utf-8")
    (reports / "compliance.md.j2").write_text(template, encoding="utf-8")
    monkeypatch.setattr(r, "_reports_dir", lambda _root: reports)


def test_main_template_syntax_error_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_reports_dir(tmp_path, monkeypatch, "{% if %}broken")
    code, stdout, stderr = _run_main("compliance", _COMPLIANCE, tmp_path, monkeypatch)
    assert code == 2
    assert stdout == ""
    assert stderr.startswith("render_ce_report error: ")
    assert not (tmp_path / "compliance.md").exists()


def test_main_template_missing_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_reports_dir(tmp_path, monkeypatch, "ok")
    (tmp_path / "fake_reports" / "compliance.md.j2").unlink()
    code, _stdout, stderr = _run_main("compliance", _COMPLIANCE, tmp_path, monkeypatch)
    assert code == 2
    assert "render_ce_report error: 'compliance.md.j2' not found" in stderr


def test_main_template_type_error_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_reports_dir(tmp_path, monkeypatch, "{{ 1 + 'a' }}")
    code, _stdout, stderr = _run_main("compliance", _COMPLIANCE, tmp_path, monkeypatch)
    assert code == 2
    assert stderr.startswith("render_ce_report error: ")
    assert not (tmp_path / "compliance.md").exists()


def test_main_key_error_exit_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_kind: str, _data: dict[str, Any], _dir: Path) -> str:
        raise KeyError("missing_field")

    monkeypatch.setattr(r, "_render", boom)
    code, stdout, stderr = _run_main("compliance", _COMPLIANCE, tmp_path, monkeypatch)
    assert code == 2
    assert stdout == ""
    assert stderr == "render_ce_report error: 'missing_field'\n"


def test_main_smashed_table_in_template_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_reports_dir(tmp_path, monkeypatch, "| a | b |\n|---|---|| x | y |\n")
    code, _stdout, stderr = _run_main("compliance", _COMPLIANCE, tmp_path, monkeypatch)
    assert code == 2
    assert "smashed markdown table row" in stderr


# --- template else-arms ----------------------------------------------------
# Rendered via r._render (the real templates) so arms unreachable through the
# schema (e.g. a missing severity bucket) can still be exercised.


def _render_kind(kind: str, payload: dict[str, Any]) -> list[str]:
    body = r._render(kind, payload, r._reports_dir(r._plugin_root()))
    assert "||" not in body
    r._assert_markdown_tables_ok(body)  # table-glue guard on the output
    return body.splitlines()


def test_compliance_pass_verdict_default_next_step() -> None:
    payload = {**_COMPLIANCE, "summary": {**_COMPLIANCE["summary"], "verdict": "PASS"}}
    lines = _render_kind("compliance", payload)
    assert "- Verdict: PASS" in lines
    assert "- PASS: ship or run behavior test if unverified" in lines
    assert "- FAIL: fix every FAIL in this report" not in lines


def test_compliance_fail_verdict_default_next_step() -> None:
    lines = _render_kind("compliance", _COMPLIANCE)
    assert "- FAIL: fix every FAIL in this report" in lines
    assert "- PASS: ship or run behavior test if unverified" not in lines


def test_compliance_empty_checks_renders_none_row() -> None:
    lines = _render_kind("compliance", {**_COMPLIANCE, "checks": []})
    assert "| — | — | — | (none) |" in lines
    assert not any(ln.startswith("| skill-ref") for ln in lines)


def test_compliance_missing_severity_bucket_renders_zero_over_zero() -> None:
    severity = {
        "major": {"pass": 1, "total": 1},
        "minor": {"pass": 0, "total": 1},
    }
    lines = _render_kind("compliance", {**_COMPLIANCE, "severity": severity})
    assert "- Critical: 0/0" in lines
    assert "- Major: 1/1" in lines
    assert "- Minor: 0/1" in lines


def test_reflection_failed_result_next_line() -> None:
    lines = _render_kind("reflection", {**_REFLECTION, "result": "FAILED"})
    assert "- Result: **FAILED**" in lines
    next_lines = [ln for ln in lines if ln.startswith("- FAILED:")]
    assert next_lines == [
        "- FAILED: edit the written paths; re-run from static (cap 2); "
        "do not treat run-improve-next as gate satisfaction"
    ]
    assert not any(ln.startswith("- PASSED:") for ln in lines)


def test_reflection_empty_sections_render_fallbacks() -> None:
    payload = {
        "kind": "reflection",
        "target": "skills/x/SKILL.md",
        "type": "Skill+Ref",
        "result": "PASSED",
        "judgment": [],
        "harness": [],
    }
    lines = _render_kind("reflection", payload)
    # judgment, harness: "(none)"; opportunity: its own distinct fallback.
    assert lines.count("| — | — | — | (none) |") == 2
    assert "| — | — | — | (none — emit eight imp.* dims or PASS-all note) |" in lines
    assert "- Reliable: " in lines
    assert "- Consistent: " in lines
    assert "- Deterministic: " in lines
    assert "- (none)" in lines  # top_patterns default
    start = lines.index("### Deep reflect")
    end = lines.index("### Harness summary")
    assert [ln for ln in lines[start + 1 : end] if ln.strip()] == []
    assert "- PASSED: proceed to pre-ship (then independent verify under auto)" in lines


def test_opportunity_empty_keep_and_ranked_render_none() -> None:
    payload = {**_OPPORTUNITY, "keep": [], "ranked": []}
    lines = _render_kind("opportunity", payload)
    keep_at = lines.index("## Keep (optional)")
    assert lines[keep_at + 1] == "- (none)"
    assert "| — | — | — | — | — | — | — | (none) |" in lines


def test_opportunity_populated_keep_and_ranked_skip_none_arms() -> None:
    lines = _render_kind("opportunity", _OPPORTUNITY)
    assert "- stable Purpose" in lines
    assert "- (none)" not in lines
    assert "| — | — | — | — | — | — | — | (none) |" not in lines
    assert any(ln.startswith("| 1 | `imp.load.report-scaffold` |") for ln in lines)


def test_opportunity_empty_deferred_renders_none_reason_row() -> None:
    lines = _render_kind("opportunity", _OPPORTUNITY)
    assert "| — | — | — | — | None |" in lines
    assert "| id | Pattern | Impact | Confidence | Reason |" not in lines


def test_opportunity_deferred_rows_are_separate_unglued_lines() -> None:
    deferred = [
        {
            "id": "imp.a",
            "pattern": "P1",
            "impact": "low",
            "confidence": "observed",
            "reason": "later",
        },
        {"reason": "no other fields"},
    ]
    lines = _render_kind("opportunity", {**_OPPORTUNITY, "deferred": deferred})
    assert "| id | Pattern | Impact | Confidence | Reason |" in lines
    assert "| imp.a | P1 | low | observed | later |" in lines
    assert "| — |  |  |  | no other fields |" in lines
    assert "| — | — | — | — | None |" not in lines


def test_apply_plan_empty_fix_lane_renders_empty_row() -> None:
    redesign = [
        {
            "source": "opportunity",
            "id": "imp.r",
            "absorb": "redesign",
            "intent": "rebuild",
        }
    ]
    payload = {**_APPLY_PLAN, "fix": [], "redesign": redesign}
    lines = _render_kind("apply-plan", payload)
    fix_at = lines.index("### Fix lane")
    redesign_at = lines.index("### Redesign lane")
    fix_block = lines[fix_at:redesign_at]
    redesign_block = lines[redesign_at:]
    assert "| — | — | — | (empty) |" in fix_block
    assert "| — | — | — | (empty) |" not in redesign_block
    assert "| opportunity | `imp.r` | redesign | rebuild |" in redesign_block


def test_apply_plan_both_lanes_populated_and_absorb_defaults_to_fix() -> None:
    payload = {
        **_APPLY_PLAN,
        "redesign": [{"source": "compliance", "id": "skill.z", "intent": "no absorb"}],
    }
    lines = _render_kind("apply-plan", payload)
    assert "| compliance | `skill.x` | fix | one-line intent |" in lines
    assert "| opportunity | `imp.load.y` | fix | second intent |" in lines
    assert "| compliance | `skill.z` | fix | no absorb |" in lines
    assert "| — | — | — | (empty) |" not in lines
