"""Config-level wiring tests for Claude and Cursor auto-learn hooks."""

from __future__ import annotations

import json
import os
import shlex
from pathlib import Path

import pytest

from conftest import PLUGIN_ROOT

HOOKS_DIR = PLUGIN_ROOT / "hooks"
CLAUDE_CMD = '"${CLAUDE_PLUGIN_ROOT}/hooks/auto_learn_hook.sh" --runtime claude'
CURSOR_CMD = "./hooks/auto_learn_hook.sh --runtime cursor"
CLAUDE_EVENTS = ("PostToolUse", "PostToolUseFailure", "Stop", "SessionEnd")
CURSOR_EVENTS = ("postToolUse", "postToolUseFailure", "stop", "sessionEnd")


def _load(name: str) -> dict:
    return json.loads((HOOKS_DIR / name).read_text(encoding="utf-8"))


def _assert_script_executable(script: Path) -> None:
    assert script.is_file(), f"missing hook script: {script}"
    assert os.access(script, os.X_OK), f"hook script not executable: {script}"


@pytest.fixture(scope="module")
def claude_hooks() -> dict:
    return _load("hooks.json")["hooks"]


@pytest.fixture(scope="module")
def cursor_config() -> dict:
    return _load("cursor.json")


def test_claude_registers_exactly_expected_events(claude_hooks):
    assert set(claude_hooks) == set(CLAUDE_EVENTS)


@pytest.mark.parametrize("event", CLAUDE_EVENTS)
def test_claude_event_runs_auto_learn_hook(claude_hooks, event):
    groups = claude_hooks[event]
    assert groups
    commands = [
        h["command"] for g in groups for h in g["hooks"] if h["type"] == "command"
    ]
    assert commands == [CLAUDE_CMD]


def test_claude_post_tool_use_matcher_covers_core_tools(claude_hooks):
    matchers = [g.get("matcher") for g in claude_hooks["PostToolUse"]]
    assert len(matchers) == 1
    assert matchers[0]
    tools = set(matchers[0].split("|"))
    assert {"Read", "Edit", "Write", "Bash"} <= tools


def test_claude_command_script_exists_and_is_executable(claude_hooks):
    for groups in claude_hooks.values():
        for group in groups:
            for hook in group["hooks"]:
                rel = shlex.split(hook["command"])[0].replace(
                    "${CLAUDE_PLUGIN_ROOT}", str(PLUGIN_ROOT)
                )
                _assert_script_executable(Path(rel))


def test_cursor_registers_exactly_expected_events(cursor_config):
    assert cursor_config["version"] == 1
    assert set(cursor_config["hooks"]) == set(CURSOR_EVENTS)


@pytest.mark.parametrize("event", CURSOR_EVENTS)
def test_cursor_event_runs_auto_learn_hook(cursor_config, event):
    entries = cursor_config["hooks"][event]
    assert [e["command"] for e in entries] == [CURSOR_CMD]


def test_cursor_stop_loop_limit_guards_reentry(cursor_config):
    (stop,) = cursor_config["hooks"]["stop"]
    assert stop["loop_limit"] == 1


def test_cursor_command_script_exists_and_is_executable(cursor_config):
    for entries in cursor_config["hooks"].values():
        for entry in entries:
            script = PLUGIN_ROOT / entry["command"].split()[0]
            _assert_script_executable(script.resolve())


def test_antigravity_root_hooks_json_wiring():
    cfg = json.loads((PLUGIN_ROOT / "hooks.json").read_text(encoding="utf-8"))
    assert "auto-learn" in cfg
    group = cfg["auto-learn"]
    post_groups = group["PostToolUse"]
    assert len(post_groups) == 1
    assert "read_file" in post_groups[0]["matcher"].split("|")
    assert (
        post_groups[0]["hooks"][0]["command"]
        == "./hooks/auto_learn_hook.sh --runtime antigravity"
    )
    stop_hooks = group["Stop"]
    assert len(stop_hooks) == 1
    assert (
        stop_hooks[0]["command"] == "./hooks/auto_learn_hook.sh --runtime antigravity"
    )
    script = PLUGIN_ROOT / stop_hooks[0]["command"].split()[0]
    _assert_script_executable(script.resolve())
