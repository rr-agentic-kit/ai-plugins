"""Unit tests for scripts/install_antigravity_local.py."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import install_antigravity_local as ial


def _repo(tmp_path: Path, plugins=("alpha", "beta")) -> Path:
    (tmp_path / ".claude-plugin").mkdir(parents=True)
    (tmp_path / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps(
            {
                "name": "ai-plugins",
                "plugins": [{"name": p, "source": f"./plugins/{p}"} for p in plugins],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / ".agents").mkdir()
    (tmp_path / ".agents" / "plugins.json").write_text(
        json.dumps({"entries": [{"path": "plugins", "include_only": list(plugins)}]}),
        encoding="utf-8",
    )
    for p in plugins:
        d = tmp_path / "plugins" / p / ".antigravity-plugin"
        d.mkdir(parents=True)
        (d / "plugin.json").write_text(
            json.dumps({"name": p, "version": "1.0.0"}), encoding="utf-8"
        )
    return tmp_path


def test_default_live_sync_links_and_inherits_idempotently(
    tmp_path: Path, capsys
) -> None:
    repo = _repo(tmp_path / "repo")
    cfg = tmp_path / "gemini-config"
    # Pre-populate an existing unrelated inherits entry and a stale copied dir
    cfg.mkdir(parents=True)
    (cfg / "plugins.json").write_text(
        json.dumps({"inherits": [{"path": "/other/.agents/plugins.json"}]}),
        encoding="utf-8",
    )
    stale_copy = cfg / "plugins" / "alpha"
    stale_copy.mkdir(parents=True)
    (stale_copy / "old.txt").write_text("stale", encoding="utf-8")

    rc = ial.main(["--gemini-config", str(cfg)], repo_root=repo)
    assert rc == 0
    out = capsys.readouterr().out
    assert "plugin alpha: linked ->" in out
    assert "plugin beta: linked ->" in out

    # Symlinks point straight at repo plugins/ (no copies)
    for name in ("alpha", "beta"):
        link = cfg / "plugins" / name
        assert link.is_symlink()
        assert link.resolve() == (repo / "plugins" / name).resolve()

    # plugins.json preserves existing inherits and adds this repo once
    plugins_json = json.loads((cfg / "plugins.json").read_text(encoding="utf-8"))
    assert len(plugins_json["inherits"]) == 2
    assert plugins_json["inherits"][0] == {"path": "/other/.agents/plugins.json"}
    assert plugins_json["inherits"][1] == {
        "path": str((repo / ".agents" / "plugins.json").resolve())
    }

    # Re-running is idempotent
    assert ial.main(["--gemini-config", str(cfg)], repo_root=repo) == 0
    assert "already linked" in capsys.readouterr().out
    plugins_json = json.loads((cfg / "plugins.json").read_text(encoding="utf-8"))
    assert len(plugins_json["inherits"]) == 2


def test_live_sync_subset_sets_include_only(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo")
    cfg = tmp_path / "gemini-config"
    assert (
        ial.main(["--gemini-config", str(cfg), "--plugin", "beta"], repo_root=repo) == 0
    )
    assert (cfg / "plugins" / "beta").is_symlink()
    assert not (cfg / "plugins" / "alpha").exists()
    plugins_json = json.loads((cfg / "plugins.json").read_text(encoding="utf-8"))
    assert plugins_json["inherits"] == [
        {
            "path": str((repo / ".agents" / "plugins.json").resolve()),
            "include_only": ["beta"],
        }
    ]


def test_copy_mode_install_and_update_flow(tmp_path: Path, capsys) -> None:
    repo = _repo(tmp_path)
    calls: list[list[str]] = []

    def fake_run(args: list[str]) -> str:
        calls.append(args)
        if args == ["plugin", "list", "--json"]:
            return json.dumps([{"name": "alpha"}])
        return ""

    rc = ial.main(["--copy"], repo_root=repo, run=fake_run)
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

    assert ial.main(["--copy", "--plugin", "beta"], repo_root=repo, run=fake_run) == 0
    assert len(calls) == 2

    assert ial.main(["--copy", "--plugin", "nope"], repo_root=repo, run=fake_run) == 1
    assert "unknown plugin(s): nope" in capsys.readouterr().err


def test_copy_command_error_returns_1(tmp_path: Path, capsys) -> None:
    repo = _repo(tmp_path, plugins=("alpha",))

    def failing_run(args: list[str]) -> str:
        if args == ["plugin", "list", "--json"]:
            return "[]"
        raise ial.AgyCommandError(args, 1, "copy failed")

    assert ial.main(["--copy"], repo_root=repo, run=failing_run) == 1
    assert "failed plugins: alpha" in capsys.readouterr().err


def test_run_agy_missing_binary_exits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ial.shutil, "which", lambda _b: None)
    with pytest.raises(SystemExit, match="agy not found"):
        ial.run_agy(["plugin", "list"])
