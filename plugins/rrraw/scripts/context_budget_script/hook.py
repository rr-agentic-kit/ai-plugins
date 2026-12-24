"""Dual-runtime hook adapter: filter host JSON → measure → inject receipts."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import HARD_THRESHOLD, SOFT_THRESHOLD
from .constants import AREA_NAMES, is_plan_markdown
from .tokenize import TokenizerError

MeasureFileFn = Callable[[Path], list[dict[str, Any]]]
MeasurePlanDirFn = Callable[[Path], list[dict[str, Any]]]

_MESSAGE_CAP = 10_000
_TRUNCATION_RESERVE = 100  # room for the truncation suffix
_PLAN_WALK_UP_DEPTH = 8
_DOCS_RR_WALK_UP_DEPTH = 12
# Skills that load the requirements/ and solution/ docs of a track.
_PLAN_SKILLS_RE = re.compile(r"rr-(?:requirements|planner)", re.I)
_PLANNER_DOCS = frozenset({"solution-brief.md", "brief.md"})
_UX_DOCS = frozenset({"journeys.md", "ux-flow.md"})


@dataclass(frozen=True)
class FileAction:
    path: Path


@dataclass(frozen=True)
class PlanDirAction:
    path: Path


Action = FileAction | PlanDirAction


def parse_hook_payload(raw: str) -> dict[str, Any] | None:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def _prompt_mentions_plan_skill(prompt: str) -> bool:
    return bool(_PLAN_SKILLS_RE.search(prompt))


def _enclosing_plan_dir(cur: Path) -> Path | None:
    """Walk up from cur to the requirements/, solution/ or legacy plan/ dir."""
    for _ in range(_PLAN_WALK_UP_DEPTH):
        norm = cur.as_posix().replace("\\", "/").lower()
        legacy_sibling = cur.name == "plan" and (cur.parent / "discovery").exists()
        if cur.name in AREA_NAMES and (legacy_sibling or "/docs/rr/" in norm):
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def _first_track_plan(candidate: Path) -> Path | None:
    for track in sorted(candidate.iterdir()):
        for name in AREA_NAMES:
            if (track / name).is_dir():
                return track / name
    return None


def _docs_rr_plan_dir(cur: Path) -> Path | None:
    """Walk up from cur looking for the first track area to measure."""
    for _ in range(_DOCS_RR_WALK_UP_DEPTH):
        candidate = cur / "docs" / "rr"
        if candidate.is_dir():
            plan = _first_track_plan(candidate)
            if plan is not None:
                return plan
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def find_plan_dir(start: Path) -> Path | None:
    cur = start if start.is_dir() else start.parent
    return _enclosing_plan_dir(cur) or _docs_rr_plan_dir(cur)


def _extract_file_path(data: dict[str, Any]) -> str | None:
    file_path = data.get("file_path") or data.get("filePath")
    if file_path:
        return str(file_path)
    tool_call = data.get("toolCall")
    if isinstance(tool_call, dict) and isinstance(tool_call.get("args"), dict):
        args = tool_call["args"]
        for key in ("Path", "TargetFile", "AbsolutePath", "file_path", "filePath"):
            nested = args.get(key)
            if nested:
                return str(nested)
    tool_input = data.get("tool_input") or data.get("toolInput") or {}
    if isinstance(tool_input, dict):
        nested = tool_input.get("file_path") or tool_input.get("filePath")
        if nested:
            return str(nested)
    return None


def _extract_prompt(data: dict[str, Any]) -> str:
    prompt = (
        data.get("prompt")
        or data.get("user_prompt")
        or data.get("userPrompt")
        or data.get("lastUserInput")
        or ""
    )
    return str(prompt) if prompt else ""


def _workspace_roots(data: dict[str, Any]) -> list[str]:
    roots = (
        data.get("workspace_roots")
        or data.get("workspacePaths")
        or data.get("cwd")
        or []
    )
    if isinstance(roots, str):
        roots = [roots]
    return [str(r) for r in roots]


def resolve_action(data: dict[str, Any]) -> Action | None:
    file_path = _extract_file_path(data)
    if file_path and is_plan_markdown(Path(file_path)):
        return FileAction(path=Path(file_path))

    prompt = _extract_prompt(data)
    if not prompt or not _prompt_mentions_plan_skill(prompt):
        return None

    plan: Path | None = None
    for root in _workspace_roots(data):
        plan = find_plan_dir(Path(root))
        if plan is not None:
            break
    if plan is None:
        plan = find_plan_dir(Path.cwd())
    if plan is None:
        return None
    return PlanDirAction(path=plan)


def _size_hint(path: Path) -> str:
    """Name who shortens the file: ``--optimize`` skips files of other skills."""
    if path.name in _PLANNER_DOCS:
        return "ask rr-planner to shorten it"
    if path.name in _UX_DOCS or path.parent.name == "ux":
        return "ask s-ux to shorten it"
    return "consider rr-requirements --optimize"


def attention_message(files: list[dict[str, Any]]) -> str | None:
    lines: list[str] = []
    for f in files:
        tier = f.get("tier")
        if tier not in ("soft", "hard"):
            continue
        path = f.get("path", "?")
        tokens = f.get("tokens", "?")
        lines.append(
            f"- {path}: {tokens} tokens ({tier}) — needs attention; "
            f"{_size_hint(Path(path))}"
        )
    if not lines:
        return None
    header = (
        "rrraw context budget: plan doc(s) need attention "
        f"(tiktoken cl100k_base; soft≥{SOFT_THRESHOLD // 1000}k "
        f"hard≥{HARD_THRESHOLD // 1000}k):"
    )
    return header + "\n" + "\n".join(lines)


def emit_payload(
    runtime: str,
    message: str,
    hook_event: str | None = None,
) -> dict[str, Any]:
    if len(message) > _MESSAGE_CAP:
        message = message[: _MESSAGE_CAP - _TRUNCATION_RESERVE] + "\n…(truncated)"
    if runtime == "claude":
        return {
            "hookSpecificOutput": {
                "hookEventName": hook_event or "PostToolUse",
                "additionalContext": message,
            }
        }
    if runtime == "antigravity":
        return {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": message,
                    }
                }
            ]
        }
    return {
        "additional_context": message,
        "agent_message": message,
    }


def _default_measure_file(path: Path) -> list[dict[str, Any]]:
    from .cli import measure_file

    result = measure_file(path)
    return result if result is not None else []


def _default_measure_plan_dir(path: Path) -> list[dict[str, Any]]:
    from .cli import measure_plan_dir

    result = measure_plan_dir(path)
    return result if result is not None else []


def silent_output(runtime: str) -> str | None:
    return "{}" if runtime == "antigravity" else None


def _skip_antigravity_followup(runtime: str, data: dict[str, Any]) -> bool:
    """Gate Antigravity PreInvocation to invocationNum == 0 (first model call)."""
    if runtime != "antigravity":
        return False
    inv = data.get("invocationNum")
    if inv is None:
        return False
    try:
        return int(inv) != 0
    except TypeError, ValueError:
        return False


def _measure_action(
    action: FileAction | PlanDirAction,
    *,
    runtime: str,
    measure_file_fn: MeasureFileFn | None,
    measure_plan_dir_fn: MeasurePlanDirFn | None,
) -> tuple[list[dict[str, Any]], str | None]:
    file_fn = measure_file_fn or _default_measure_file
    plan_fn = measure_plan_dir_fn or _default_measure_plan_dir
    if isinstance(action, FileAction):
        return file_fn(action.path), ("PostToolUse" if runtime == "claude" else None)
    return plan_fn(action.path), ("UserPromptSubmit" if runtime == "claude" else None)


def run_hook(
    *,
    runtime: str,
    stdin_text: str,
    measure_file_fn: MeasureFileFn | None = None,
    measure_plan_dir_fn: MeasurePlanDirFn | None = None,
) -> str | None:
    """Return inject JSON string, or None/`{}` for silent (fail-open)."""
    if runtime not in ("cursor", "claude", "antigravity"):
        return None
    data = parse_hook_payload(stdin_text)
    if data is None or _skip_antigravity_followup(runtime, data):
        return silent_output(runtime)
    action = resolve_action(data)
    if action is None:
        return silent_output(runtime)
    try:
        files, hook_event = _measure_action(
            action,
            runtime=runtime,
            measure_file_fn=measure_file_fn,
            measure_plan_dir_fn=measure_plan_dir_fn,
        )
    except OSError, TokenizerError:
        return silent_output(runtime)
    message = attention_message(files)
    if message is None:
        return silent_output(runtime)
    return json.dumps(emit_payload(runtime, message, hook_event=hook_event))
