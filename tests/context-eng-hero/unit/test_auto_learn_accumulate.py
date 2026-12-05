"""Unit tests for auto_learn_script.accumulate (extractors, build_event, bind)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from auto_learn_script import accumulate as acc
from auto_learn_script.accumulate import (
    _extract_command,
    _extract_path,
    _extract_tool_name,
    accumulate,
    build_event,
    maybe_bind_skill,
)
from auto_learn_script.store import load_events, load_state, session_dir

# Assembled (not one literal) so CodeQL does not treat this fixture as a
# SensitiveDataSource; redaction still matches the sk-* shape used in prod.
SECRET = "sk-" + "ABCDEFGHIJKLMNOPQRSTUVWX"


def _skill(tmp: Path, name: str) -> Path:
    path = tmp / "plugins" / "demo" / "skills" / name / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Demo\n", encoding="utf-8")
    return path


# --- _extract_tool_name -----------------------------------------------------


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({"tool_name": "Read"}, "Read"),
        ({"toolName": "Grep"}, "Grep"),
        ({"tool": "Bash"}, "Bash"),
        ({"name": "Glob"}, "Glob"),
        ({"tool_input": {"name": "Edit"}}, "Edit"),
        ({"toolInput": {"name": "Write"}}, "Write"),
        ({"tool_name": "Read", "tool": "Bash"}, "Read"),
        ({}, ""),
        ({"tool_input": {}}, ""),
        ({"tool_input": "not-a-dict"}, ""),
    ],
)
def test_extract_tool_name(data: dict, expected: str) -> None:
    assert _extract_tool_name(data) == expected


# --- _extract_path ----------------------------------------------------------


@pytest.mark.parametrize("key", ["file_path", "filePath", "path"])
def test_extract_path_top_level_keys(key: str) -> None:
    assert _extract_path({key: "/a/b.py"}) == "/a/b.py"


@pytest.mark.parametrize(
    "key", ["file_path", "filePath", "path", "target_file", "notebook_path"]
)
def test_extract_path_nested_keys(key: str) -> None:
    assert _extract_path({"tool_input": {key: "/n/x"}}) == "/n/x"


def test_extract_path_top_level_wins_over_nested() -> None:
    data = {"file_path": "/top", "tool_input": {"file_path": "/nested"}}
    assert _extract_path(data) == "/top"


def test_extract_path_none_when_absent() -> None:
    assert _extract_path({}) is None
    assert _extract_path({"tool_input": {"other": "x"}}) is None
    assert _extract_path({"tool_input": "str"}) is None


# --- _extract_command -------------------------------------------------------


def test_extract_command_top_level_keys() -> None:
    assert _extract_command({"command": "ls -la"}) == "ls -la"
    assert _extract_command({"cmd": "pwd"}) == "pwd"
    assert _extract_command({"command": "first", "cmd": "second"}) == "first"


def test_extract_command_nested() -> None:
    assert _extract_command({"tool_input": {"cmd": "git status"}}) == "git status"
    assert _extract_command({"toolInput": {"command": "make"}}) == "make"


def test_extract_command_none_when_absent() -> None:
    assert _extract_command({}) is None
    assert _extract_command({"tool_input": {"x": 1}}) is None
    assert _extract_command({"tool_input": []}) is None


# --- build_event ------------------------------------------------------------


def test_build_event_redacts_secret_in_path() -> None:
    event = build_event({"tool_name": "Read", "file_path": f"/w/{SECRET}/f.txt"})
    assert SECRET not in event["path"]
    assert event["path"] == "/w/[REDACTED]/f.txt"
    assert event["fingerprint"] == event["path"]


def test_build_event_no_path_no_cmd_gives_empty_fingerprint() -> None:
    event = build_event({"tool_name": "Think"})
    assert event["fingerprint"] == ""
    assert event["path"] is None
    assert event["cmd"] is None


def test_build_event_cmd_fingerprint_when_no_path() -> None:
    event = build_event({"tool_name": "Bash", "command": "ls   -la\n  /tmp"})
    assert event["path"] is None
    assert event["cmd"] == "ls -la /tmp"
    assert event["fingerprint"] == "ls -la /tmp"


def test_build_event_path_preferred_over_cmd_for_fingerprint() -> None:
    event = build_event({"file_path": "/p", "command": "ls"})
    assert event["fingerprint"] == "/p"
    assert event["cmd"] == "ls"


@pytest.mark.parametrize(("failed", "ok"), [(False, True), (True, False)])
def test_build_event_ok_is_inverse_of_failed(failed: bool, ok: bool) -> None:
    event = build_event({"tool_name": "Read"}, failed=failed)
    assert event["failed"] is failed
    assert event["ok"] is ok
    assert isinstance(event["ts"], float)


# --- maybe_bind_skill -------------------------------------------------------


def test_bind_ignores_non_skill_md_read(tmp_path: Path) -> None:
    other = tmp_path / "README.md"
    other.write_text("x", encoding="utf-8")
    state = {"consumed": False}
    assert maybe_bind_skill(state, str(other), [str(tmp_path)]) is state
    assert "bound_skill" not in state


def test_bind_ignores_none_and_empty_path(tmp_path: Path) -> None:
    state: dict = {}
    assert maybe_bind_skill(state, None, [str(tmp_path)]) is state
    assert maybe_bind_skill(state, "", [str(tmp_path)]) is state


def test_bind_ignores_skill_outside_roots(tmp_path: Path) -> None:
    skill = _skill(tmp_path / "ws_a", "alpha")
    other_root = tmp_path / "ws_b"
    other_root.mkdir()
    state: dict = {}
    assert maybe_bind_skill(state, str(skill), [str(other_root)]) == {}


def test_bind_sets_bound_and_absorb_without_mutating_input(tmp_path: Path) -> None:
    skill = _skill(tmp_path, "alpha")
    state: dict = {"keep": 1}
    out = maybe_bind_skill(state, str(skill), [str(tmp_path)])
    assert out["bound_skill"] == str(skill)
    assert out["absorb_into"] == str(skill)
    assert out["keep"] == 1
    assert "bound_skill" not in state


def test_bind_first_wins_second_local_skill_does_not_rebind(tmp_path: Path) -> None:
    first = _skill(tmp_path, "alpha")
    second = _skill(tmp_path, "beta")
    roots = [str(tmp_path)]
    state = maybe_bind_skill({}, str(first), roots)
    state = maybe_bind_skill(state, str(second), roots)
    assert state["bound_skill"] == str(first)
    assert state["absorb_into"] == str(first)


def test_bind_same_path_reread_is_noop(tmp_path: Path) -> None:
    skill = _skill(tmp_path, "alpha")
    roots = [str(tmp_path)]
    state = maybe_bind_skill({}, str(skill), roots)
    again = maybe_bind_skill(state, str(skill), roots)
    assert again is state
    assert again["bound_skill"] == str(skill)


def test_bind_upgrades_when_prior_bound_is_not_local(tmp_path: Path) -> None:
    skill = _skill(tmp_path, "alpha")
    state = {
        "bound_skill": "/elsewhere/plugins/x/skills/y/SKILL.md",
        "absorb_into": "/elsewhere/plugins/x/skills/y/SKILL.md",
    }
    out = maybe_bind_skill(state, str(skill), [str(tmp_path)])
    assert out["bound_skill"] == str(skill)
    assert out["absorb_into"] == str(skill)


# --- accumulate -------------------------------------------------------------


def _read_data(path: Path) -> dict:
    return {"tool_name": "Read", "tool_input": {"file_path": str(path)}}


def test_accumulate_persists_event_and_binds_first_skill(tmp_path: Path) -> None:
    first = _skill(tmp_path, "alpha")
    second = _skill(tmp_path, "beta")
    roots = [str(tmp_path)]
    for skill in (first, second):
        assert accumulate(
            workspace=tmp_path,
            session_id="s1",
            data=_read_data(skill),
            roots=roots,
        )
    session = session_dir(tmp_path, "s1")
    assert len(load_events(session)) == 2
    assert load_state(session)["bound_skill"] == str(first)


def test_accumulate_non_read_tool_does_not_bind(tmp_path: Path) -> None:
    skill = _skill(tmp_path, "alpha")
    data = {"tool_name": "Edit", "tool_input": {"file_path": str(skill)}}
    assert accumulate(
        workspace=tmp_path, session_id="s2", data=data, roots=[str(tmp_path)]
    )
    state = load_state(session_dir(tmp_path, "s2"))
    assert state["bound_skill"] is None
    assert state["absorb_into"] is None
    assert load_events(session_dir(tmp_path, "s2"))[0]["tool"] == "Edit"


def test_accumulate_secret_path_redacted_on_disk(tmp_path: Path) -> None:
    data = {"tool_name": "Read", "file_path": f"/w/{SECRET}/f.txt"}
    assert accumulate(workspace=tmp_path, session_id="s3", data=data, roots=[])
    raw = (session_dir(tmp_path, "s3") / "events.jsonl").read_text(encoding="utf-8")
    assert SECRET not in raw
    assert json.loads(raw.splitlines()[0])["path"] == "/w/[REDACTED]/f.txt"


def test_accumulate_returns_false_when_ensure_session_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(acc, "ensure_session", lambda *_a, **_k: None)
    called: list[int] = []
    monkeypatch.setattr(acc, "append_event", lambda *_a, **_k: called.append(1))
    assert accumulate(workspace=tmp_path, session_id="s4", data={}, roots=[]) is False
    assert called == []


def test_accumulate_returns_false_when_append_event_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(acc, "append_event", lambda *_a, **_k: False)
    saved: list[int] = []
    monkeypatch.setattr(acc, "save_state", lambda *_a, **_k: saved.append(1))
    assert accumulate(workspace=tmp_path, session_id="s5", data={}, roots=[]) is False
    assert saved == []


def test_accumulate_user_text_redacted_and_truncated(tmp_path: Path) -> None:
    from auto_learn_script.constants import MAX_USER_TEXT

    text = f"token={SECRET} " + "x" * (MAX_USER_TEXT + 100)
    assert accumulate(
        workspace=tmp_path,
        session_id="s6",
        data={"tool_name": "Bash", "command": "ls"},
        roots=[],
        user_text=text,
    )
    saved = load_state(session_dir(tmp_path, "s6"))["last_user_text"]
    assert SECRET not in saved
    assert len(saved) == MAX_USER_TEXT
    assert saved.endswith("…(truncated)")
