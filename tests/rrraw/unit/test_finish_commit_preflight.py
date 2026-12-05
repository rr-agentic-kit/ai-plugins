"""Unit tests for s-git finish_commit_preflight."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[3]
    / "plugins"
    / "rrraw"
    / "skills"
    / "s-git"
    / "scripts"
)
sys.path.insert(0, str(SCRIPTS))

import finish_commit_preflight  # noqa: E402


def _git_init(path: Path, *, branch: str = "main") -> None:
    subprocess.run(
        ["git", "init", "-b", branch], cwd=path, check=True, capture_output=True
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "test"],
        cwd=path,
        check=True,
        capture_output=True,
    )


def _git_commit_empty(path: Path, message: str = "init") -> None:
    (path / "README.md").write_text("x\n", encoding="utf-8")
    subprocess.run(
        ["git", "add", "README.md"], cwd=path, check=True, capture_output=True
    )
    subprocess.run(
        ["git", "commit", "-m", message], cwd=path, check=True, capture_output=True
    )


@pytest.mark.parametrize(
    ("branch", "expected"),
    [
        ("main", "trunk"),
        ("master", "trunk"),
        ("release/0.2.0", "release"),
        ("feat/x", "other"),
    ],
)
def test_tip_class_for_branch(branch: str, expected: str) -> None:
    assert finish_commit_preflight.tip_class_for_branch(branch) == expected


def test_main_emits_divert_required_on_trunk(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git_init(tmp_path, branch="main")
    _git_commit_empty(tmp_path)
    rc = finish_commit_preflight.main(["--repo", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "branch=main" in out
    assert "tip_class=trunk" in out
    assert "divert_required=yes" in out


def test_main_emits_divert_required_on_release(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git_init(tmp_path, branch="release/0.2.0")
    _git_commit_empty(tmp_path)
    rc = finish_commit_preflight.main(["--repo", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "branch=release/0.2.0" in out
    assert "tip_class=release" in out
    assert "divert_required=yes" in out


def test_main_no_divert_on_feature(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git_init(tmp_path, branch="feat/x")
    _git_commit_empty(tmp_path)
    rc = finish_commit_preflight.main(["--repo", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "tip_class=other" in out
    assert "divert_required=no" in out


def test_hooks_likely_detects_husky(tmp_path: Path) -> None:
    _git_init(tmp_path)
    husky = tmp_path / ".husky"
    husky.mkdir()
    (husky / "pre-commit").write_text("#!/bin/sh\n", encoding="utf-8")
    assert finish_commit_preflight._hooks_likely(tmp_path) is True


def test_hooks_likely_detects_lefthook(tmp_path: Path) -> None:
    _git_init(tmp_path)
    (tmp_path / "lefthook.yml").write_text(
        "pre-commit:\n  commands: {}\n", encoding="utf-8"
    )
    assert finish_commit_preflight._hooks_likely(tmp_path) is True


def test_hooks_likely_detects_pre_commit_config(tmp_path: Path) -> None:
    _git_init(tmp_path)
    (tmp_path / ".pre-commit-config.yaml").write_text("repos: []\n", encoding="utf-8")
    assert finish_commit_preflight._hooks_likely(tmp_path) is True


def test_main_warn_when_many_staged_with_hooks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git_init(tmp_path)
    (tmp_path / ".husky").mkdir()
    (tmp_path / ".husky" / "pre-commit").write_text("#!/bin/sh\n", encoding="utf-8")
    for i in range(3):
        f = tmp_path / f"f{i}.txt"
        f.write_text("x\n", encoding="utf-8")
        subprocess.run(
            ["git", "add", f.name], cwd=tmp_path, check=True, capture_output=True
        )
    rc = finish_commit_preflight.main(
        ["--repo", str(tmp_path), "--warn-threshold", "2"]
    )
    out = capsys.readouterr().out
    assert rc == 0
    assert "status=ok" in out
    assert "staged_count=3" in out
    assert "hooks_likely=yes" in out
    assert "warn=yes" in out
