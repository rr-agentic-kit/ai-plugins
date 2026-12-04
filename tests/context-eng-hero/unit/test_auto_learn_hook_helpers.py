"""Unit tests for auto_learn_script.hook payload helpers (pure functions)."""

from __future__ import annotations

import json
from typing import Any

import pytest
from auto_learn_script.hook import (
    _event_name,
    _has_tool_fields,
    _is_tool_event,
    _is_tool_failure,
    _payload_roots,
    _reentry_blocked,
    _session_id,
    parse_hook_payload,
)


@pytest.mark.parametrize("raw", ["[]", "null", "42", '"text"', "[1, 2]"])
def test_parse_hook_payload_non_object_json_is_none(raw: str) -> None:
    assert parse_hook_payload(raw) is None


def test_parse_hook_payload_object_roundtrip() -> None:
    payload = {"hook_event_name": "Stop", "n": 1}
    assert parse_hook_payload(json.dumps(payload)) == payload


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({"hook_event_name": "Stop"}, "Stop"),
        ({"hookEventName": "PostToolUse"}, "PostToolUse"),
        ({"event": "SessionEnd"}, "SessionEnd"),
        ({"hook_event_name": "A", "hookEventName": "B", "event": "C"}, "A"),
        ({"hookEventName": "B", "event": "C"}, "B"),
        ({}, ""),
    ],
)
def test_event_name_aliases(data: dict[str, Any], expected: str) -> None:
    assert _event_name(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({"session_id": "s1"}, "s1"),
        ({"sessionId": "s2"}, "s2"),
        ({"conversation_id": "c3"}, "c3"),
        ({"conversationId": "c4"}, "c4"),
        ({"session_id": "first", "conversationId": "later"}, "first"),
        ({"session_id": "", "sessionId": "alias"}, "alias"),
        ({"session_id": 123}, "123"),
        ({}, "default"),
        ({"session_id": None, "conversation_id": ""}, "default"),
    ],
)
def test_session_id_aliases_and_fallback(data: dict[str, Any], expected: str) -> None:
    assert _session_id(data) == expected


def test_payload_roots_string_is_wrapped() -> None:
    assert _payload_roots({"workspace_roots": "/ws"}) == ["/ws"]


def test_payload_roots_camel_alias() -> None:
    assert _payload_roots({"workspaceRoots": ["/a", "/b"]}) == ["/a", "/b"]


def test_payload_roots_camel_alias_string() -> None:
    assert _payload_roots({"workspaceRoots": "/solo"}) == ["/solo"]


def test_payload_roots_appends_cwd() -> None:
    assert _payload_roots({"workspace_roots": ["/a"], "cwd": "/c"}) == ["/a", "/c"]


def test_payload_roots_empty() -> None:
    assert _payload_roots({}) == []


def test_payload_roots_snake_case_wins_over_alias() -> None:
    data = {"workspace_roots": ["/snake"], "workspaceRoots": ["/camel"]}
    assert _payload_roots(data) == ["/snake"]


# --- _is_tool_failure: each predicate isolated -------------------------------


@pytest.mark.parametrize("flag", ["failed", "error"])
def test_tool_failure_flag_only(flag: str) -> None:
    """Truthy flag with a non-failure event name still counts as failure."""
    assert _is_tool_failure("PostToolUse", {flag: True}) is True


def test_tool_failure_error_string_flag() -> None:
    assert _is_tool_failure("PostToolUse", {"error": "boom"}) is True


@pytest.mark.parametrize("flag", ["failed", "error"])
def test_tool_failure_falsy_flag_is_not_failure(flag: str) -> None:
    assert _is_tool_failure("PostToolUse", {flag: False}) is False
    assert _is_tool_failure("PostToolUse", {flag: ""}) is False


@pytest.mark.parametrize(
    "name",
    ["PostToolUseFailure", "postToolUseFailure", "toolfail", "ToolFail", "x_fail"],
)
def test_tool_failure_name_only(name: str) -> None:
    """Failure-shaped event name without any flag counts as failure."""
    assert _is_tool_failure(name, {}) is True


def test_tool_failure_fail_must_be_suffix() -> None:
    # "fail" in the middle (not the suffix, not "failure") is not a failure.
    assert _is_tool_failure("failover_event", {}) is False


def test_tool_failure_neither_predicate() -> None:
    assert _is_tool_failure("PostToolUse", {}) is False


# --- _is_tool_event ------------------------------------------------------------


@pytest.mark.parametrize(
    "name",
    [
        "PostToolUse",
        "posttooluse",
        "PostToolUseFailure",
        "AfterToolUse",
        "aftertooluse",
    ],
)
def test_is_tool_event_known_names(name: str) -> None:
    assert _is_tool_event(name, "claude") is True


@pytest.mark.parametrize("name", ["beforeToolCall", "tool_finished", "MyTool"])
def test_is_tool_event_generic_tool_substring(name: str) -> None:
    assert _is_tool_event(name, "cursor") is True


@pytest.mark.parametrize("name", ["Stop", "SessionEnd", "", "PreCompact"])
def test_is_tool_event_non_tool_names(name: str) -> None:
    assert _is_tool_event(name, "claude") is False


@pytest.mark.parametrize("name", ["toolStop", "tool_stop_hook", "StopTool"])
def test_is_tool_event_tool_substring_excludes_stop(name: str) -> None:
    assert _is_tool_event(name, "claude") is False


# --- _reentry_blocked ----------------------------------------------------------


def test_reentry_open_by_default() -> None:
    assert _reentry_blocked({}, {}) is False


def test_reentry_consumed_state_blocks() -> None:
    assert _reentry_blocked({}, {"consumed": True}) is True


def test_reentry_stop_hook_active_blocks() -> None:
    assert _reentry_blocked({"stop_hook_active": True}, {}) is True


def test_reentry_stop_hook_active_requires_literal_true() -> None:
    assert _reentry_blocked({"stop_hook_active": "true"}, {}) is False
    assert _reentry_blocked({"stop_hook_active": False}, {}) is False


def test_reentry_loop_count_zero_allows() -> None:
    assert _reentry_blocked({"loop_count": 0}, {}) is False


def test_reentry_loop_count_one_blocks() -> None:
    assert _reentry_blocked({"loop_count": 1}, {}) is True


def test_reentry_loop_count_numeric_string_blocks() -> None:
    assert _reentry_blocked({"loop_count": "3"}, {}) is True


def test_reentry_loop_count_camel_alias_blocks() -> None:
    assert _reentry_blocked({"loopCount": 2}, {}) is True


def test_reentry_loop_count_camel_alias_zero_allows() -> None:
    assert _reentry_blocked({"loopCount": 0}, {}) is False


@pytest.mark.parametrize("bad", ["abc", "", [], {}, "1.5"])
def test_reentry_loop_count_non_numeric_is_swallowed(bad: Any) -> None:
    assert _reentry_blocked({"loop_count": bad}, {}) is False


# --- _has_tool_fields ----------------------------------------------------------


@pytest.mark.parametrize(
    "key",
    ["tool_name", "toolName", "tool_input", "toolInput", "file_path", "filePath"],
)
def test_has_tool_fields_each_recognized_key(key: str) -> None:
    assert _has_tool_fields({key: "x"}) is True


def test_has_tool_fields_empty_payload() -> None:
    assert _has_tool_fields({}) is False


def test_has_tool_fields_falsy_values_do_not_count() -> None:
    assert _has_tool_fields({"tool_name": "", "tool_input": {}, "file_path": None}) is (
        False
    )


def test_has_tool_fields_unrelated_keys() -> None:
    assert _has_tool_fields({"hook_event_name": "Mystery", "cwd": "/x"}) is False
