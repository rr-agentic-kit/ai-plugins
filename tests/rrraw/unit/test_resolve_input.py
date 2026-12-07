"""Unit tests for s-git resolve_input."""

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

import resolve_input  # noqa: E402


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init"], cwd=path, check=True, capture_output=True)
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


def test_merge_auto_alias() -> None:
    parsed = resolve_input.parse_tokens(["--auto-merge", "--target", "main"])
    assert parsed["task"] == "merge"
    assert parsed["effective"]["auto"] is True
    assert parsed["target"] == "main"
    assert parsed["stop"] is None


def test_conflicting_flags() -> None:
    parsed = resolve_input.parse_tokens(["--merge", "--clean"])
    assert parsed["stop"] == "CONFLICTING_FLAGS"


def test_new_branch_alone_keeps_default_commit() -> None:
    parsed = resolve_input.parse_tokens(["--new-branch"])
    assert parsed["effective"]["new_branch"] is True
    assert parsed["effective"]["commit"] is True
    assert parsed["stop"] is None


def test_new_branch_requires_commit_when_commit_default_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(resolve_input.DEFAULTS, "commit", False)
    parsed = resolve_input.parse_tokens(["--new-branch"])
    assert parsed["stop"] == "new_branch_requires_commit"


def test_commit_new_branch_shorthand() -> None:
    parsed = resolve_input.parse_tokens(["--commit-new-branch"])
    assert parsed["effective"]["commit"] is True
    assert parsed["effective"]["new_branch"] is True


def test_push_implies_commit() -> None:
    parsed = resolve_input.parse_tokens(["--push"])
    assert parsed["effective"]["push"] is True
    assert parsed["effective"]["commit"] is True


def test_manual_flips_auto() -> None:
    parsed = resolve_input.parse_tokens(["--manual", "--merge"])
    assert parsed["effective"]["auto"] is False
    assert parsed["task"] == "merge"


def test_no_conflicts_preflight(tmp_path: Path) -> None:
    _git_init(tmp_path)
    payload, err, _ = resolve_input.resolve_envelope(
        ["--fix-conflicts"], tmp_path, check_conflicts=True
    )
    assert err is None
    assert payload is not None
    assert payload["stop"] == "no_conflicts"
    assert payload["task"] == "conflict"


def test_main_emits_ok(capsys: pytest.CaptureFixture[str]) -> None:
    rc = resolve_input.main(["--skip-conflict-check", "--", "--merge", "--target", "x"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "status=ok" in out
    assert "task=merge" in out
    assert "target=x" in out
    assert "effective_auto=yes" in out
