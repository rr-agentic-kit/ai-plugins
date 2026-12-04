"""Unit tests for auto_learn_script.hook decision points (evaluate_stop, run_hook)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from auto_learn_script import hook
from auto_learn_script.hook import _accumulate_tool_event, evaluate_stop, run_hook
from auto_learn_script.store import (
    ensure_session,
    load_events,
    load_state,
    save_state,
    session_dir,
)

SESSION = "sess-1"


@pytest.fixture(autouse=True)
def _clean_project_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CURSOR_PROJECT_DIR", raising=False)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)


def _skill(base: Path, name: str = "demo") -> Path:
    path = base / "plugins" / "p" / "skills" / name / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Demo\n", encoding="utf-8")
    return path


def _cache_skill() -> str:
    return str(
        Path.home()
        / ".claude"
        / "plugins"
        / "cache"
        / "m"
        / "p"
        / "1"
        / "skills"
        / "x"
        / "SKILL.md"
    )


def _build_session(
    workspace: Path,
    *,
    events: list[dict[str, Any]],
    state: dict[str, Any],
    session_id: str = SESSION,
) -> Path:
    session = ensure_session(workspace, session_id)
    assert session is not None
    lines = "".join(json.dumps(ev) + "\n" for ev in events)
    (session / "events.jsonl").write_text(lines, encoding="utf-8")
    assert save_state(session, {**load_state(session), **state})
    return session


def _greps(n: int) -> list[dict[str, Any]]:
    return [{"tool": "Grep", "fingerprint": f"q{i}"} for i in range(n)]


def _reads(path: str, n: int) -> list[dict[str, Any]]:
    return [{"tool": "Read", "fingerprint": path, "path": path} for _ in range(n)]


def _stop(workspace: Path, **extra: Any) -> str | None:
    payload = {
        "hook_event_name": "Stop",
        "session_id": SESSION,
        "workspace_roots": [str(workspace)],
        **extra,
    }
    return run_hook(runtime="claude", stdin_text=json.dumps(payload))


def _eval(workspace: Path, data: dict[str, Any] | None = None):
    return evaluate_stop(
        workspace=workspace,
        session_id=SESSION,
        data=data or {},
        roots=[str(workspace)],
    )


# --- evaluate_stop -------------------------------------------------------------


def test_evaluate_stop_positive_control(tmp_path: Path) -> None:
    skill = str(_skill(tmp_path))
    _build_session(
        tmp_path,
        events=_greps(12),
        state={"bound_skill": skill, "absorb_into": skill},
    )
    result = _eval(tmp_path)
    assert result is not None
    message, hits = result
    assert {h.class_id for h in hits} == {"tool_thrash"}
    assert f"bound_skill={skill}" in message
    assert f"absorb_into={skill}" in message


def test_evaluate_stop_below_inject_bar_is_none(tmp_path: Path) -> None:
    skill = str(_skill(tmp_path))
    _build_session(
        tmp_path,
        events=_greps(2),
        state={"bound_skill": skill, "absorb_into": skill},
    )
    assert _eval(tmp_path) is None


def test_evaluate_stop_session_dir_missing_is_none(tmp_path: Path) -> None:
    assert not session_dir(tmp_path, SESSION).exists()
    assert _eval(tmp_path) is None


def test_evaluate_stop_unbound_session_is_none(tmp_path: Path) -> None:
    _build_session(tmp_path, events=_greps(12), state={})
    assert _eval(tmp_path) is None


def test_evaluate_stop_absorb_without_bound_is_none(tmp_path: Path) -> None:
    skill = str(_skill(tmp_path))
    _build_session(
        tmp_path,
        events=_greps(12),
        state={"bound_skill": None, "absorb_into": skill},
    )
    assert _eval(tmp_path) is None


def test_evaluate_stop_bound_in_cache_is_none(tmp_path: Path) -> None:
    local = str(_skill(tmp_path))
    cache = _cache_skill()
    _build_session(
        tmp_path,
        events=_greps(12),
        state={"bound_skill": cache, "absorb_into": local},
    )
    assert _eval(tmp_path) is None


def test_evaluate_stop_absorb_in_cache_is_none(tmp_path: Path) -> None:
    local = str(_skill(tmp_path))
    cache = _cache_skill()
    _build_session(
        tmp_path,
        events=_greps(12),
        state={"bound_skill": local, "absorb_into": cache},
    )
    assert _eval(tmp_path) is None


def test_evaluate_stop_bound_outside_roots_is_none(tmp_path: Path) -> None:
    other = tmp_path / "other"
    ws = tmp_path / "ws"
    ws.mkdir()
    outside = str(_skill(other))
    _build_session(
        ws,
        events=_greps(12),
        state={"bound_skill": outside, "absorb_into": outside},
    )
    assert _eval(ws) is None


@pytest.mark.parametrize("key", ["last_user_message", "user_message"])
def test_evaluate_stop_payload_user_text_rescoring_injects(
    tmp_path: Path, key: str
) -> None:
    skill = _skill(tmp_path)
    _build_session(
        tmp_path,
        events=_reads(str(skill), 3),
        state={"bound_skill": str(skill), "absorb_into": str(skill)},
    )
    # Without user text only one signal class (reread) fires: below the bar.
    assert _eval(tmp_path) is None
    result = _eval(tmp_path, {key: "that is wrong, do not do that"})
    assert result is not None
    assert {h.class_id for h in result[1]} == {"reread", "correction"}


def test_evaluate_stop_stored_user_text_wins_over_payload(tmp_path: Path) -> None:
    skill = _skill(tmp_path)
    _build_session(
        tmp_path,
        events=_reads(str(skill), 3),
        state={
            "bound_skill": str(skill),
            "absorb_into": str(skill),
            "last_user_text": "looks good, thanks",
        },
    )
    assert _eval(tmp_path, {"last_user_message": "that is wrong"}) is None


def test_evaluate_stop_stored_correction_text_injects(tmp_path: Path) -> None:
    skill = _skill(tmp_path)
    _build_session(
        tmp_path,
        events=_reads(str(skill), 3),
        state={
            "bound_skill": str(skill),
            "absorb_into": str(skill),
            "last_user_text": "that is wrong",
        },
    )
    assert _eval(tmp_path) is not None


def test_evaluate_stop_reentry_blocked_by_payload(tmp_path: Path) -> None:
    skill = str(_skill(tmp_path))
    _build_session(
        tmp_path,
        events=_greps(12),
        state={"bound_skill": skill, "absorb_into": skill},
    )
    assert _eval(tmp_path, {"stop_hook_active": True}) is None
    assert _eval(tmp_path, {"loop_count": 1}) is None


# --- _accumulate_tool_event ----------------------------------------------------


@pytest.mark.parametrize("key", ["user_message", "last_user_message", "prompt"])
def test_accumulate_tool_event_persists_user_text(tmp_path: Path, key: str) -> None:
    _accumulate_tool_event(
        workspace=tmp_path,
        session_id=SESSION,
        data={"tool_name": "Grep", key: f"text via {key}"},
        roots=[str(tmp_path)],
        event="PostToolUse",
    )
    state = load_state(session_dir(tmp_path, SESSION))
    assert state["last_user_text"] == f"text via {key}"


def test_accumulate_tool_event_user_text_key_precedence(tmp_path: Path) -> None:
    _accumulate_tool_event(
        workspace=tmp_path,
        session_id=SESSION,
        data={
            "tool_name": "Grep",
            "prompt": "p",
            "last_user_message": "l",
            "user_message": "u",
        },
        roots=[str(tmp_path)],
        event="PostToolUse",
    )
    assert load_state(session_dir(tmp_path, SESSION))["last_user_text"] == "u"


def test_accumulate_tool_event_without_user_text_keeps_state_empty(
    tmp_path: Path,
) -> None:
    _accumulate_tool_event(
        workspace=tmp_path,
        session_id=SESSION,
        data={"tool_name": "Grep"},
        roots=[str(tmp_path)],
        event="PostToolUse",
    )
    assert load_state(session_dir(tmp_path, SESSION))["last_user_text"] is None


def test_accumulate_tool_event_failure_name_marks_event_failed(tmp_path: Path) -> None:
    _accumulate_tool_event(
        workspace=tmp_path,
        session_id=SESSION,
        data={"tool_name": "Bash"},
        roots=[str(tmp_path)],
        event="PostToolUseFailure",
    )
    (event,) = load_events(session_dir(tmp_path, SESSION))
    assert event["failed"] is True
    assert event["ok"] is False


# --- run_hook ------------------------------------------------------------------


def _hook_payload(workspace: Path, **extra: Any) -> str:
    return json.dumps(
        {"session_id": SESSION, "workspace_roots": [str(workspace)], **extra}
    )


def test_run_hook_post_tool_use_accumulates_scratch_event(tmp_path: Path) -> None:
    out = run_hook(
        runtime="claude",
        stdin_text=_hook_payload(
            tmp_path,
            hook_event_name="PostToolUse",
            tool_name="Grep",
            tool_input={"pattern": "x"},
        ),
    )
    assert out is None
    (event,) = load_events(session_dir(tmp_path, SESSION))
    assert event["tool"] == "Grep"
    assert event["failed"] is False


def test_run_hook_failure_event_recorded_as_failed(tmp_path: Path) -> None:
    run_hook(
        runtime="cursor",
        stdin_text=_hook_payload(
            tmp_path, hook_event_name="postToolUseFailure", tool_name="Bash"
        ),
    )
    (event,) = load_events(session_dir(tmp_path, SESSION))
    assert event["failed"] is True


def test_run_hook_unsupported_runtime_is_silent_noop(tmp_path: Path) -> None:
    out = run_hook(
        runtime="vscode",
        stdin_text=_hook_payload(
            tmp_path, hook_event_name="PostToolUse", tool_name="Grep"
        ),
    )
    assert out is None
    assert not session_dir(tmp_path, SESSION).exists()


def test_run_hook_unrecognized_event_without_tool_fields_is_noop(
    tmp_path: Path,
) -> None:
    out = run_hook(
        runtime="claude",
        stdin_text=_hook_payload(tmp_path, hook_event_name="Mystery"),
    )
    assert out is None
    assert not session_dir(tmp_path, SESSION).exists()


@pytest.mark.parametrize("event_fields", [{}, {"hook_event_name": "Mystery"}])
def test_run_hook_unrecognized_or_empty_event_with_tool_fields_accumulates(
    tmp_path: Path, event_fields: dict[str, Any]
) -> None:
    out = run_hook(
        runtime="claude",
        stdin_text=_hook_payload(tmp_path, tool_name="Read", **event_fields),
    )
    assert out is None
    (event,) = load_events(session_dir(tmp_path, SESSION))
    assert event["tool"] == "Read"


def test_run_hook_session_end_deletes_scratch(tmp_path: Path) -> None:
    _build_session(tmp_path, events=_greps(1), state={})
    out = run_hook(
        runtime="claude",
        stdin_text=_hook_payload(tmp_path, hook_event_name="SessionEnd"),
    )
    assert out is None
    assert not session_dir(tmp_path, SESSION).exists()


def test_run_hook_accumulate_oserror_is_fail_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(**_kwargs: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(hook, "_accumulate_tool_event", boom)
    out = run_hook(
        runtime="claude",
        stdin_text=_hook_payload(
            tmp_path, hook_event_name="PostToolUse", tool_name="Grep"
        ),
    )
    assert out is None


# --- run_hook Stop + mark_consumed failure paths -------------------------------


def _drifting_session(workspace: Path) -> Path:
    skill = str(_skill(workspace))
    return _build_session(
        workspace,
        events=_greps(12),
        state={"bound_skill": skill, "absorb_into": skill},
    )


def test_run_hook_stop_injects_and_marks_consumed(tmp_path: Path) -> None:
    session = _drifting_session(tmp_path)
    out = _stop(tmp_path)
    assert out is not None
    payload = json.loads(out)
    assert payload["decision"] == "block"
    assert "tool_thrash" in payload["reason"]
    assert load_state(session)["consumed"] is True
    # A consumed session never injects twice.
    assert _stop(tmp_path) is None


def test_run_hook_stop_cursor_runtime_uses_followup_message(tmp_path: Path) -> None:
    _drifting_session(tmp_path)
    payload = {
        "hook_event_name": "Stop",
        "session_id": SESSION,
        "workspace_roots": [str(tmp_path)],
    }
    out = run_hook(runtime="cursor", stdin_text=json.dumps(payload))
    assert out is not None
    assert "followup_message" in json.loads(out)


def test_run_hook_stop_below_bar_is_silent(tmp_path: Path) -> None:
    skill = str(_skill(tmp_path))
    _build_session(
        tmp_path,
        events=_greps(2),
        state={"bound_skill": skill, "absorb_into": skill},
    )
    assert _stop(tmp_path) is None


def test_run_hook_stop_mark_consumed_false_still_injects_without_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pins current behaviour: the False return of mark_consumed is ignored."""
    session = _drifting_session(tmp_path)
    monkeypatch.setattr(hook, "mark_consumed", lambda _session: False)
    out = _stop(tmp_path)
    assert out is not None
    assert json.loads(out)["decision"] == "block"
    assert load_state(session)["consumed"] is False


@pytest.mark.xfail(
    strict=True,
    reason=(
        "re-inject loop risk: run_hook ignores mark_consumed() == False, so the "
        "unmarked session injects again on the next Stop (code lane)"
    ),
)
def test_run_hook_stop_mark_consumed_false_must_not_reinject(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _drifting_session(tmp_path)
    monkeypatch.setattr(hook, "mark_consumed", lambda _session: False)
    assert _stop(tmp_path) is not None
    assert _stop(tmp_path) is None


def test_run_hook_stop_mark_consumed_oserror_is_silent_without_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pins current behaviour: a raised OSError suppresses the inject (fail-open)."""
    session = _drifting_session(tmp_path)

    def boom(_session: Path) -> bool:
        raise OSError("read-only fs")

    monkeypatch.setattr(hook, "mark_consumed", boom)
    assert _stop(tmp_path) is None
    assert load_state(session)["consumed"] is False
