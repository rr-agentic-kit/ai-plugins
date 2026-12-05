"""Unit tests for auto_learn_script.inject message building and cleanup stub."""

from __future__ import annotations

import pytest
from auto_learn_script.constants import MESSAGE_CAP
from auto_learn_script.inject import (
    build_inject_message,
    emit_cleanup_payload,
    emit_stop_payload,
)
from auto_learn_script.score import SignalHit

TRUNC = "\n…(truncated)"
SKILL = "/ws/plugins/demo/skills/alpha/SKILL.md"


def _msg(signals: list[SignalHit], *, bound: str = SKILL, absorb: str = SKILL) -> str:
    return build_inject_message(bound_skill=bound, absorb_into=absorb, signals=signals)


def test_message_header_and_fields() -> None:
    msg = _msg([SignalHit("reread", "Read a x3")], absorb="/ws/other/SKILL.md")
    lines = msg.split("\n")
    assert lines[0].startswith(
        "Run /recipe-context-engineer --auto-learn on /ws/other/SKILL.md "
    )
    assert "No AskQuestion. Absorb selected skill_gaps." in lines[0]
    assert lines[1] == f"bound_skill={SKILL}"
    assert lines[2] == "absorb_into=/ws/other/SKILL.md"
    assert lines[3] == "signals:"
    assert lines[4:] == ["- reread: Read a x3"]


def test_extreme_flag_text_only_on_extreme_hits() -> None:
    msg = _msg(
        [
            SignalHit("reread", "Read a x6", extreme=True),
            SignalHit("tool_thrash", "8 explores"),
        ]
    )
    assert "- reread [extreme]: Read a x6" in msg.split("\n")
    assert "- tool_thrash: 8 explores" in msg.split("\n")
    assert msg.count("[extreme]") == 1


def test_only_first_five_signals_listed() -> None:
    hits = [SignalHit(f"cls{i}", f"ev{i}") for i in range(8)]
    lines = _msg(hits).split("\n")
    listed = [ln for ln in lines if ln.startswith("- ")]
    assert listed == [f"- cls{i}: ev{i}" for i in range(5)]
    assert "cls5" not in "\n".join(lines)


def test_no_signals_lists_nothing() -> None:
    msg = _msg([])
    assert msg.endswith("signals:")
    assert not any(ln.startswith("- ") for ln in msg.split("\n"))


def test_evidence_secrets_are_redacted() -> None:
    secret = "sk-ABCDEFGHIJKLMNOPQRSTUVWX"
    msg = _msg([SignalHit("bash_info_loop", f"ran curl --token {secret}")])
    assert secret not in msg
    assert "- bash_info_loop: ran curl --token [REDACTED]" in msg


def _base_len() -> int:
    """Message length with a single signal carrying empty evidence."""
    return len(_msg([SignalHit("c", "")]))


def test_message_exactly_at_cap_not_truncated() -> None:
    evidence = "x" * (MESSAGE_CAP - _base_len())
    msg = _msg([SignalHit("c", evidence)])
    assert len(msg) == MESSAGE_CAP
    assert TRUNC not in msg
    assert msg.endswith(evidence)


def test_message_one_over_cap_truncated_with_marker() -> None:
    evidence = "x" * (MESSAGE_CAP - _base_len() + 1)
    msg = _msg([SignalHit("c", evidence)])
    assert len(msg) == MESSAGE_CAP - 20 + len(TRUNC)
    assert msg.endswith(TRUNC)
    assert msg.startswith("Run /recipe-context-engineer --auto-learn on ")


def test_very_long_evidence_keeps_exact_prefix_budget() -> None:
    msg = _msg([SignalHit("c", "y" * 10 * MESSAGE_CAP)])
    assert msg.endswith(TRUNC)
    assert msg.count("y") == MESSAGE_CAP - 20 - _base_len()


@pytest.mark.parametrize("runtime", ["cursor", "claude", "other", ""])
def test_emit_cleanup_payload_returns_none(runtime: str) -> None:
    assert emit_cleanup_payload(runtime) is None


def test_emit_stop_payload_shapes_for_message() -> None:
    msg = _msg([SignalHit("reread", "Read a x3")])
    assert emit_stop_payload("cursor", msg) == {"followup_message": msg}
    claude = emit_stop_payload("claude", msg)
    assert claude["decision"] == "block"
    assert claude["reason"] == msg
    assert claude["hookSpecificOutput"] == {
        "hookEventName": "Stop",
        "additionalContext": msg,
    }
