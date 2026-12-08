"""Unit tests for base ranking and the resolve-base command."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[3]
    / "plugins"
    / "rrraw"
    / "skills"
    / "s-ci"
    / "scripts"
)
sys.path.insert(0, str(SCRIPTS))

import gitutil  # noqa: E402
import resolve_base  # noqa: E402
from errors import GhError  # noqa: E402
from forge import Remote  # noqa: E402


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(cwd: Path, name: str) -> None:
    (cwd / name).write_text(f"{name}\n", encoding="utf-8")
    _git(cwd, "add", name)
    _git(cwd, "commit", "-m", name)


def _branch(cwd: Path, name: str, *files: str, push: bool = True) -> None:
    _git(cwd, "checkout", "-b", name)
    for file in files:
        _commit(cwd, file)
    if push:
        _git(cwd, "push", "-u", "origin", name)


@pytest.fixture
def work(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    remote = tmp_path / "remote.git"
    clone = tmp_path / "work"
    _git(tmp_path, "init", "--bare", str(remote))
    _git(tmp_path, "clone", str(remote), str(clone))
    _git(clone, "config", "user.email", "test@example.com")
    _git(clone, "config", "user.name", "test")
    _branch(clone, "main", "root")
    monkeypatch.chdir(clone)
    monkeypatch.setattr(resolve_base, "_open_request_target", lambda _branch: None)
    return clone


def _resolve(
    capsys: pytest.CaptureFixture[str], base: str | None = None
) -> dict[str, object]:
    capsys.readouterr()
    resolve_base._handler(argparse.Namespace(base=base))
    return json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("push_feature", [False, True])
def test_advanced_release_is_still_the_base(
    work: Path, capsys: pytest.CaptureFixture[str], push_feature: bool
) -> None:
    _branch(work, "release/1", "r1")
    fork = _git(work, "rev-parse", "HEAD")
    _branch(work, "feature/x", "x1", push=push_feature)
    _git(work, "checkout", "release/1")
    _commit(work, "r2")
    _git(work, "push")
    _git(work, "checkout", "feature/x")

    result = _resolve(capsys)["result"]

    assert result == {
        "base_branch": "release/1",
        "base_ref": "origin/release/1",
        "merge_base": fork,
        "source": "detected",
    }


def test_on_release_branch_uses_its_own_remote(
    work: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _branch(work, "release/1", "r1")
    pushed = _git(work, "rev-parse", "HEAD")
    _commit(work, "unpushed")

    result = _resolve(capsys)["result"]

    assert result["base_ref"] == "origin/release/1"
    assert result["merge_base"] == pushed
    assert result["source"] == "self"


def test_trunk_beats_release_forked_at_same_point(work: Path) -> None:
    _branch(work, "release/1", "r1")
    _git(work, "checkout", "main")
    _branch(work, "feature/x", "x1", push=False)

    assert gitutil.resolve_pr_base() == "main"


def test_diverged_sibling_is_not_a_base(work: Path) -> None:
    _branch(work, "feature/x", "x1", "x2", push=False)
    _branch(work, "feature/sibling", "s1")
    _git(work, "checkout", "feature/x")

    assert gitutil.resolve_pr_base() == "main"


def test_explicit_beats_pull_request(
    work: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _branch(work, "release/1", "r1")
    _branch(work, "feature/x", "x1", push=False)
    monkeypatch.setattr(resolve_base, "_open_request_target", lambda _branch: "main")

    assert _resolve(capsys)["result"]["source"] == "pr"
    assert _resolve(capsys)["result"]["base_branch"] == "main"
    explicit = _resolve(capsys, "origin/release/1")["result"]
    assert (explicit["base_branch"], explicit["source"]) == ("release/1", "explicit")


def test_unknown_explicit_base_fails(
    work: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    envelope = _resolve(capsys, "nope")

    assert envelope["ok"] is False
    assert envelope["error"]["code"] == "git_error"


def test_trunk_source_when_no_candidate(
    work: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _branch(work, "feature/x", "x1", push=False)
    monkeypatch.setattr(
        resolve_base, "closest_origin_base", lambda *, exclude_short: None
    )

    assert _resolve(capsys)["result"]["source"] == "trunk"


class _FakeGh:
    def __init__(self, reply: str | Exception) -> None:
        self.reply = reply

    def cli(self, args: list[str]) -> str:
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ('{"state": "OPEN", "baseRefName": "release/1"}', "release/1"),
        ('{"state": "MERGED", "baseRefName": "release/1"}', None),
        (GhError("no pull requests found"), None),
        ("not json", None),
    ],
)
def test_github_target_lookup(
    monkeypatch: pytest.MonkeyPatch, reply: str | Exception, expected: str | None
) -> None:
    monkeypatch.setattr(
        resolve_base, "detect", lambda: Remote("github", "github.com", "o", "r")
    )
    monkeypatch.setattr(resolve_base, "default_gh", lambda: _FakeGh(reply))

    assert resolve_base._open_request_target("feature/x") == expected


@pytest.mark.parametrize(
    ("mrs", "expected"), [([{"target_branch": "release/1"}], "release/1"), ([], None)]
)
def test_gitlab_target_lookup(
    monkeypatch: pytest.MonkeyPatch,
    mrs: list[dict[str, str]],
    expected: str | None,
) -> None:
    monkeypatch.setattr(
        resolve_base, "detect", lambda: Remote("gitlab", "gitlab.com", "o", "r")
    )
    monkeypatch.setattr(resolve_base, "default_glab", lambda: object())
    monkeypatch.setattr(resolve_base, "opened_mrs_for_branch", lambda _c, _b: mrs)

    assert resolve_base._open_request_target("feature/x") == expected
