"""Unit tests for scripts/install_antigravity_local.py."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import install_antigravity_local as ial


def _repo(tmp_path: Path, plugins=("alpha", "beta")) -> Path:
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps(
            {
                "name": "ai-plugins",
                "plugins": [{"name": p, "source": f"./plugins/{p}"} for p in plugins],
            }
        ),
        encoding="utf-8",
    )
    for p in plugins:
        d = tmp_path / "plugins" / p / ".antigravity-plugin"
        d.mkdir(parents=True)
        (d / "plugin.json").write_text(
            json.dumps({"name": p, "version": "1.0.0"}), encoding="utf-8"
        )
    return tmp_path


def test_install_and_update_flow(tmp_path: Path, capsys) -> None:
    repo = _repo(tmp_path)
    calls: list[list[str]] = []

    def fake_run(args: list[str]) -> str:
        calls.append(args)
        if args == ["plugin", "list", "--json"]:
            return json.dumps([{"name": "alpha"}])
        return ""

    rc = ial.main([], repo_root=repo, run=fake_run)
    assert rc == 0
    out = capsys.readouterr().out
    assert "plugin alpha: update" in out
    assert "plugin beta: install" in out
    assert len(calls) == 3
    assert calls[1][:2] == ["plugin", "install"]
    assert calls[2][:2] == ["plugin", "install"]


def test_plugin_filter_and_unknown_plugin(tmp_path: Path, capsys) -> None:
    repo = _repo(tmp_path)
    calls: list[list[str]] = []

    def fake_run(args: list[str]) -> str:
        calls.append(args)
        return "[]"

    assert ial.main(["--plugin", "beta"], repo_root=repo, run=fake_run) == 0
    assert len(calls) == 2

    assert ial.main(["--plugin", "nope"], repo_root=repo, run=fake_run) == 1
    assert "unknown plugin(s): nope" in capsys.readouterr().err


def test_command_error_returns_1(tmp_path: Path, capsys) -> None:
    repo = _repo(tmp_path, plugins=("alpha",))

    def failing_run(args: list[str]) -> str:
        if args == ["plugin", "list", "--json"]:
            return "[]"
        raise ial.AgyCommandError(args, 1, "copy failed")

    assert ial.main([], repo_root=repo, run=failing_run) == 1
    assert "failed plugins: alpha" in capsys.readouterr().err


def test_run_agy_missing_binary_exits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ial.shutil, "which", lambda _b: None)
    with pytest.raises(SystemExit, match="agy not found"):
        ial.run_agy(["plugin", "list"])
