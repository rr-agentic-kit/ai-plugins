"""Branch coverage for validate_planning_script.cli (in-process)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pytest
import validate_planning_script as vp
from helpers import write_planning
from validate_planning_script.models import Issue

cli_mod = vp.cli


def _status_dir(path: Path) -> Path:
    """Create a phase dir carrying status.yaml so phase_root stops there."""
    path.mkdir(parents=True)
    (path / "status.yaml").write_text("track: '0.1'\n", encoding="utf-8")
    return path


def test_require_python_old_interpreter_exits_127(monkeypatch, capsys):
    monkeypatch.setattr(sys, "version_info", (3, 13, 0, "final", 0))
    with pytest.raises(SystemExit) as excinfo:
        cli_mod.require_python()
    captured = capsys.readouterr()
    assert excinfo.value.code == 127
    assert captured.out == ""
    assert captured.err == (
        "validate_planning: need CPython 3.14+ with PyYAML "
        "(tried uv, python3.14, python3, python). From plugin root: "
        "python3 -m pip install -r "
        "scripts/validate_planning_script/requirements.txt\n"
    )


def test_require_python_supported_interpreter_is_silent(capsys):
    assert cli_mod.require_python() is None
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


@pytest.mark.parametrize(
    "rel_phase",
    [
        pytest.param("docs/rr/0.1/discovery", id="track-dir"),
        pytest.param("docs/rr/discovery", id="directly-under-rr"),
        pytest.param("docs/plan", id="directly-under-docs"),
    ],
)
def test_docs_from_phase_resolves_docs_dir(tmp_path: Path, rel_phase: str):
    phase = _status_dir(tmp_path / rel_phase)
    expected = (tmp_path / "docs").resolve()
    assert cli_mod._docs_from_phase(phase, tmp_path) == expected


def test_docs_from_phase_non_phase_dir_falls_back_to_repo_docs(tmp_path: Path):
    other = _status_dir(tmp_path / "somewhere" / "else")
    assert cli_mod._docs_from_phase(other, tmp_path) == (tmp_path / "docs").resolve()


def test_resolve_docs_override_wins_over_phase_layout(tmp_path: Path):
    phase = _status_dir(tmp_path / "docs" / "rr" / "0.1" / "plan")
    args = argparse.Namespace(docs_root=tmp_path / "custom-docs")
    resolved = cli_mod._resolve_docs(args, tmp_path, phase)
    assert resolved == (tmp_path / "custom-docs").resolve()


def test_resolve_docs_without_override_uses_phase_layout(tmp_path: Path):
    phase = _status_dir(tmp_path / "docs" / "rr" / "0.1" / "plan")
    args = argparse.Namespace(docs_root=None)
    assert cli_mod._resolve_docs(args, tmp_path, phase) == (tmp_path / "docs").resolve()


def test_setup_legacy_plans_dir_prints_note(tmp_path: Path, monkeypatch, capsys):
    calls: list[tuple[Path, Path]] = []

    def fake_run_setup(docs: Path, repo: Path) -> int:
        calls.append((docs, repo))
        return 0

    monkeypatch.setattr(cli_mod, "run_setup", fake_run_setup)
    rc = vp.main(["--setup", str(tmp_path / "plans"), "--repo-root", str(tmp_path)])
    docs = (tmp_path / "docs").resolve()
    assert rc == 0
    assert calls == [(docs, tmp_path)]
    assert capsys.readouterr().out == (
        "note\tok\t--setup and --migrate-layout take no plans-dir; "
        f"using {docs} (legacy docs/plans/ migrates via layout migrate)\n"
    )


def test_setup_non_plans_dir_prints_no_note(tmp_path: Path, monkeypatch, capsys):
    calls: list[tuple[Path, Path]] = []
    monkeypatch.setattr(
        cli_mod, "run_setup", lambda docs, repo: calls.append((docs, repo)) or 0
    )
    rc = vp.main(["--setup", str(tmp_path / "other"), "--repo-root", str(tmp_path)])
    assert rc == 0
    assert calls == [((tmp_path / "docs").resolve(), tmp_path)]
    assert capsys.readouterr().out == ""


def test_setup_plans_dir_with_docs_root_prints_no_note(
    tmp_path: Path, monkeypatch, capsys
):
    calls: list[tuple[Path, Path]] = []
    monkeypatch.setattr(
        cli_mod, "run_setup", lambda docs, repo: calls.append((docs, repo)) or 0
    )
    argv = [
        "--setup",
        str(tmp_path / "plans"),
        "--repo-root",
        str(tmp_path),
        "--docs-root",
        str(tmp_path / "custom-docs"),
    ]
    assert vp.main(argv) == 0
    assert calls == [((tmp_path / "custom-docs").resolve(), tmp_path)]
    assert capsys.readouterr().out == ""


def test_sync_issues_return_exit_1_and_route_to_stderr(
    tmp_path: Path, monkeypatch, capsys
):
    def broken_config():
        raise ValueError("bad config")

    monkeypatch.setattr(
        "validate_planning_script.setup.parse_agent_config", broken_config
    )
    discovery = tmp_path / "docs" / "rr" / "0.1" / "discovery"
    discovery.mkdir(parents=True)
    rc = vp.main([str(discovery), "--sync-agent-config", "--repo-root", str(tmp_path)])
    captured = capsys.readouterr()
    assert rc == 1
    assert captured.out == ""
    assert captured.err == (
        "ERROR [HAND_BUMP]: agent-config.md: bad config\n1 error(s)\n"
    )


def test_main_without_planning_dir_or_setup_is_parser_error(capsys):
    with pytest.raises(SystemExit) as excinfo:
        vp.main([])
    captured = capsys.readouterr()
    prog = Path(sys.argv[0]).name
    assert excinfo.value.code == 2
    assert captured.out == ""
    assert captured.err.splitlines()[-1] == (
        f"{prog}: error: planning_dir is required unless --setup, --migrate-layout "
        "or --delivery-plan"
    )


def test_missing_schema_warns_on_stderr_and_still_validates(tmp_path: Path, capsys):
    planning = write_planning(tmp_path / "plan")
    schema = tmp_path / "no-such-schema.json"
    baseline_rc = vp.main([str(planning)])
    baseline = capsys.readouterr()
    rc = vp.main([str(planning), "--schema", str(schema)])
    captured = capsys.readouterr()
    assert baseline_rc == 0
    assert rc == 0
    assert captured.out == baseline.out
    assert captured.err == baseline.err + f"WARN [SCHEMA_MISSING]: {schema} not found\n"


def test_valid_tree_prints_ok_last_on_stdout(tmp_path: Path, capsys):
    planning = write_planning(tmp_path / "plan")
    assert vp.main([str(planning)]) == 0
    captured = capsys.readouterr()
    assert captured.out == (
        "WARN [LEDGER_MISSING]: missing decision-ledger.yaml; "
        "rationale checks skipped\nOK\n"
    )
    assert captured.err == ""


def test_failing_tree_prints_error_summary_on_stderr(tmp_path: Path, capsys):
    planning = write_planning(tmp_path / "plan", write_json=False)
    assert vp.main([str(planning)]) == 1
    captured = capsys.readouterr()
    assert captured.err == "ERROR [MISSING_JSON]: missing items.json\n1 error(s)\n"
    assert captured.out == (
        "WARN [LEDGER_MISSING]: missing decision-ledger.yaml; "
        "rationale checks skipped\n"
    )


def test_stream_routing_errors_stderr_warnings_stdout(
    tmp_path: Path, monkeypatch, capsys
):
    issues = [
        Issue.error("E_ONE", "first"),
        Issue.warn("W_ONE", "soft"),
        Issue.error("E_TWO", "second", "BRD-1"),
    ]
    monkeypatch.setattr(cli_mod, "validate_dir", lambda *a, **k: issues)
    assert vp.main([str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == "WARN [W_ONE]: soft\n"
    assert captured.err == (
        "ERROR [E_ONE]: first\nERROR [E_TWO] BRD-1: second\n2 error(s)\n"
    )


def test_warnings_only_still_prints_ok(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.setattr(
        cli_mod, "validate_dir", lambda *a, **k: [Issue.warn("W_ONE", "soft")]
    )
    assert vp.main([str(tmp_path)]) == 0
    captured = capsys.readouterr()
    assert captured.out == "WARN [W_ONE]: soft\nOK\n"
    assert captured.err == ""
