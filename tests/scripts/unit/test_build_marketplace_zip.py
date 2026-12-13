"""Unit tests for build_marketplace_zip."""

from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

import pytest

import build_marketplace_zip as bmz


def _write_marketplace(root: Path, plugin_names: list[str]) -> None:
    catalog = {
        "name": "ai-plugins",
        "plugins": [{"name": n, "source": f"plugins/{n}"} for n in plugin_names],
    }
    for sub in (".cursor-plugin", ".claude-plugin"):
        path = root / sub / "marketplace.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(catalog), encoding="utf-8")


def _mini_release_repo(tmp_path: Path, *, version: str = "1.2.3") -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    root.joinpath("pyproject.toml").write_text(
        f'[project]\nname = "test"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    root.joinpath("README.md").write_text("# test\n", encoding="utf-8")
    root.joinpath("tests").mkdir()
    root.joinpath("tests", "noise.py").write_text("x = 1\n", encoding="utf-8")
    _write_marketplace(root, ["alpha", "beta"])
    for name in ("alpha", "beta"):
        plugin = root / "plugins" / name
        plugin.mkdir(parents=True)
        manifest = plugin / ".cursor-plugin" / "plugin.json"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(
            json.dumps({"name": name, "version": version}),
            encoding="utf-8",
        )
        (plugin / "SKILL.md").write_text(f"# {name}\n", encoding="utf-8")
    return root


def test_zip_output_name_and_top_dir():
    assert bmz.zip_output_name("0.0.6-rc-27") == "ai-plugins-0.0.6-rc-27.zip"
    assert bmz.zip_archive_top_dir("1.0.0") == "ai-plugins-1.0.0"


def test_is_prerelease_version():
    assert bmz.is_prerelease_version("0.0.6-rc-27") is True
    assert bmz.is_prerelease_version("1.0.0") is False


def test_release_staging_paths_excludes_tests_and_lists_plugins(tmp_path: Path):
    root = _mini_release_repo(tmp_path)
    rels = {p.as_posix() for p in bmz.release_staging_paths(root)}
    assert "README.md" in rels
    assert "plugins/alpha/SKILL.md" in rels
    assert not any(p.startswith("tests/") for p in rels)
    assert bmz.catalog_plugin_names(root) == ["alpha", "beta"]


def test_build_marketplace_zip_contents(tmp_path: Path):
    root = _mini_release_repo(tmp_path, version="2.0.0")
    out = tmp_path / "dist"
    archive = bmz.build_marketplace_zip(root, out)
    assert archive.name == "ai-plugins-2.0.0.zip"
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
    assert "ai-plugins-2.0.0/README.md" in names
    assert "ai-plugins-2.0.0/plugins/alpha/SKILL.md" in names
    assert not any(n.startswith("ai-plugins-2.0.0/tests/") for n in names)


def test_build_marketplace_zip_matches_catalog_on_real_repo(repo_root: Path):
    catalog = bmz.catalog_plugin_names(repo_root)
    plugin_tops = {
        p.parts[1]
        for p in bmz.release_staging_paths(repo_root)
        if len(p.parts) >= 2
        and p.parts[0] == "plugins"
        and (repo_root / "plugins" / p.parts[1]).is_dir()
    }
    assert plugin_tops == set(catalog)


def test_build_marketplace_zip_real_repo_excludes_monorepo_tests(
    repo_root: Path, tmp_path: Path
):
    version = bmz.read_pyproject_version(repo_root / "pyproject.toml")
    top = bmz.zip_archive_top_dir(version)
    archive = bmz.build_marketplace_zip(repo_root, tmp_path / "out")
    assert archive.parent == (tmp_path / "out").resolve()
    with zipfile.ZipFile(archive) as zf:
        assert not any(name.startswith(f"{top}/tests/") for name in zf.namelist())


def test_build_marketplace_zip_version_override_wins_over_pyproject(tmp_path: Path):
    root = _mini_release_repo(tmp_path, version="1.2.3")
    archive = bmz.build_marketplace_zip(root, tmp_path / "out", version="9.9.9-rc-1")
    assert archive.name == "ai-plugins-9.9.9-rc-1.zip"
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
    assert names
    assert all(n.startswith("ai-plugins-9.9.9-rc-1/") for n in names)
    assert not any("ai-plugins-1.2.3" in n for n in names)


def test_catalog_plugin_missing_dir_raises(tmp_path: Path):
    root = _mini_release_repo(tmp_path)
    shutil.rmtree(root / "plugins" / "alpha")
    with pytest.raises(FileNotFoundError, match="plugins/alpha"):
        bmz.release_staging_paths(root)


def test_release_staging_paths_includes_root_catalogs_and_docs(tmp_path: Path):
    root = _mini_release_repo(tmp_path)
    (root / "LICENSE").write_text("MIT\n", encoding="utf-8")
    (root / "INSTALL.md").write_text("# install\n", encoding="utf-8")
    rels = {p.as_posix() for p in bmz.release_staging_paths(root)}
    assert ".cursor-plugin/marketplace.json" in rels
    assert ".claude-plugin/marketplace.json" in rels
    assert {"LICENSE", "README.md", "INSTALL.md"} <= rels
    assert "INSTALL-AI.md" not in rels


def test_release_staging_paths_skips_missing_marketplace_dir_and_docs(
    tmp_path: Path,
):
    root = _mini_release_repo(tmp_path)
    shutil.rmtree(root / ".claude-plugin")
    root.joinpath("README.md").unlink()
    rels = {p.as_posix() for p in bmz.release_staging_paths(root)}
    assert not any(p.startswith(".claude-plugin/") for p in rels)
    assert ".cursor-plugin/marketplace.json" in rels
    assert "README.md" not in rels
    assert "plugins/alpha/SKILL.md" in rels


@pytest.mark.parametrize(
    ("rel", "expected"),
    [
        ("plugins/a/__pycache__/x.pyc", True),
        ("plugins/a/.pytest_cache/x", True),
        (".git/config", True),
        ("plugins/a/.git/HEAD", True),
        ("plugins/a/.env", True),
        ("plugins/a/.hidden/file.txt", True),
        ("plugins/a/.mypy_cache/x", True),
        ("plugins/a/.ruff_cache/x", True),
        (".cursor-plugin/marketplace.json", False),
        (".claude-plugin/marketplace.json", False),
        ("plugins/a/.cursor-plugin/plugin.json", False),
        ("plugins/a/.claude-plugin/plugin.json", False),
        ("plugins/a/.codex-plugin/plugin.json", False),
        ("plugins/a/.antigravity-plugin/plugin.json", False),
        ("plugins/a/.venv/bin/python", True),
        ("plugins/a/SKILL.md", False),
    ],
)
def test_should_skip_path(rel: str, expected: bool):
    assert bmz._should_skip_path(Path(rel)) is expected


def test_release_zip_omits_excluded_names_but_keeps_plugin_manifests(tmp_path: Path):
    root = _mini_release_repo(tmp_path)
    alpha = root / "plugins" / "alpha"
    leaks = [
        alpha / "__pycache__" / "x.pyc",
        alpha / ".pytest_cache" / "README.md",
        alpha / ".git" / "HEAD",
        alpha / ".env",
        alpha / ".secret_dir" / "k.txt",
    ]
    for leak in leaks:
        leak.parent.mkdir(parents=True, exist_ok=True)
        leak.write_text("leak\n", encoding="utf-8")
    (alpha / ".claude-plugin").mkdir()
    (alpha / ".claude-plugin" / "plugin.json").write_text("{}", encoding="utf-8")
    (alpha / ".antigravity-plugin").mkdir()
    (alpha / ".antigravity-plugin" / "plugin.json").write_text("{}", encoding="utf-8")
    (root / ".agents").mkdir()
    (root / ".agents" / "plugins.json").write_text("{}", encoding="utf-8")

    archive = bmz.build_marketplace_zip(root, tmp_path / "out")
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
    joined = "\n".join(names)
    for banned in ("__pycache__", ".pytest_cache", "/.git/", ".env", ".secret_dir"):
        assert banned not in joined
    assert any(n.endswith("plugins/alpha/.cursor-plugin/plugin.json") for n in names)
    assert any(n.endswith("plugins/alpha/.claude-plugin/plugin.json") for n in names)
    assert any(
        n.endswith("plugins/alpha/.antigravity-plugin/plugin.json") for n in names
    )
    assert any(n.endswith(".agents/plugins.json") for n in names)


@pytest.mark.parametrize(
    "content", ['[project]\nname = "x"\n', '[project]\nversion = "  "\n']
)
def test_read_pyproject_version_missing_or_blank_raises(tmp_path: Path, content: str):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=r"missing \[project\].version"):
        bmz.read_pyproject_version(pyproject)


def test_catalog_plugin_names_missing_file_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="missing marketplace catalog"):
        bmz.catalog_plugin_names(tmp_path)


@pytest.mark.parametrize(
    ("payload", "match"),
    [
        ({}, "no plugins in"),
        ({"plugins": []}, "no plugins in"),
        ({"plugins": "alpha"}, "no plugins in"),
        ({"plugins": ["alpha"]}, "invalid plugin entry"),
        ({"plugins": [{"source": "plugins/x"}]}, "missing name"),
        ({"plugins": [{"name": "  "}]}, "missing name"),
        ({"plugins": [{"name": 3}]}, "missing name"),
    ],
)
def test_catalog_plugin_names_invalid_payload_raises(
    tmp_path: Path, payload: dict, match: str
):
    path = tmp_path / ".cursor-plugin" / "marketplace.json"
    path.parent.mkdir()
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match=match):
        bmz.catalog_plugin_names(tmp_path)


def test_is_prerelease_version_invalid_raises():
    with pytest.raises(ValueError, match="invalid version 'not-a-version'"):
        bmz.is_prerelease_version("not-a-version")


def _cli(root: Path, out: Path, *extra: str) -> list[str]:
    return ["--repo-root", str(root), "--output-dir", str(out), *extra]


@pytest.mark.parametrize(
    ("version", "flag"),
    [("0.1.0-rc-3", "true"), ("0.1.0", "false")],
)
def test_main_print_prerelease_flag_and_no_archive(
    tmp_path: Path, capsys, version: str, flag: str
):
    root = _mini_release_repo(tmp_path)
    out = tmp_path / "out"
    rc = bmz.main(_cli(root, out, "--print-prerelease", "--version", version))
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == f"prerelease={flag}\n"
    assert not out.exists(), "--print-prerelease must not build or create output dir"


def test_main_print_prerelease_defaults_to_pyproject_version(tmp_path: Path, capsys):
    root = _mini_release_repo(tmp_path, version="3.0.0-rc-1")
    rc = bmz.main(_cli(root, tmp_path / "out", "--print-prerelease"))
    assert rc == 0
    assert capsys.readouterr().out == "prerelease=true\n"


def test_main_builds_archive_with_pyproject_version_and_prints_path(
    tmp_path: Path, capsys
):
    root = _mini_release_repo(tmp_path, version="4.5.6")
    out = tmp_path / "out"
    rc = bmz.main(_cli(root, out))
    captured = capsys.readouterr()
    archive = out.resolve() / "ai-plugins-4.5.6.zip"
    assert rc == 0
    assert captured.out.strip() == str(archive)
    assert archive.is_file()
    with zipfile.ZipFile(archive) as zf:
        assert "ai-plugins-4.5.6/plugins/alpha/SKILL.md" in zf.namelist()


def test_main_version_flag_overrides_pyproject_in_archive_name(tmp_path: Path, capsys):
    root = _mini_release_repo(tmp_path, version="1.0.0")
    out = tmp_path / "out"
    rc = bmz.main(_cli(root, out, "--version", "7.7.7"))
    assert rc == 0
    assert capsys.readouterr().out.strip() == str(
        out.resolve() / "ai-plugins-7.7.7.zip"
    )
    assert sorted(p.name for p in out.iterdir()) == ["ai-plugins-7.7.7.zip"]


def test_main_invalid_version_with_print_prerelease_returns_1(tmp_path: Path, capsys):
    root = _mini_release_repo(tmp_path)
    rc = bmz.main(
        _cli(root, tmp_path / "out", "--print-prerelease", "--version", "nope")
    )
    captured = capsys.readouterr()
    assert rc == 1
    assert captured.err.startswith("build_marketplace_zip: invalid version 'nope'")
    assert captured.out == ""


def test_main_missing_catalog_returns_1_and_builds_nothing(tmp_path: Path, capsys):
    root = _mini_release_repo(tmp_path)
    (root / ".cursor-plugin" / "marketplace.json").unlink()
    out = tmp_path / "out"
    rc = bmz.main(_cli(root, out))
    captured = capsys.readouterr()
    assert rc == 1
    assert captured.err.startswith("build_marketplace_zip: missing marketplace catalog")
    assert captured.out == ""
    assert not list(out.glob("*.zip"))


def test_main_missing_pyproject_returns_1(tmp_path: Path, capsys):
    root = _mini_release_repo(tmp_path)
    (root / "pyproject.toml").unlink()
    rc = bmz.main(_cli(root, tmp_path / "out"))
    assert rc == 1
    assert capsys.readouterr().err.startswith("build_marketplace_zip: ")
