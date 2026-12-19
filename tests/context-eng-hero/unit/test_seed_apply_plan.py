"""Tests for seed_apply_plan.py — lane rules + CLI guards."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import seed_apply_plan as s

_COMPLIANCE: dict[str, Any] = {
    "kind": "compliance",
    "checks": [
        {"id": "a.critical", "severity": "critical", "result": "FAIL"},
        {"id": "b.minor", "severity": "minor", "result": "FAIL"},
        {"id": "c.pass", "severity": "major", "result": "PASS"},
    ],
}

_OPPORTUNITY: dict[str, Any] = {
    "kind": "opportunity",
    "ranked": [
        {"id": "imp.fix.high", "absorb": "fix", "impact": "high"},
        {"id": "imp.redesign.med", "absorb": "redesign", "impact": "medium"},
        {"id": "imp.fix.low", "absorb": "fix", "impact": "low"},
        {"id": "imp.defer", "absorb": "defer", "impact": "high"},
        {"id": "a.critical", "absorb": "fix", "impact": "high"},
    ],
    "deferred": [{"id": "d1"}],
    "keep": [],
}


def _ids(rows: list[dict[str, str]]) -> list[str]:
    return [r["id"] for r in rows]


def test_build_plan_lanes() -> None:
    plan = s.build_plan(_COMPLIANCE, _OPPORTUNITY, Path("x"))
    assert _ids(plan["fix"]) == ["a.critical", "b.minor", "imp.fix.high"]
    assert _ids(plan["redesign"]) == ["imp.redesign.med"]
    assert all(r["intent"] == "" for r in plan["fix"] + plan["redesign"])
    assert plan["dropped"] == "Ranked not applied: 2; Deferred: 1; Keep: 0"
    assert plan["reports"]["apply_plan"] == str(Path("x") / "apply-plan.md")


def test_build_plan_empty_inputs() -> None:
    plan = s.build_plan({}, {}, Path("x"))
    assert plan["fix"] == []
    assert plan["redesign"] == []


def _seed(tmp_path: Path) -> Path:
    scratch = tmp_path / "run"
    scratch.mkdir()
    (scratch / "compliance.json").write_text(json.dumps(_COMPLIANCE))
    (scratch / "opportunity.json").write_text(json.dumps(_OPPORTUNITY))
    return scratch


def _run(monkeypatch: pytest.MonkeyPatch, cwd: Path, *argv: str) -> int:
    monkeypatch.chdir(cwd)
    monkeypatch.setattr("sys.argv", ["seed_apply_plan.py", *argv])
    return s.main()


def test_main_writes_and_refuses_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    scratch = _seed(tmp_path)
    assert _run(monkeypatch, tmp_path, "run") == 0
    plan = json.loads((scratch / "apply-plan.json").read_text())
    assert plan["reports"]["compliance"] == str(Path("run") / "compliance.md")
    assert _run(monkeypatch, tmp_path, "run") == 2
    assert "--force" in capsys.readouterr().err
    assert _run(monkeypatch, tmp_path, "run", "--force") == 0


def test_main_rejects_path_outside_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(tmp_path)
    inner = tmp_path / "inner"
    inner.mkdir()
    assert _run(monkeypatch, inner, str(tmp_path / "run")) == 2


def test_main_missing_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "run").mkdir()
    assert _run(monkeypatch, tmp_path, "run") == 2


def test_main_non_object_payload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scratch = _seed(tmp_path)
    (scratch / "compliance.json").write_text("[]")
    assert _run(monkeypatch, tmp_path, "run") == 2
