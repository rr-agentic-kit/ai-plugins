"""Antigravity runtime unit tests for rrraw hooks (context_budget + git_branch_guard)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from context_budget_script import hook as cb_hook
from git_branch_guard_script import hook as gbg_hook

PLUGIN_ROOT = Path(__file__).resolve().parents[3] / "plugins" / "rrraw"


def test_rrraw_root_hooks_json_wiring():
    cfg = json.loads((PLUGIN_ROOT / "hooks.json").read_text(encoding="utf-8"))
    assert "context-budget" in cfg
    pre = cfg["context-budget"]["PreInvocation"]
    assert len(pre) == 1
    assert pre[0]["command"] == "./hooks/context_budget_hook.sh --runtime antigravity"
    script = (PLUGIN_ROOT / pre[0]["command"].split()[0]).resolve()
    assert script.is_file()
    assert os.access(script, os.X_OK)


def test_context_budget_antigravity_pre_invocation(tmp_path: Path):
    plan_dir = tmp_path / "docs" / "rr" / "main" / "plan"
    plan_dir.mkdir(parents=True)
    plan_doc = plan_dir / "prd.md"
    plan_doc.write_text("# PRD\n", encoding="utf-8")

    payload = json.dumps(
        {
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "run /rr-requirements on this",
            "workspacePaths": [str(tmp_path)],
            "cwd": str(tmp_path),
        }
    )
    out = cb_hook.run_hook(
        runtime="antigravity",
        stdin_text=payload,
        measure_plan_dir_fn=lambda _p: [
            {"path": str(plan_doc), "tokens": 9000, "tier": "hard"}
        ],
    )
    assert out is not None
    parsed = json.loads(out)
    msg = parsed["injectSteps"][0]["systemMessage"]["systemMessage"]
    assert "9000 tokens (hard)" in msg

    # Follow-up model call in same turn (invocationNum > 0) must debounce to {}
    followup = json.dumps(
        {
            "hookEventName": "PreInvocation",
            "invocationNum": 1,
            "lastUserInput": "run /rr-requirements on this",
            "workspacePaths": [str(tmp_path)],
            "cwd": str(tmp_path),
        }
    )
    assert (
        cb_hook.run_hook(
            runtime="antigravity",
            stdin_text=followup,
            measure_plan_dir_fn=lambda _p: [
                {"path": str(plan_doc), "tokens": 9000, "tier": "hard"}
            ],
        )
        == "{}"
    )


def test_context_budget_antigravity_silent_and_bad_json():
    assert cb_hook.run_hook(runtime="antigravity", stdin_text="{bad") == "{}"
    unrelated = json.dumps(
        {
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "hello world",
        }
    )
    assert cb_hook.run_hook(runtime="antigravity", stdin_text=unrelated) == "{}"


def test_git_branch_guard_antigravity_pre_tool_use(tmp_path: Path):
    blocked = json.dumps(
        {
            "hookEventName": "PreToolUse",
            "cwd": str(tmp_path),
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": "git commit -m 'bad'"},
            },
        }
    )
    out = gbg_hook.run_hook(
        runtime="antigravity",
        stdin_text=blocked,
        resolve_branch_fn=lambda _p: "master",
    )
    assert out is not None
    parsed = json.loads(out)
    assert parsed["decision"] == "deny"
    assert "master" in parsed["reason"]

    # Non-run_command tool is ignored -> {}
    other_tool = json.dumps(
        {
            "hookEventName": "PreToolUse",
            "cwd": str(tmp_path),
            "toolCall": {
                "name": "read_file",
                "args": {"CommandLine": "git commit -m 'bad'"},
            },
        }
    )
    assert (
        gbg_hook.run_hook(
            runtime="antigravity",
            stdin_text=other_tool,
            resolve_branch_fn=lambda _p: "master",
        )
        == "{}"
    )

    # Feature branch -> {}
    assert (
        gbg_hook.run_hook(
            runtime="antigravity",
            stdin_text=blocked,
            resolve_branch_fn=lambda _p: "feat/antigravity",
        )
        == "{}"
    )
