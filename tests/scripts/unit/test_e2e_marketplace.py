"""Unit tests for e2e_marketplace, codex_plugins (fake runners)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import codex_plugins as cp
import e2e_marketplace as e2e


def _repo(tmp_path: Path, plugins=("foo", "bar")) -> Path:
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps(
            {
                "name": "mk",
                "plugins": [{"name": p, "source": f"./plugins/{p}"} for p in plugins],
            }
        ),
        encoding="utf-8",
    )
    for p in plugins:
        d = tmp_path / "plugins" / p / ".claude-plugin"
        d.mkdir(parents=True)
        (d / "plugin.json").write_text(
            json.dumps(
                {"name": p, "version": "1.0.0", "description": "d", "skills": ["./x/"]}
            ),
            encoding="utf-8",
        )
    return tmp_path


class Fake:
    def __init__(
        self,
        *,
        drop: str | None = None,
        agy_disabled: str | None = None,
        agy_empty_skills: str | None = None,
        agy_empty_hooks: str | None = None,
    ) -> None:
        self.calls: list[list[str]] = []
        self.drop = drop
        self.agy_disabled = agy_disabled
        self.agy_empty_skills = agy_empty_skills
        self.agy_empty_hooks = agy_empty_hooks

    def __call__(self, argv: list[str], env) -> str:
        self.calls.append(argv)
        tail = argv[2:]
        if tail[:2] == ["marketplace", "list"]:
            return json.dumps([{"name": "mk"}]) if argv[0] == "claude" else "mk  /root"
        if argv[0] == "claude" and tail[0] == "list":
            return json.dumps(
                [{"id": f"{p}@mk"} for p in ("foo", "bar") if p != self.drop]
            )
        if argv[0] == "codex" and tail[0] == "list":
            return json.dumps(
                {
                    "installed": [
                        {"pluginId": f"{p}@mk", "installed": True}
                        for p in ("foo", "bar")
                        if p != self.drop
                    ]
                }
            )
        if argv[0].endswith("agy") and tail[0] == "list":
            rows = []
            for p in ("foo", "bar"):
                if p == self.drop:
                    continue
                rows.append(
                    {
                        "name": p,
                        "enabled": p != self.agy_disabled,
                        "skills": [] if p == self.agy_empty_skills else ["s1"],
                        "hooks": [] if p == self.agy_empty_hooks else ["h1"],
                    }
                )
            return json.dumps(rows)
        return ""


def test_claude_flow(tmp_path: Path) -> None:
    fake = Fake()
    e2e.e2e_claude(_repo(tmp_path), fake, tmp_path / "cfg")
    verbs = [c[2] for c in fake.calls]
    assert verbs == ["marketplace", "marketplace", "install", "install", "list"]


def test_claude_missing_plugin_fails(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    fake = Fake(drop="bar")
    with pytest.raises(e2e.E2EError, match="bar"):
        e2e.e2e_claude(repo, fake, tmp_path / "cfg")


def test_codex_flow_and_failure(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    fake = Fake()
    e2e.e2e_codex(repo, fake, tmp_path / "h")
    assert ["codex", "plugin", "add", "foo@mk", "--json"] in fake.calls
    failing = Fake(drop="foo")
    with pytest.raises(e2e.E2EError, match="foo"):
        e2e.e2e_codex(repo, failing, tmp_path / "h")


def test_main_missing_binary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    monkeypatch.setattr(e2e.shutil, "which", lambda _b: None)
    assert e2e.main(["codex", "--repo", str(repo)]) == 1


def test_main_claude_ok(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(e2e.shutil, "which", lambda _b: "/bin/claude")
    assert e2e.main(["claude", "--repo", str(_repo(tmp_path))], run=Fake()) == 0


def test_antigravity_flow_stages_without_venv_and_checks_hooks(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "plugins" / "foo" / ".venv").mkdir()
    (repo / "plugins" / "foo" / ".venv" / "py").write_text("x", encoding="utf-8")
    (repo / "plugins" / "foo" / "hooks.json").write_text("{}", encoding="utf-8")
    fake = Fake()
    home = tmp_path / "agy-home"
    e2e.e2e_antigravity(repo, fake, home, agy_bin="/bin/agy")
    verbs = [c[2] for c in fake.calls]
    assert verbs == ["install", "install", "list"]
    assert not (home / "_staged" / "foo" / ".venv").exists()


def test_antigravity_failure_modes(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "plugins" / "foo" / "hooks.json").write_text("{}", encoding="utf-8")
    with pytest.raises(e2e.E2EError, match="bar"):
        e2e.e2e_antigravity(repo, Fake(drop="bar"), tmp_path / "h1", agy_bin="agy")
    with pytest.raises(e2e.E2EError, match="disabled"):
        e2e.e2e_antigravity(
            repo, Fake(agy_disabled="foo"), tmp_path / "h2", agy_bin="agy"
        )
    with pytest.raises(e2e.E2EError, match="0 skills"):
        e2e.e2e_antigravity(
            repo, Fake(agy_empty_skills="foo"), tmp_path / "h3", agy_bin="agy"
        )
    with pytest.raises(e2e.E2EError, match="0 hooks"):
        e2e.e2e_antigravity(
            repo, Fake(agy_empty_hooks="foo"), tmp_path / "h4", agy_bin="agy"
        )


def test_main_antigravity_ok(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(e2e.shutil, "which", lambda _b: "/bin/agy")
    assert e2e.main(["antigravity", "--repo", str(_repo(tmp_path))], run=Fake()) == 0


def test_run_cmd(monkeypatch: pytest.MonkeyPatch) -> None:
    assert e2e.run_cmd(["echo", "hi"], {}).strip() == "hi"
    with pytest.raises(e2e.E2EError):
        e2e.run_cmd(["false"], {})


def test_codex_plugins_generate_and_check(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    assert cp.main(["--check"], repo) == 1
    assert cp.main([], repo) == 0
    assert cp.main(["--check"], repo) == 0
    manifest = json.loads((repo / "plugins/foo/.codex-plugin/plugin.json").read_text())
    assert manifest["skills"] == "./skills/"
    assert manifest["version"] == "1.0.0"
    mk = json.loads((repo / ".agents/plugins/marketplace.json").read_text())
    assert mk["plugins"][0]["source"] == {"source": "local", "path": "./plugins/foo"}


def test_codex_plugins_bad_catalog(tmp_path: Path) -> None:
    assert cp.main([], tmp_path) == 1


def test_repo_codex_manifests_are_current(repo_root: Path) -> None:
    assert cp.stale_files(repo_root) == []
