"""Dual-runtime hook adapter: deny branch-mutating git writes on protected branches."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .command import UNKNOWN_BLOCKED_SUBCOMMAND, find_blocked_subcommand
from .git_state import is_protected_branch, resolve_branch

ResolveBranchFn = Callable[[Path], str | None]


def parse_hook_payload(raw: str) -> dict[str, Any] | None:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def _extract_command(data: dict[str, Any]) -> str | None:
    command = data.get("command")
    if command:
        return str(command)
    tool_call = data.get("toolCall")
    if isinstance(tool_call, dict) and isinstance(tool_call.get("args"), dict):
        args = tool_call["args"]
        for key in ("CommandLine", "command"):
            nested = args.get(key)
            if nested:
                return str(nested)
    tool_input = data.get("tool_input") or data.get("toolInput") or {}
    if isinstance(tool_input, dict):
        nested = tool_input.get("command")
        if nested:
            return str(nested)
    return None


def _extract_tool_name(data: dict[str, Any]) -> Any:
    tool_call = data.get("toolCall")
    if isinstance(tool_call, dict) and tool_call.get("name"):
        return tool_call["name"]
    return data.get("tool_name") or data.get("toolName")


def _extract_cwd(data: dict[str, Any]) -> str | None:
    cwd = data.get("cwd")
    return str(cwd) if cwd else None


def build_block_message(branch: str, subcommand: str) -> str:
    op = (
        "a git write operation (commit/merge/rebase/cherry-pick/revert/reset/am/pull)"
        if subcommand == UNKNOWN_BLOCKED_SUBCOMMAND
        else f"`git {subcommand}`"
    )
    return (
        f'Blocked: {op} on protected branch "{branch}" is not allowed in this '
        "repo. The only writable git action allowed directly on master/main is "
        "`git tag` — everything else (commits, merges, rebases, ...) must land "
        'via PR or a human doing it manually (see AGENTS.md -> "Release-target '
        'PRs"). Create/switch to a feature or release branch instead (e.g. '
        "`git switch -c feat/your-change`) and open a PR against the active "
        "release branch."
    )


def emit_deny_payload(runtime: str, message: str) -> dict[str, Any]:
    if runtime == "claude":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": message,
            }
        }
    if runtime == "antigravity":
        return {"decision": "deny", "reason": message}
    return {"permission": "deny", "user_message": message, "agent_message": message}


def _silent(runtime: str) -> str | None:
    return "{}" if runtime == "antigravity" else None


def run_hook(
    *,
    runtime: str,
    stdin_text: str,
    resolve_branch_fn: ResolveBranchFn | None = None,
) -> str | None:
    """Return deny JSON string, or None/`{}` to allow silently.

    Fails open (allow) only on infra errors: bad JSON, non-shell tool, no
    command, no cwd, or branch resolution failure. A detected blocked write
    (commit/merge/rebase/cherry-pick/revert/reset/am/pull) on a protected
    branch always returns a deny payload; `git tag` is never blocked.
    """
    if runtime not in ("cursor", "claude", "antigravity"):
        return None
    data = parse_hook_payload(stdin_text)
    if data is None:
        return _silent(runtime)

    tool_name = _extract_tool_name(data)
    if runtime == "claude" and tool_name not in (None, "Bash"):
        return None
    if runtime == "antigravity" and tool_name not in (None, "run_command"):
        return _silent(runtime)

    command = _extract_command(data)
    if not command:
        return _silent(runtime)
    subcommand = find_blocked_subcommand(command)
    if subcommand is None:
        return _silent(runtime)

    cwd = _extract_cwd(data)
    if not cwd:
        return _silent(runtime)

    branch_fn = resolve_branch_fn or resolve_branch
    branch = branch_fn(Path(cwd))
    if branch is None:
        return _silent(runtime)
    if not is_protected_branch(branch):
        return _silent(runtime)

    message = build_block_message(branch, subcommand)
    return json.dumps(emit_deny_payload(runtime, message))
