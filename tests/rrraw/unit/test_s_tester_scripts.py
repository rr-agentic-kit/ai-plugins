"""Unit tests for skills/s-tester/scripts helpers."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPTS = REPO / "plugins" / "rrraw" / "skills" / "s-tester" / "scripts"


def _run(
    script: str, *args: str, check: bool = True
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        check=check,
        capture_output=True,
        text=True,
        cwd=REPO,
    )


def test_resolve_input_assess_flag() -> None:
    proc = _run("resolve_input.py", "--", "--assess", "--scope", "diff")
    data = json.loads(proc.stdout)
    assert data["action"] == "assess"
    assert data["scope"]["kind"] == "diff"
    assert data["chain"] == ["assess"]


def test_resolve_input_complete_missing_nl() -> None:
    proc = _run("resolve_input.py", "--nl", "complete missing tests")
    data = json.loads(proc.stdout)
    assert data["action"] == "complete-missing"
    assert "identify-missing" in data["chain"]


def test_resolve_input_init_conflict() -> None:
    proc = _run(
        "resolve_input.py",
        "--",
        "--assess",
        "--init",
        check=False,
    )
    assert proc.returncode == 2
    data = json.loads(proc.stdout)
    assert data["error"]["code"] == "CONFLICTING_FLAGS"


def test_resolve_input_ambiguous_multi_non_init() -> None:
    proc = _run(
        "resolve_input.py",
        "--",
        "--assess",
        "--diagnose-flaky",
        check=False,
    )
    assert proc.returncode == 2
    data = json.loads(proc.stdout)
    assert data["error"]["code"] == "AMBIGUOUS_ACTION"


def test_expand_scope_paths(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    prod = tmp_path / "src" / "app.py"
    test = tmp_path / "src" / "app_test.py"
    prod.write_text("x\n", encoding="utf-8")
    test.write_text("y\n", encoding="utf-8")
    proc = _run(
        "expand_scope.py",
        "--root",
        str(tmp_path),
        "--scope",
        "paths",
        "--paths",
        "src/app.py,src/app_test.py",
    )
    data = json.loads(proc.stdout)
    assert data["production_files"] == ["src/app.py"]
    assert data["test_files"] == ["src/app_test.py"]


def test_reconcile_missing_ok(tmp_path: Path) -> None:
    assess = {
        "scope_manifest": {"production_files": ["a.py", "b.py", "c.py"]},
        "signals": [
            {"kind": "missing_test", "path": "a.py"},
            {"kind": "non_testable", "path": "b.py"},
        ],
    }
    path = tmp_path / "assess.json"
    path.write_text(json.dumps(assess), encoding="utf-8")
    proc = _run("reconcile_missing.py", "--assess", str(path))
    data = json.loads(proc.stdout)
    assert data["ok"] is True
    assert data["equation"]["adequately_covered"] == 1


def test_coverage_verify(tmp_path: Path) -> None:
    lcov = tmp_path / "lcov.info"
    lcov.write_text("SF:keep/me.py\nend_of_record\n", encoding="utf-8")
    proc = _run(
        "coverage_verify.py",
        "--excluded",
        "gone.py,keep/me.py",
        "--lcov",
        str(lcov),
    )
    data = json.loads(proc.stdout)
    assert data["passed"] is False
    assert "gone.py" in data["paths_confirmed"]
    assert data["failures"][0]["path"] == "keep/me.py"


def test_render_tester_report(tmp_path: Path) -> None:
    lean = {
        "action": "assess",
        "scope": "diff",
        "final_status": "ok",
        "residual_count": 0,
        "findings": [
            {
                "id": "F1",
                "path": "a.py",
                "kind": "weak_assertion",
                "severity": "medium",
                "status": "flagged",
                "evidence": "x",
                "action": "y",
            }
        ],
    }
    inp = tmp_path / "in.json"
    out = tmp_path / "out.md"
    inp.write_text(json.dumps(lean), encoding="utf-8")
    proc = _run("render_tester_report.py", "--in", str(inp), "--out", str(out))
    assert proc.returncode == 0
    text = out.read_text(encoding="utf-8")
    assert "**Epoch:** —" in text
    assert "| F1 |" in text
    assert "||" not in text.split("Findings", 1)[1].split("\n")[2]


def test_discover_stack_smoke() -> None:
    proc = _run("discover_stack.py", "--root", str(REPO / "plugins" / "rrraw"))
    data = json.loads(proc.stdout)
    assert "python" in data["stack"]["languages"]
