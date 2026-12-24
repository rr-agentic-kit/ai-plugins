"""Antigravity runtime unit tests for context-eng-hero auto_learn_script."""

from __future__ import annotations

import json
from pathlib import Path

from auto_learn_script import hook
from auto_learn_script.inject import emit_stop_payload


def test_emit_stop_payload_antigravity():
    payload = emit_stop_payload("antigravity", "run auto-learn")
    assert payload == {"decision": "continue", "reason": "run auto-learn"}


def test_antigravity_post_tool_use_and_stop_flow(tmp_path: Path):
    skill = tmp_path / "plugins" / "demo" / "skills" / "my-skill" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: my-skill\n---\n", encoding="utf-8")

    # 1. Read local SKILL.md via Antigravity read_file -> binds skill, returns {}
    read_ev = json.dumps(
        {
            "conversationId": "agy-conv-1",
            "workspacePaths": [str(tmp_path)],
            "cwd": str(tmp_path),
            "hookEventName": "PostToolUse",
            "toolCall": {"name": "read_file", "args": {"Path": str(skill)}},
        }
    )
    assert hook.run_hook(runtime="antigravity", stdin_text=read_ev) == "{}"

    # 2. Trigger reread (x6 extreme) using Antigravity read_file payload
    target = tmp_path / "notes.md"
    for _ in range(6):
        ev = json.dumps(
            {
                "conversationId": "agy-conv-1",
                "workspacePaths": [str(tmp_path)],
                "cwd": str(tmp_path),
                "hookEventName": "PostToolUse",
                "toolCall": {"name": "read_file", "args": {"Path": str(target)}},
            }
        )
        assert hook.run_hook(runtime="antigravity", stdin_text=ev) == "{}"

    # 3. Stop event with continuationActive=False -> decision: continue
    stop_ev = json.dumps(
        {
            "conversationId": "agy-conv-1",
            "workspacePaths": [str(tmp_path)],
            "cwd": str(tmp_path),
            "hookEventName": "Stop",
            "continuationActive": False,
            "executionNum": 0,
            "lastUserInput": "done",
        }
    )
    out = hook.run_hook(runtime="antigravity", stdin_text=stop_ev)
    assert out is not None
    parsed = json.loads(out)
    assert parsed["decision"] == "continue"
    assert "my-skill" in parsed["reason"]

    # 4. Re-entry with continuationActive=True -> silent "{}"
    reentry = json.dumps(
        {
            "conversationId": "agy-conv-1",
            "workspacePaths": [str(tmp_path)],
            "cwd": str(tmp_path),
            "hookEventName": "Stop",
            "continuationActive": True,
            "executionNum": 1,
        }
    )
    assert hook.run_hook(runtime="antigravity", stdin_text=reentry) == "{}"


def test_antigravity_bad_json_returns_empty_object():
    assert hook.run_hook(runtime="antigravity", stdin_text="{bad") == "{}"
