"""Process-level tests for stdout/CLI contracts that CI workflows consume."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import SCRIPTS_DIR


def _run(script: str, *args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def _parse_kv(stdout: str) -> list[tuple[str, str]]:
    pairs = []
    for line in stdout.splitlines():
        key, sep, value = line.partition("=")
        assert sep == "=", f"not key=value: {line!r}"
        pairs.append((key, value))
    return pairs


def test_release_control_next_minor_emits_key_value_lines(mini_repo, tmp_path):
    root = mini_repo()
    result = _run(
        "ci_release_control.py",
        "next-minor",
        "--version",
        "0.1.0",
        "--repo",
        str(root),
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    assert _parse_kv(result.stdout) == [
        ("action", "next-minor"),
        ("version", "0.1.0"),
        ("next_version", "0.2.0"),
        ("next_branch", "release/0.2.0"),
    ]


def test_release_control_open_rejects_non_release_branch(mini_repo, tmp_path):
    root = mini_repo()
    before = (root / "pyproject.toml").read_text(encoding="utf-8")
    result = _run(
        "ci_release_control.py",
        "open",
        "--branch",
        "feat/x",
        "--repo",
        str(root),
        cwd=tmp_path,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert (root / "pyproject.toml").read_text(encoding="utf-8") == before


def test_print_prerelease_true_for_rc(tmp_path):
    out = tmp_path / "out"
    result = _run(
        "build_marketplace_zip.py",
        "--version",
        "0.1.0-rc-1",
        "--print-prerelease",
        "--output-dir",
        str(out),
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["prerelease=true"]
    assert not out.exists()


def test_print_prerelease_false_for_stable(tmp_path):
    out = tmp_path / "out"
    result = _run(
        "build_marketplace_zip.py",
        "--version",
        "0.1.0",
        "--print-prerelease",
        "--output-dir",
        str(out),
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["prerelease=false"]
    assert not out.exists()


def test_print_prerelease_invalid_version_fails_with_prefix(tmp_path):
    result = _run(
        "build_marketplace_zip.py",
        "--version",
        "bogus",
        "--print-prerelease",
        "--output-dir",
        str(tmp_path / "out"),
        cwd=tmp_path,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.startswith("build_marketplace_zip:")
    assert "bogus" in result.stderr
