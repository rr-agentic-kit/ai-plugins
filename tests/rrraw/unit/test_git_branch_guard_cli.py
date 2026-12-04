"""CLI/hook-layer tests for git_branch_guard_script (in-process, fail-open guards)."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from git_branch_guard_script import git_state, hook
from git_branch_guard_script.cli import main, run_hook_mode
from git_branch_guard_script.git_state import is_protected_branch, resolve_branch
from git_branch_guard_script.hook import (
    _extract_command,
    build_block_message,
    emit_deny_payload,
    parse_hook_payload,
    run_hook,
)


def _git(cmd: list[str], cwd: Path) -> None:
    subprocess.run(
        ["git", *cmd], cwd=str(cwd), capture_output=True, text=True, check=True
    )


@pytest.fixture()
def master_repo(tmp_path: Path) -> Path:
    _git(["init", "-b", "master", "."], tmp_path)
    _git(["config", "user.email", "test@example.com"], tmp_path)
    _git(["config", "user.name", "Test"], tmp_path)
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    _git(["add", "README.md"], tmp_path)
    _git(["commit", "-m", "init"], tmp_path)
    return tmp_path


class _BrokenStdin:
    def read(self) -> str:
        raise OSError("stdin closed")


def _set_stdin(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(text))


def _completed(returncode: int, stdout: str) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["git"], returncode=returncode, stdout=stdout, stderr=""
    )


# --- cli.run_hook_mode ---


def test_run_hook_mode_cursor_deny_written_with_trailing_newline(
    master_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    payload = {"command": "git commit -m x", "cwd": str(master_repo)}
    _set_stdin(monkeypatch, json.dumps(payload))

    code = run_hook_mode("cursor")

    expected = json.dumps(
        emit_deny_payload("cursor", build_block_message("master", "commit"))
    )
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == expected + "\n"
    assert captured.err == ""


def test_run_hook_mode_claude_deny_shape(
    master_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": "git merge feat/x"},
        "cwd": str(master_repo),
    }
    _set_stdin(monkeypatch, json.dumps(payload))

    code = run_hook_mode("claude")

    out = capsys.readouterr().out
    assert code == 0
    assert out.endswith("}\n")
    assert json.loads(out) == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": build_block_message("master", "merge"),
        }
    }


def test_run_hook_mode_does_not_double_newline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(hook, "run_hook", lambda **_: '{"k": 1}\n')
    _set_stdin(monkeypatch, "{}")

    code = run_hook_mode("cursor")

    assert code == 0
    assert capsys.readouterr().out == '{"k": 1}\n'


def test_run_hook_mode_silent_when_branch_not_protected(
    master_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _git(["switch", "-c", "feat/x"], master_repo)
    payload = {"command": "git commit -m x", "cwd": str(master_repo)}
    _set_stdin(monkeypatch, json.dumps(payload))

    code = run_hook_mode("cursor")

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == ""
    assert captured.err == ""


def test_run_hook_mode_stdin_oserror_returns_zero_silently(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", _BrokenStdin())

    code = run_hook_mode("claude")

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == ""
    assert captured.err == ""


def test_run_hook_mode_run_hook_exception_fails_open(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(**_: Any) -> str:
        raise RuntimeError("boom")

    monkeypatch.setattr(hook, "run_hook", boom)
    _set_stdin(monkeypatch, "{}")

    code = run_hook_mode("cursor")

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == ""
    assert captured.err == ""


def test_main_dispatches_to_run_hook_mode(
    master_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    payload = {"command": "git reset --hard", "cwd": str(master_repo)}
    _set_stdin(monkeypatch, json.dumps(payload))

    code = main(["--hook", "--runtime", "cursor"])

    expected = json.dumps(
        emit_deny_payload("cursor", build_block_message("master", "reset"))
    )
    assert code == 0
    assert capsys.readouterr().out == expected + "\n"


def test_main_requires_runtime(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--hook"])
    assert exc.value.code == 2
    assert "--runtime" in capsys.readouterr().err


# --- hook.parse_hook_payload / _extract_command / run_hook ---


@pytest.mark.parametrize("raw", ["[1, 2]", '"text"', "42", "null", "true"])
def test_parse_hook_payload_valid_json_non_object_is_none(raw: str) -> None:
    assert parse_hook_payload(raw) is None


def test_parse_hook_payload_object_roundtrips() -> None:
    assert parse_hook_payload('{"command": "git status"}') == {"command": "git status"}


def test_extract_command_missing_returns_none() -> None:
    assert _extract_command({}) is None
    assert _extract_command({"tool_input": {}}) is None
    assert _extract_command({"tool_input": {"command": ""}}) is None


def test_extract_command_non_dict_tool_input_returns_none() -> None:
    assert _extract_command({"tool_input": "git commit"}) is None


def test_extract_command_camel_case_tool_input() -> None:
    data = {"toolInput": {"command": "git commit -m x"}}
    assert _extract_command(data) == "git commit -m x"


def test_extract_command_top_level_wins_over_nested() -> None:
    data = {"command": "git pull", "tool_input": {"command": "git commit"}}
    assert _extract_command(data) == "git pull"


def test_run_hook_camel_case_payload_denied_on_master() -> None:
    stdin = json.dumps(
        {
            "toolName": "Bash",
            "toolInput": {"command": "git rebase main"},
            "cwd": "/some/repo",
        }
    )

    out = run_hook(
        runtime="claude", stdin_text=stdin, resolve_branch_fn=lambda _p: "master"
    )

    assert out == json.dumps(
        emit_deny_payload("claude", build_block_message("master", "rebase"))
    )


def test_run_hook_unsupported_runtime_returns_none() -> None:
    stdin = json.dumps({"command": "git commit -m x", "cwd": "/repo"})
    assert (
        run_hook(
            runtime="vscode", stdin_text=stdin, resolve_branch_fn=lambda _p: "master"
        )
        is None
    )


def test_run_hook_payload_without_command_returns_none() -> None:
    stdin = json.dumps({"cwd": "/repo", "tool_name": "Bash"})
    assert (
        run_hook(
            runtime="claude", stdin_text=stdin, resolve_branch_fn=lambda _p: "master"
        )
        is None
    )


def test_run_hook_non_bash_tool_returns_none() -> None:
    stdin = json.dumps(
        {"tool_name": "Edit", "command": "git commit -m x", "cwd": "/repo"}
    )
    assert (
        run_hook(
            runtime="claude", stdin_text=stdin, resolve_branch_fn=lambda _p: "master"
        )
        is None
    )


# --- git_state.resolve_branch ---


def test_resolve_branch_real_repo(master_repo: Path) -> None:
    assert resolve_branch(master_repo) == "master"


def test_resolve_branch_oserror_returns_none(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def raise_oserror(*_a: Any, **_k: Any) -> Any:
        raise OSError("git missing")

    monkeypatch.setattr(git_state.subprocess, "run", raise_oserror)
    assert resolve_branch(tmp_path) is None


def test_resolve_branch_timeout_returns_none(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def raise_timeout(*_a: Any, **_k: Any) -> Any:
        raise subprocess.TimeoutExpired(cmd="git", timeout=5)

    monkeypatch.setattr(git_state.subprocess, "run", raise_timeout)
    assert resolve_branch(tmp_path) is None


def test_resolve_branch_detached_head_is_head_and_unprotected(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        git_state.subprocess, "run", lambda *_a, **_k: _completed(0, "HEAD\n")
    )
    branch = resolve_branch(tmp_path)
    assert branch == "HEAD"
    assert is_protected_branch("HEAD") is False


def test_resolve_branch_empty_stdout_returns_none(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        git_state.subprocess, "run", lambda *_a, **_k: _completed(0, "  \n")
    )
    assert resolve_branch(tmp_path) is None


def test_resolve_branch_nonzero_exit_returns_none(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        git_state.subprocess, "run", lambda *_a, **_k: _completed(128, "master\n")
    )
    assert resolve_branch(tmp_path) is None
