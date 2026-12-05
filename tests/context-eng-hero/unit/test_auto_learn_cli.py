"""Unit tests for auto_learn_script.cli (hook mode, score mode, parser, main)."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from auto_learn_script import cli
from auto_learn_script.cli import build_parser, main, run_hook_mode, run_score_mode
from auto_learn_script.store import (
    append_event,
    ensure_session,
    mark_consumed,
    save_state,
)


class _Stdin:
    def __init__(self, text: str = "{}") -> None:
        self._text = text

    def read(self) -> str:
        return self._text


class _BrokenStdin:
    def read(self) -> str:
        raise OSError("stdin closed")


def _patch_run_hook(monkeypatch: pytest.MonkeyPatch, result, calls: list | None = None):
    def fake(*, runtime: str, stdin_text: str):
        if calls is not None:
            calls.append((runtime, stdin_text))
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr("auto_learn_script.hook.run_hook", fake)


# --- run_hook_mode ----------------------------------------------------------


def test_hook_mode_appends_trailing_newline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list = []
    monkeypatch.setattr("sys.stdin", _Stdin('{"a": 1}'))
    _patch_run_hook(monkeypatch, '{"decision":"block"}', calls)
    run_hook_mode("claude")
    out = capsys.readouterr().out
    assert out == '{"decision":"block"}\n'
    assert calls == [("claude", '{"a": 1}')]


def test_hook_mode_does_not_double_newline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", _Stdin())
    _patch_run_hook(monkeypatch, '{"followup_message":"x"}\n')
    run_hook_mode("cursor")
    assert capsys.readouterr().out == '{"followup_message":"x"}\n'


@pytest.mark.parametrize("result", [None, ""])
def test_hook_mode_silent_on_empty_result(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    result: str | None,
) -> None:
    monkeypatch.setattr("sys.stdin", _Stdin())
    _patch_run_hook(monkeypatch, result)
    run_hook_mode("cursor")
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_hook_mode_stdin_oserror_is_silent_and_skips_hook(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list = []
    monkeypatch.setattr("sys.stdin", _BrokenStdin())
    _patch_run_hook(monkeypatch, "should-not-print", calls)
    assert run_hook_mode("cursor") is None
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
    assert calls == []


def test_hook_mode_run_hook_exception_is_swallowed(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", _Stdin())
    _patch_run_hook(monkeypatch, RuntimeError("boom"))
    assert run_hook_mode("cursor") is None
    assert capsys.readouterr().out == ""


# --- run_score_mode ---------------------------------------------------------


def _skill(ws: Path) -> Path:
    path = ws / "plugins" / "demo" / "skills" / "alpha" / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Demo\n", encoding="utf-8")
    return path


def _seed_session(
    ws: Path, session_id: str, *, bound: str | None, reads: int, consumed=False
) -> None:
    session = ensure_session(ws, session_id)
    assert session is not None
    state = {"bound_skill": bound, "absorb_into": bound, "consumed": False}
    assert save_state(session, state)
    for _ in range(reads):
        event = {
            "tool": "Read",
            "fingerprint": "/x/file.py",
            "path": "/x/file.py",
            "cmd": None,
            "failed": False,
            "ok": True,
        }
        assert append_event(session, event)
    if consumed:
        assert mark_consumed(session)


def test_score_mode_no_session_exit_1_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rc = run_score_mode(tmp_path, "missing")
    assert rc == 1
    assert (
        capsys.readouterr().out
        == json.dumps({"ok": False, "reason": "no_session"}) + "\n"
    )


def test_score_mode_local_unconsumed_meets_bar(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    skill = _skill(tmp_path)
    _seed_session(tmp_path, "s", bound=str(skill), reads=6)
    rc = run_score_mode(tmp_path, "s")
    out = capsys.readouterr().out
    assert rc == 0
    assert out.endswith("}\n")
    payload = json.loads(out)
    assert payload["ok"] is True
    assert payload["bound_skill"] == str(skill)
    assert payload["local"] is True
    assert payload["consumed"] is False
    assert payload["meets_bar"] is True
    reread = [s for s in payload["signals"] if s["id"] == "reread"]
    assert reread == [
        {"id": "reread", "evidence": "Read /x/file.py x6", "extreme": True}
    ]


def test_score_mode_consumed_blocks_bar_but_keeps_signals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    skill = _skill(tmp_path)
    _seed_session(tmp_path, "s", bound=str(skill), reads=6, consumed=True)
    assert run_score_mode(tmp_path, "s") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["consumed"] is True
    assert payload["local"] is True
    assert payload["meets_bar"] is False
    assert "reread" in {sig["id"] for sig in payload["signals"]}


def test_score_mode_unbound_is_not_local_and_misses_bar(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _seed_session(tmp_path, "s", bound=None, reads=6)
    assert run_score_mode(tmp_path, "s") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["bound_skill"] is None
    assert payload["local"] is False
    assert payload["meets_bar"] is False
    assert payload["signals"]


def test_score_mode_bound_outside_workspace_not_local(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    foreign = _skill(tmp_path / "other")
    _seed_session(ws, "s", bound=str(foreign), reads=6)
    assert run_score_mode(ws, "s") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["local"] is False
    assert payload["meets_bar"] is False


def test_score_mode_no_signals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    skill = _skill(tmp_path)
    _seed_session(tmp_path, "s", bound=str(skill), reads=1)
    assert run_score_mode(tmp_path, "s") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["signals"] == []
    assert payload["meets_bar"] is False


# --- build_parser -----------------------------------------------------------


def test_parser_defaults() -> None:
    args = build_parser().parse_args(["--score"])
    assert args.score is True
    assert args.hook is False
    assert args.runtime is None
    assert args.workspace is None
    assert args.session_id == "default"


def test_parser_accepts_runtime_choices_and_session_id() -> None:
    parser = build_parser()
    for runtime in ("cursor", "claude"):
        assert parser.parse_args(["--hook", "--runtime", runtime]).runtime == runtime
    args = parser.parse_args(["--score", "--session-id", "abc", "--workspace", "/w"])
    assert args.session_id == "abc"
    assert args.workspace == Path("/w")


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["--hook", "--score"],
        ["--hook", "--runtime", "vim"],
    ],
)
def test_parser_rejects_invalid_argv(argv: list[str]) -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(argv)
    assert exc.value.code == 2


# --- main -------------------------------------------------------------------


def test_main_hook_without_runtime_errors_exit_2(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    called: list[str] = []
    monkeypatch.setattr(cli, "run_hook_mode", called.append)
    with pytest.raises(SystemExit) as exc:
        main(["--hook"])
    assert exc.value.code == 2
    assert "--hook requires --runtime" in capsys.readouterr().err
    assert called == []


def test_main_hook_with_runtime_dispatches_and_returns_0(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    called: list[str] = []
    monkeypatch.setattr(cli, "run_hook_mode", called.append)
    assert main(["--hook", "--runtime", "cursor"]) == 0
    assert called == ["cursor"]
    assert capsys.readouterr().out == ""


def test_main_hook_end_to_end_stdout_bytes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("{}"))
    _patch_run_hook(monkeypatch, "PAYLOAD")
    assert main(["--hook", "--runtime", "claude"]) == 0
    assert capsys.readouterr().out == "PAYLOAD\n"


def test_main_score_defaults_workspace_to_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    skill = _skill(tmp_path)
    _seed_session(tmp_path, "sess-1", bound=str(skill), reads=6)
    monkeypatch.chdir(tmp_path)
    assert main(["--score", "--session-id", "sess-1"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["meets_bar"] is True


def test_main_score_missing_session_returns_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["--score"]) == 1
    assert json.loads(capsys.readouterr().out) == {"ok": False, "reason": "no_session"}


def test_main_score_explicit_workspace(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    skill = _skill(tmp_path)
    _seed_session(tmp_path, "sess-2", bound=str(skill), reads=3)
    assert (
        main(["--score", "--workspace", str(tmp_path), "--session-id", "sess-2"]) == 0
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["local"] is True
    assert payload["meets_bar"] is False  # single non-extreme class
