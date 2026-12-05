"""Unit tests for validate_plugin_versions (mocked main paths)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from conftest import m


def test_main_returns_0_when_aligned(capsys):
    with patch.object(
        m,
        "collect_versions",
        return_value={"a": "1.0.0", "b": "1.0.0"},
    ):
        assert m.main() == 0
    out = capsys.readouterr()
    assert "version alignment ok: 1.0.0" in out.out


_MISMATCHED = {
    "pyproject.toml [project].version": "1.0.0",
    "plugins/foo/.cursor-plugin/plugin.json": "2.0.0",
}


def test_main_returns_1_on_mismatch(capsys):
    with patch.object(m, "collect_versions", return_value=_MISMATCHED):
        rc = m.main()
    assert rc == 1, "mismatched versions must exit 1"
    assert capsys.readouterr().out == "", "mismatch report belongs on stderr only"


@pytest.mark.parametrize(
    "fragment",
    [
        pytest.param("version mismatch", id="header"),
        pytest.param("pyproject.toml [project].version: 1.0.0", id="pyproject-line"),
        pytest.param(
            "plugins/foo/.cursor-plugin/plugin.json: 2.0.0", id="manifest-line"
        ),
        pytest.param("expected one version, found: 1.0.0, 2.0.0", id="summary"),
    ],
)
def test_main_mismatch_stderr_contains(capsys, fragment: str):
    with patch.object(m, "collect_versions", return_value=_MISMATCHED):
        m.main()
    err = capsys.readouterr().err
    assert fragment in err, f"stderr missing {fragment!r}: {err!r}"


def test_main_returns_1_on_json_decode_error(capsys):
    with patch.object(
        m,
        "collect_versions",
        side_effect=json.JSONDecodeError("msg", "doc", 0),
    ):
        assert m.main() == 1
    assert "validate_plugin_versions:" in capsys.readouterr().err


def test_main_returns_1_on_value_error(capsys):
    with patch.object(
        m,
        "collect_versions",
        side_effect=ValueError("missing version in foo"),
    ):
        assert m.main() == 1
    assert "validate_plugin_versions: missing version in foo" in capsys.readouterr().err


def test_read_manifest_version_missing_key(tmp_path: Path):
    manifest = tmp_path / "plugin.json"
    manifest.write_text('{"name": "foo"}', encoding="utf-8")
    with pytest.raises(ValueError, match="missing version"):
        m._read_manifest_version(manifest)


def test_read_pyproject_version_missing_key(tmp_path: Path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "x"\n', encoding="utf-8")
    with pytest.raises(ValueError, match=r"missing \[project\]\.version"):
        m._read_pyproject_version(pyproject)


def test_plugin_dirs_empty_plugins_dir_exits(tmp_path: Path):
    (tmp_path / "plugins").mkdir()
    with pytest.raises(SystemExit, match="no plugin directories under"):
        m._plugin_dirs(tmp_path)


def test_plugin_dirs_filters_hidden_dirs_and_files_and_sorts(tmp_path: Path):
    plugins = tmp_path / "plugins"
    plugins.mkdir()
    for name in ("zeta", "alpha", ".hidden"):
        (plugins / name).mkdir()
    (plugins / "README.md").write_text("not a plugin\n", encoding="utf-8")
    assert m._plugin_dirs(tmp_path) == [plugins / "alpha", plugins / "zeta"]
