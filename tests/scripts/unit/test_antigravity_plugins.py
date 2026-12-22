"""Unit tests for scripts/antigravity_plugins.py."""

from __future__ import annotations

import json
from pathlib import Path

import antigravity_plugins as ap


def _mini_catalog(tmp_path: Path, plugins=("context-eng-hero", "humanizer")) -> Path:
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
        claude_dir = tmp_path / "plugins" / p / ".claude-plugin"
        claude_dir.mkdir(parents=True)
        (claude_dir / "plugin.json").write_text(
            json.dumps(
                {
                    "name": p,
                    "version": "1.2.3",
                    "description": f"desc {p}",
                    "license": "Unlicense",
                    "author": {"name": "github.com/rubenlr"},
                }
            ),
            encoding="utf-8",
        )
        cursor_dir = tmp_path / "plugins" / p / ".cursor-plugin"
        cursor_dir.mkdir(parents=True)
        (cursor_dir / "plugin.json").write_text(
            json.dumps(
                {
                    "name": p,
                    "displayName": p.title(),
                    "version": "1.2.3",
                    "keywords": ["alpha", "beta"],
                }
            ),
            encoding="utf-8",
        )
        assets_dir = tmp_path / "plugins" / p / "assets"
        assets_dir.mkdir(parents=True)
        (assets_dir / "logo.svg").write_text("<svg/>", encoding="utf-8")
    return tmp_path


def test_generate_and_check(tmp_path: Path) -> None:
    repo = _mini_catalog(tmp_path)
    assert ap.main(["--check"], repo) == 1
    assert ap.main([], repo) == 0
    assert ap.main(["--check"], repo) == 0

    catalog = json.loads((repo / ".agents/plugins.json").read_text(encoding="utf-8"))
    assert catalog == {
        "entries": [
            {"path": "plugins", "include_only": ["context-eng-hero", "humanizer"]}
        ]
    }
    manifest = json.loads(
        (repo / "plugins/context-eng-hero/.antigravity-plugin/plugin.json").read_text(
            encoding="utf-8"
        )
    )
    assert manifest["name"] == "context-eng-hero"
    assert manifest["version"] == "1.2.3"
    assert manifest["logo"] == "assets/logo.svg"
    assert len(manifest["suggestedPrompts"]) == 3
    assert manifest["keywords"] == ["alpha", "beta"]


def test_validate_cli_allows_known_multi_tool_warnings(tmp_path: Path) -> None:
    repo = _mini_catalog(tmp_path, plugins=("context-eng-hero",))
    (repo / "plugins" / "context-eng-hero" / "hooks.json").write_text(
        "{}", encoding="utf-8"
    )
    assert ap.main([], repo) == 0

    def fake_agy(_argv: list[str]) -> tuple[int, str, str]:
        payload = {
            "manifest": ".antigravity-plugin/plugin.json",
            "findings": [
                {"severity": "warning", "file": "AGENTS.md", "message": "ignored"},
                {"severity": "warning", "file": "hooks/hooks.json", "message": "root"},
            ],
        }
        return 0, json.dumps(payload), ""

    assert ap.main(["--check", "--validate-cli"], repo, run=fake_agy) == 0


def test_validate_cli_rejects_errors_and_unexpected_warnings(tmp_path: Path) -> None:
    repo = _mini_catalog(tmp_path, plugins=("humanizer",))
    assert ap.main([], repo) == 0

    def bad_warning(_argv: list[str]) -> tuple[int, str, str]:
        payload = {
            "manifest": ".antigravity-plugin/plugin.json",
            "findings": [
                {
                    "severity": "warning",
                    "file": "hooks/hooks.json",
                    "message": "no root hooks.json",
                }
            ],
        }
        return 0, json.dumps(payload), ""

    assert ap.main(["--check", "--validate-cli"], repo, run=bad_warning) == 1

    def hard_error(_argv: list[str]) -> tuple[int, str, str]:
        payload = {
            "manifest": ".antigravity-plugin/plugin.json",
            "findings": [
                {"severity": "error", "file": "plugin.json", "message": "broken"}
            ],
        }
        return 1, json.dumps(payload), ""

    assert ap.main(["--check", "--validate-cli"], repo, run=hard_error) == 1


def test_validate_cli_handles_invalid_json_and_empty_stdout(tmp_path: Path) -> None:
    repo = _mini_catalog(tmp_path, plugins=("humanizer",))
    assert ap.main([], repo) == 0
    assert (
        ap.main(
            ["--check", "--validate-cli"],
            repo,
            run=lambda _a: (1, "", "boom"),
        )
        == 1
    )
    assert (
        ap.main(
            ["--check", "--validate-cli"],
            repo,
            run=lambda _a: (0, "{bad", ""),
        )
        == 1
    )


def test_bad_catalog_returns_1(tmp_path: Path) -> None:
    assert ap.main([], tmp_path) == 1


def test_repo_antigravity_manifests_are_current(repo_root: Path) -> None:
    assert ap.stale_files(repo_root) == []
