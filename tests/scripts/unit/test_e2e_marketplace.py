"""Unit tests for e2e_marketplace, codex_plugins, agent_compat_scan (fake runners)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

import agent_compat_scan as acs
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
    def __init__(self, *, drop: str | None = None) -> None:
        self.calls: list[list[str]] = []
        self.drop = drop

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
        return ""


def test_claude_flow(tmp_path: Path) -> None:
    fake = Fake()
    e2e.e2e_claude(_repo(tmp_path), fake, tmp_path / "cfg")
    verbs = [c[2] for c in fake.calls]
    assert verbs == ["marketplace", "marketplace", "install", "install", "list"]


def test_claude_missing_plugin_fails(tmp_path: Path) -> None:
    with pytest.raises(e2e.E2EError, match="bar"):
        e2e.e2e_claude(_repo(tmp_path), Fake(drop="bar"), tmp_path / "cfg")


def test_codex_flow_and_failure(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    fake = Fake()
    e2e.e2e_codex(repo, fake, tmp_path / "h")
    assert ["codex", "plugin", "add", "foo@mk", "--json"] in fake.calls
    with pytest.raises(e2e.E2EError, match="foo"):
        e2e.e2e_codex(repo, Fake(drop="foo"), tmp_path / "h")


def test_cursor_skip_and_register(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _repo(tmp_path)
    fake = Fake()
    e2e.e2e_cursor(repo, fake, tmp_path, None)
    assert fake.calls == []
    assert "skipped" in capsys.readouterr().out
    e2e.e2e_cursor(repo, fake, tmp_path, "https://example.com/r.git")
    assert [c[3] for c in fake.calls] == ["add", "list", "remove"]


def test_cursor_remove_runs_on_failure(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def run(argv: list[str], env) -> str:
        calls.append(argv)
        return "other"

    with pytest.raises(e2e.E2EError):
        e2e.e2e_cursor(_repo(tmp_path), run, tmp_path, "u")
    assert calls[-1][3] == "remove"


def test_main_missing_binary_and_cursor(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = _repo(tmp_path)
    monkeypatch.setattr(e2e.shutil, "which", lambda _b: None)
    assert e2e.main(["codex", "--repo", str(repo)]) == 1
    monkeypatch.delenv("E2E_CURSOR_MARKETPLACE_URL", raising=False)
    assert e2e.main(["cursor", "--repo", str(repo)]) == 0


def test_main_claude_ok(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(e2e.shutil, "which", lambda _b: "/bin/claude")
    assert e2e.main(["claude", "--repo", str(_repo(tmp_path))], run=Fake()) == 0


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
    assert manifest["skills"] == "./skills/" and manifest["version"] == "1.0.0"
    mk = json.loads((repo / ".agents/plugins/marketplace.json").read_text())
    assert mk["plugins"][0]["source"] == {"source": "local", "path": "./plugins/foo"}


def test_codex_plugins_bad_catalog(tmp_path: Path) -> None:
    assert cp.main([], tmp_path) == 1


def test_repo_codex_manifests_are_current(repo_root: Path) -> None:
    assert cp.stale_files(repo_root) == []


def _fake_scan(monkeypatch: pytest.MonkeyPatch, payload: str, code: int = 0) -> None:
    monkeypatch.setattr(acs.shutil, "which", lambda _b: "/bin/ac")
    monkeypatch.setattr(
        acs.subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a, code, payload, "err"),
    )


def test_compat_scan_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_scan(
        monkeypatch,
        json.dumps(
            {"overallScore": 80, "maturity": "x", "recommendations": ["a", {"b": 1}]}
        ),
    )
    assert acs.main(["--min-score", "70"]) == 0
    assert acs.main(["--min-score", "90"]) == 1


def test_compat_scan_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_scan(monkeypatch, "{}")
    assert acs.main([]) == 1
    _fake_scan(monkeypatch, "[]")
    with pytest.raises(SystemExit):
        acs.main([])
    _fake_scan(monkeypatch, "", code=1)
    with pytest.raises(SystemExit):
        acs.main([])
    monkeypatch.setattr(acs.shutil, "which", lambda _b: None)
    with pytest.raises(SystemExit):
        acs.main([])
