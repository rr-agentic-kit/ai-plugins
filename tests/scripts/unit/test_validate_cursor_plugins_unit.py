"""Unit tests for validate_cursor_plugins error and helper paths."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from jsonschema import Draft7Validator

import validate_cursor_plugins as m


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _minimal_plugin_json(name: str = "foo", version: str = "1.0.0") -> dict[str, Any]:
    return {
        "name": name,
        "version": version,
        "description": "d",
    }


def _cursor_repo(
    root: Path,
    *,
    marketplace: dict[str, Any] | None = None,
    plugin_json: dict[str, Any] | None = None,
    source: str = "./plugins/foo",
) -> Path:
    plugins = (
        marketplace
        if marketplace is not None
        else {
            "name": "test",
            "plugins": [{"name": "foo", "source": source}],
        }
    )
    _write_json(root / ".cursor-plugin" / "marketplace.json", plugins)
    plugin_dir = root / "plugins" / "foo"
    plugin_dir.mkdir(parents=True, exist_ok=True)
    if plugin_json is not None:
        _write_json(plugin_dir / ".cursor-plugin" / "plugin.json", plugin_json)
    return root


def test_missing_cursor_marketplace(tmp_path: Path) -> None:
    assert m.validate(tmp_path) == [".cursor-plugin/marketplace.json not found"]


def test_marketplace_plugins_must_be_array(tmp_path: Path) -> None:
    _write_json(
        tmp_path / ".cursor-plugin" / "marketplace.json",
        {"name": "test", "plugins": "nope"},
    )
    errors = m.validate(tmp_path)
    assert "marketplace.json: plugins must be an array" in errors


def test_non_object_plugin_entry(tmp_path: Path) -> None:
    _write_json(
        tmp_path / ".cursor-plugin" / "marketplace.json",
        {"name": "test", "plugins": ["bad"]},
    )
    errors = m.validate(tmp_path)
    assert "marketplace plugin entry must be an object" in errors


def test_missing_source(tmp_path: Path) -> None:
    _write_json(
        tmp_path / ".cursor-plugin" / "marketplace.json",
        {"name": "test", "plugins": [{"name": "foo"}]},
    )
    errors = m.validate(tmp_path)
    assert 'Plugin "foo": missing source' in errors


def test_source_escapes_repo(tmp_path: Path) -> None:
    _cursor_repo(tmp_path, source="../outside", plugin_json=_minimal_plugin_json())
    errors = m.validate(tmp_path)
    assert any("source escapes repo" in e for e in errors)


def test_missing_source_directory(tmp_path: Path) -> None:
    _write_json(
        tmp_path / ".cursor-plugin" / "marketplace.json",
        {"name": "test", "plugins": [{"name": "foo", "source": "./plugins/missing"}]},
    )
    errors = m.validate(tmp_path)
    assert any("does not exist" in e for e in errors)


def test_missing_cursor_plugin_json(tmp_path: Path) -> None:
    root = _cursor_repo(tmp_path, plugin_json=None)
    (root / "plugins" / "foo").mkdir(parents=True, exist_ok=True)
    errors = m.validate(root)
    assert any("missing .cursor-plugin/plugin.json" in e for e in errors)


def test_marketplace_name_mismatch(tmp_path: Path) -> None:
    _cursor_repo(tmp_path, plugin_json=_minimal_plugin_json(name="other"))
    errors = m.validate(tmp_path)
    assert any("does not match plugin.json name" in e for e in errors)


def test_claude_missing_plugin_json(tmp_path: Path) -> None:
    _cursor_repo(tmp_path, plugin_json=_minimal_plugin_json())
    _write_json(
        tmp_path / ".claude-plugin" / "marketplace.json",
        {"name": "test", "plugins": [{"name": "foo", "source": "./plugins/foo"}]},
    )
    errors = m.validate(tmp_path)
    assert any("missing .claude-plugin/plugin.json" in e for e in errors)


def test_claude_name_mismatch(tmp_path: Path) -> None:
    _cursor_repo(tmp_path, plugin_json=_minimal_plugin_json())
    _write_json(
        tmp_path / ".claude-plugin" / "marketplace.json",
        {"name": "test", "plugins": [{"name": "foo", "source": "./plugins/foo"}]},
    )
    _write_json(
        tmp_path / "plugins" / "foo" / ".claude-plugin" / "plugin.json",
        _minimal_plugin_json(name="other"),
    )
    errors = m.validate(tmp_path)
    assert any("Claude marketplace name does not match" in e for e in errors)


def test_manifest_versions_differ(tmp_path: Path) -> None:
    _cursor_repo(tmp_path, plugin_json=_minimal_plugin_json(version="1.0.0"))
    _write_json(
        tmp_path / "plugins" / "foo" / ".claude-plugin" / "plugin.json",
        _minimal_plugin_json(version="2.0.0"),
    )
    errors = m.validate(tmp_path)
    assert any("manifest versions differ" in e for e in errors)
    assert any("2.0.0" in e for e in errors)


def test_forbidden_ref_skill_basename(tmp_path: Path) -> None:
    _cursor_repo(tmp_path, plugin_json=_minimal_plugin_json())
    skill = tmp_path / "plugins" / "foo" / "skills" / "s" / "SKILL.md"
    skill.parent.mkdir(parents=True, exist_ok=True)
    skill.write_text("# S\n", encoding="utf-8")
    bad = skill.parent / "refs" / "skill.md"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_text("# bad\n", encoding="utf-8")
    errors = m.validate(tmp_path)
    assert any("forbidden refs/**/skill.md" in e for e in errors)


def test_forbidden_ref_paths_without_plugins_dir(tmp_path: Path) -> None:
    assert m._forbidden_ref_skill_paths(tmp_path) == []


def test_format_errors_additional_properties() -> None:
    schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "type": "object",
        "properties": {"name": {"type": "string"}},
        "additionalProperties": False,
    }
    validator = Draft7Validator(schema)
    lines = m._format_errors(validator, {"name": "x", "extra": 1})
    assert lines
    assert any("extra" in line for line in lines)


def test_format_errors_type_mismatch() -> None:
    schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "type": "object",
        "properties": {"plugins": {"type": "array"}},
        "required": ["plugins"],
    }
    validator = Draft7Validator(schema)
    lines = m._format_errors(validator, {"plugins": "nope"})
    assert lines


def test_marketplace_schema_failure(tmp_path: Path) -> None:
    _write_json(tmp_path / ".cursor-plugin" / "marketplace.json", {"plugins": []})
    errors = m.validate(tmp_path)
    assert any("marketplace.json schema validation failed" in e for e in errors)


def test_main_success(capsys: pytest.CaptureFixture[str]) -> None:
    with patch.object(m, "validate", return_value=[]):
        assert m.main() == 0
    assert "validated successfully" in capsys.readouterr().out


def test_main_failure(capsys: pytest.CaptureFixture[str]) -> None:
    with patch.object(m, "validate", return_value=["boom", "two"]):
        assert m.main() == 1
    err = capsys.readouterr().err
    assert "boom" in err
    assert "2 error(s)" in err
