"""Emit runtime-correct Stop inject JSON for auto-learn."""

from __future__ import annotations

from typing import Any

from .constants import MAX_INJECTED_SIGNALS, MESSAGE_CAP, TRUNCATION_RESERVE
from .redact import redact_secrets
from .score import SignalHit


def build_inject_message(
    *,
    bound_skill: str,
    absorb_into: str,
    signals: list[SignalHit],
) -> str:
    lines = [
        "Run /recipe-context-engineer --auto-learn on "
        f"{absorb_into} using this session as the miss source. "
        "No AskQuestion. Absorb selected skill_gaps.",
        f"bound_skill={bound_skill}",
        f"absorb_into={absorb_into}",
        "signals:",
    ]
    for hit in signals[:MAX_INJECTED_SIGNALS]:
        flag = " [extreme]" if hit.extreme else ""
        evidence = redact_secrets(hit.evidence)
        lines.append(f"- {hit.class_id}{flag}: {evidence}")
    message = "\n".join(lines)
    if len(message) > MESSAGE_CAP:
        message = message[: MESSAGE_CAP - TRUNCATION_RESERVE] + "\n…(truncated)"
    return message


def emit_stop_payload(runtime: str, message: str) -> dict[str, Any]:
    """
    Cursor: followup_message (auto-submits next turn).
    Antigravity: decision continue + reason (strict Stop protojson schema).
    Claude: decision block + reason (keeps conversation; additionalContext alone
    can be soft — lock block+reason in tests).
    """
    if runtime == "cursor":
        return {"followup_message": message}
    if runtime == "antigravity":
        return {"decision": "continue", "reason": message}
    return {
        "decision": "block",
        "reason": message,
        "hookSpecificOutput": {
            "hookEventName": "Stop",
            "additionalContext": message,
        },
    }


def emit_cleanup_payload(runtime: str) -> dict[str, Any] | None:
    """SessionEnd: no inject — empty/silent."""
    del runtime  # parity stub; hosts ignore SessionEnd response.
    return None
