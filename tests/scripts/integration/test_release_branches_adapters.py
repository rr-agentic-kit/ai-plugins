"""Hermetic tests for the real release_branches adapters.

Every other CLI test uses FakeGit/FakeGh. These execute ``GitRunner``,
``GhRunner`` and ``require_gh`` themselves: git runs against a throwaway repo,
gh is never spawned (``subprocess.run`` is stubbed), no network is touched.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

import release_branches as rb

_GIT_ENV = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
}


@pytest.fixture
def git_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in _GIT_ENV.items():
        monkeypatch.setenv(key, value)


@pytest.fixture
def git_repo(tmp_path: Path, git_env) -> Path:
    """A real repo on branch ``main`` with one commit."""
    root = tmp_path / "repo"
    root.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["commit", "-q", "--allow-empty", "-m", "seed"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    return root


@dataclass
class _Completed:
    returncode: int = 0
    stdout: str = ""
    stderr: str = ""


class _SubprocessRecorder:
    """Stand-in for ``subprocess.run`` that records calls and never spawns."""

    def __init__(self, result: _Completed | None = None) -> None:
        self.result = result or _Completed()
        self.calls: list[tuple[list[str], dict]] = []

    def __call__(self, cmd, **kwargs):
        self.calls.append((list(cmd), kwargs))
        return self.result


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> _SubprocessRecorder:
    rec = _SubprocessRecorder()
    monkeypatch.setattr(rb.subprocess, "run", rec)
    return rec


# --- GitRunner --------------------------------------------------------------


def test_git_runner_returns_real_output_without_trailing_newline(git_repo: Path):
    out = rb.GitRunner().run(["rev-parse", "--abbrev-ref", "HEAD"], cwd=git_repo)
    assert out == "main"


def test_git_runner_runs_in_resolved_cwd(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    messy = Path("..") / "repo" / ".." / "repo"
    out = rb.GitRunner().run(["rev-parse", "--abbrev-ref", "HEAD"], cwd=messy)
    assert out == "main"


def test_git_runner_builds_argv_with_dash_c_and_no_shell(
    tmp_path: Path, recorder: _SubprocessRecorder
):
    recorder.result = _Completed(stdout="abc\n\n")
    out = rb.GitRunner().run(
        ["ls-remote", "--heads", "origin", "release/*"], cwd=tmp_path
    )
    assert out == "abc"
    [(cmd, kwargs)] = recorder.calls
    assert cmd == [
        shutil.which("git"),
        "-C",
        str(tmp_path.resolve()),
        "ls-remote",
        "--heads",
        "origin",
        "release/*",
    ]
    assert kwargs["shell"] is False
    assert kwargs["check"] is False
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True


def test_git_runner_only_strips_trailing_newlines(
    tmp_path: Path, recorder: _SubprocessRecorder
):
    recorder.result = _Completed(stdout="  indented \nline2 \n")
    out = rb.GitRunner().run(["branch"], cwd=tmp_path)
    assert out == "  indented \nline2 "


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["config", "user.name"], "disallowed git subcommand"),
        (["fetch", "--upload-pack=evil", "origin"], "disallowed git flag"),
        (["fetch", "origin;rm"], "unsafe git argument"),
        ([], "empty git argv"),
    ],
    ids=["subcommand", "flag", "value", "empty"],
)
def test_git_runner_sanitizer_rejects_before_spawning(
    argv: list[str], message: str, tmp_path: Path, recorder: _SubprocessRecorder
):
    runner = rb.GitRunner()
    with pytest.raises(rb.GitError, match=message):
        runner.run(argv, cwd=tmp_path)
    assert recorder.calls == []


def test_git_runner_sanitizer_rejects_before_locating_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("PATH", str(tmp_path / "nowhere"))
    runner = rb.GitRunner()
    with pytest.raises(rb.GitError, match="disallowed git subcommand"):
        runner.run(["config", "user.name"], cwd=tmp_path)


def test_git_runner_nonzero_exit_raises_with_stderr(git_repo: Path):
    runner = rb.GitRunner()
    with pytest.raises(rb.GitError) as exc:
        runner.run(["rev-parse", "--verify", "refs/heads/nope"], cwd=git_repo)
    assert "fatal" in str(exc.value).lower()


def test_git_runner_nonzero_exit_without_output_reports_exit_code(git_repo: Path):
    runner = rb.GitRunner()
    with pytest.raises(rb.GitError) as exc:
        runner.run(
            ["rev-parse", "--verify", "--quiet", "refs/heads/nope"], cwd=git_repo
        )
    assert str(exc.value) == "git exited 1"


def test_git_runner_nonzero_exit_prefers_stderr_over_stdout(
    tmp_path: Path, recorder: _SubprocessRecorder
):
    recorder.result = _Completed(returncode=3, stdout="out\n", stderr="err\n")
    runner = rb.GitRunner()
    with pytest.raises(rb.GitError) as exc:
        runner.run(["branch"], cwd=tmp_path)
    assert str(exc.value) == "err"


def test_git_runner_nonzero_exit_falls_back_to_stdout(
    tmp_path: Path, recorder: _SubprocessRecorder
):
    recorder.result = _Completed(returncode=3, stdout="out\n", stderr="  \n")
    runner = rb.GitRunner()
    with pytest.raises(rb.GitError) as exc:
        runner.run(["branch"], cwd=tmp_path)
    assert str(exc.value) == "out"


def test_git_runner_missing_git_binary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recorder: _SubprocessRecorder
):
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    runner = rb.GitRunner()
    with pytest.raises(rb.GitError, match="git not found on PATH"):
        runner.run(["branch"], cwd=tmp_path)
    assert recorder.calls == []


# --- GhRunner ---------------------------------------------------------------


def test_gh_runner_without_repo_has_no_repo_flag(recorder: _SubprocessRecorder):
    rb.GhRunner().run(["pr", "list"])
    assert recorder.calls[0][0] == ["gh", "pr", "list"]


def test_gh_runner_inserts_default_repo_before_args(recorder: _SubprocessRecorder):
    rb.GhRunner("acme/widgets").run(["pr", "list"])
    assert recorder.calls[0][0] == ["gh", "--repo", "acme/widgets", "pr", "list"]


def test_gh_runner_call_repo_overrides_default(recorder: _SubprocessRecorder):
    rb.GhRunner("acme/widgets").run(["pr", "list"], repo="other/thing")
    assert recorder.calls[0][0] == ["gh", "--repo", "other/thing", "pr", "list"]


def test_gh_runner_call_repo_without_default(recorder: _SubprocessRecorder):
    rb.GhRunner().run(["pr", "list"], repo="other/thing")
    assert recorder.calls[0][0] == ["gh", "--repo", "other/thing", "pr", "list"]


def test_gh_runner_subprocess_options_and_newline_rstrip(
    recorder: _SubprocessRecorder,
):
    recorder.result = _Completed(stdout="  a\nb \n\n")
    out = rb.GhRunner().run(["api", "x"])
    assert out == "  a\nb "
    kwargs = recorder.calls[0][1]
    assert kwargs == {"capture_output": True, "text": True, "check": False}


def test_gh_runner_nonzero_exit_prefers_stderr(recorder: _SubprocessRecorder):
    recorder.result = _Completed(returncode=1, stdout="out\n", stderr="bad creds\n")
    runner = rb.GhRunner()
    with pytest.raises(rb.GhError) as exc:
        runner.run(["auth", "status"])
    assert str(exc.value) == "bad creds"


def test_gh_runner_nonzero_exit_falls_back_to_stdout(recorder: _SubprocessRecorder):
    recorder.result = _Completed(returncode=1, stdout="only out\n", stderr="")
    runner = rb.GhRunner()
    with pytest.raises(rb.GhError) as exc:
        runner.run(["auth", "status"])
    assert str(exc.value) == "only out"


def test_gh_runner_nonzero_exit_without_output_reports_exit_code(
    recorder: _SubprocessRecorder,
):
    recorder.result = _Completed(returncode=4)
    runner = rb.GhRunner()
    with pytest.raises(rb.GhError) as exc:
        runner.run(["auth", "status"])
    assert str(exc.value) == "gh exited 4"


# --- require_gh -------------------------------------------------------------


class _ScriptedGh(rb.GhRunner):
    def __init__(self, error: rb.GhError | None = None) -> None:
        super().__init__()
        self.error = error
        self.seen: list[list[str]] = []

    def run(self, args, *, repo=None):
        self.seen.append(list(args))
        if self.error is not None:
            raise self.error
        return ""


def test_require_gh_dies_when_gh_missing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.setattr(rb.shutil, "which", lambda name: None)
    gh = _ScriptedGh()
    with pytest.raises(SystemExit) as exc:
        rb.require_gh(gh)
    assert exc.value.code == 1
    assert capsys.readouterr().err == "release: gh not found on PATH\n"
    assert gh.seen == []


def test_require_gh_dies_when_not_authenticated(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.setattr(rb.shutil, "which", lambda name: f"/usr/bin/{name}")
    gh = _ScriptedGh(error=rb.GhError("not logged in"))
    with pytest.raises(SystemExit) as exc:
        rb.require_gh(gh, prog="custom")
    assert exc.value.code == 1
    assert capsys.readouterr().err == "custom: gh not authenticated (gh auth login)\n"
    assert gh.seen == [["auth", "status", "-h", "github.com"]]


def test_require_gh_succeeds_when_authenticated(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.setattr(rb.shutil, "which", lambda name: f"/usr/bin/{name}")
    gh = _ScriptedGh()
    assert rb.require_gh(gh) is None
    assert gh.seen == [["auth", "status", "-h", "github.com"]]
    assert capsys.readouterr().err == ""


def test_require_gh_with_real_runner_maps_failed_auth_without_real_gh(
    monkeypatch: pytest.MonkeyPatch,
    recorder: _SubprocessRecorder,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setattr(rb.shutil, "which", lambda name: f"/usr/bin/{name}")
    recorder.result = _Completed(returncode=1, stderr="not logged in")
    with pytest.raises(SystemExit):
        rb.require_gh(rb.GhRunner("acme/widgets"))
    assert recorder.calls[0][0] == [
        "gh",
        "--repo",
        "acme/widgets",
        "auth",
        "status",
        "-h",
        "github.com",
    ]
    assert "gh not authenticated" in capsys.readouterr().err
