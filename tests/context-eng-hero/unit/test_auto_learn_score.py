"""Boundary tests for auto_learn_script.score (thrash, reread, retry, correction)."""

from __future__ import annotations

from typing import Any

import pytest
from auto_learn_script.constants import (
    BASH_INFO_MIN,
    EXTREME_REREAD,
    EXTREME_THRASH,
    REREAD_MIN,
    THRASH_MIN,
    THRASH_WINDOW,
)
from auto_learn_script.score import (
    _explore_streak,
    _tail_explore_streak,
    fingerprint_cmd,
    score_correction,
    score_events,
    score_reread,
    score_tool_fail_retry,
    score_tool_thrash,
)


def _ev(tool: str, **extra: Any) -> dict[str, Any]:
    return {"tool": tool, **extra}


def _grep(n: int) -> list[dict[str, Any]]:
    return [_ev("Grep", fingerprint=f"p{i}") for i in range(n)]


def _reads(path: str, n: int) -> list[dict[str, Any]]:
    return [_ev("Read", path=path) for _ in range(n)]


# --- _explore_streak -------------------------------------------------------


def test_explore_streak_empty() -> None:
    assert _explore_streak([]) == 0


def test_explore_streak_unknown_tool_resets_streak() -> None:
    events = [_ev("Read"), _ev("Read"), _ev("Mystery"), _ev("Read")]
    assert _explore_streak(events) == 2


def test_explore_streak_write_tool_resets_streak() -> None:
    events = [_ev("Read"), _ev("Grep"), _ev("Edit"), _ev("Read")]
    assert _explore_streak(events) == 2


def test_explore_streak_lowercase_names_count() -> None:
    events = [_ev("read"), _ev("GREP"), _ev("glob")]
    assert _explore_streak(events) == 3


def test_explore_streak_tool_name_alias_key() -> None:
    events = [{"tool_name": "Read"}, {"tool_name": "Grep"}]
    assert _explore_streak(events) == 2


# --- _tail_explore_streak --------------------------------------------------


def test_tail_streak_non_explore_tool_ends_tail() -> None:
    events = [_ev("Read"), _ev("Read"), _ev("Mystery")]
    assert _tail_explore_streak(events) == 0
    events = [_ev("Mystery"), _ev("Read"), _ev("Read")]
    assert _tail_explore_streak(events) == 2


def test_tail_streak_write_tool_ends_tail() -> None:
    events = [_ev("Read"), _ev("Read"), _ev("Write"), _ev("Read")]
    assert _tail_explore_streak(events) == 1


def test_tail_streak_case_sensitive_pins_current_behaviour() -> None:
    """Pin: tail streak ignores lowercase names that _explore_streak accepts."""
    events = [_ev("read"), _ev("read"), _ev("read")]
    assert _explore_streak(events) == 3
    assert _tail_explore_streak(events) == 0


@pytest.mark.xfail(
    strict=True,
    reason=(
        "likely defect: _tail_explore_streak is case-sensitive while "
        "_explore_streak accepts EXPLORE_TOOLS_LOWER"
    ),
)
def test_tail_streak_parity_with_explore_streak_on_lowercase() -> None:
    events = [_ev("read"), _ev("grep"), _ev("glob")]
    assert _tail_explore_streak(events) == _explore_streak(events)


# --- score_tool_thrash -----------------------------------------------------


def test_thrash_empty_events() -> None:
    assert score_tool_thrash([]) is None


def test_thrash_below_min_is_none() -> None:
    assert score_tool_thrash(_grep(THRASH_MIN - 1)) is None


def test_thrash_at_min_fires_non_extreme() -> None:
    hit = score_tool_thrash(_grep(THRASH_MIN))
    assert hit is not None
    assert hit.class_id == "tool_thrash"
    assert hit.extreme is False
    assert hit.evidence == f"{THRASH_MIN} consecutive explore tools with no write"


def test_thrash_just_below_extreme_is_not_extreme() -> None:
    hit = score_tool_thrash(_grep(EXTREME_THRASH - 1))
    assert hit is not None
    assert hit.extreme is False
    assert hit.evidence.startswith(f"{EXTREME_THRASH - 1} consecutive")


def test_thrash_at_extreme_is_extreme() -> None:
    hit = score_tool_thrash(_grep(EXTREME_THRASH))
    assert hit is not None
    assert hit.class_id == "tool_thrash"
    assert hit.extreme is True
    assert hit.evidence.startswith(f"{EXTREME_THRASH} consecutive")


def test_thrash_write_in_middle_prevents_hit() -> None:
    events = [*_grep(THRASH_MIN - 1), _ev("Edit"), *_grep(THRASH_MIN - 1)]
    assert score_tool_thrash(events) is None


def test_thrash_window_caps_lowercase_streak_at_window_size() -> None:
    # Lowercase names only count via the windowed streak (tail is case-sensitive).
    events = [_ev("grep") for _ in range(EXTREME_THRASH + 3)]
    hit = score_tool_thrash(events)
    assert hit is not None
    assert hit.extreme is False
    assert hit.evidence.startswith(f"{THRASH_WINDOW} consecutive")


# --- score_reread ----------------------------------------------------------


def test_reread_no_read_events() -> None:
    assert score_reread([_ev("Grep", path="a"), _ev("Bash", cmd="ls")]) is None
    assert score_reread([]) is None


def test_reread_empty_path_ignored() -> None:
    events = [_ev("Read", path="") for _ in range(EXTREME_REREAD + 2)]
    events += [_ev("Read") for _ in range(EXTREME_REREAD + 2)]
    assert score_reread(events) is None


def test_reread_below_min_is_none() -> None:
    assert score_reread(_reads("a.py", REREAD_MIN - 1)) is None


def test_reread_at_min_fires_non_extreme() -> None:
    hit = score_reread(_reads("a.py", REREAD_MIN))
    assert hit is not None
    assert hit.class_id == "reread"
    assert hit.extreme is False
    assert hit.evidence == f"Read a.py x{REREAD_MIN}"


def test_reread_just_below_extreme_not_extreme() -> None:
    hit = score_reread(_reads("a.py", EXTREME_REREAD - 1))
    assert hit is not None
    assert hit.extreme is False
    assert hit.evidence == f"Read a.py x{EXTREME_REREAD - 1}"


def test_reread_at_extreme_is_extreme() -> None:
    hit = score_reread(_reads("a.py", EXTREME_REREAD))
    assert hit is not None
    assert hit.extreme is True
    assert hit.evidence == f"Read a.py x{EXTREME_REREAD}"


def test_reread_distinct_paths_do_not_combine() -> None:
    events = _reads("a.py", REREAD_MIN - 1) + _reads("b.py", REREAD_MIN - 1)
    assert score_reread(events) is None


def test_reread_ignores_non_read_tools_on_same_path() -> None:
    events = _reads("a.py", REREAD_MIN - 1) + [_ev("Grep", path="a.py")] * 5
    assert score_reread(events) is None


# --- score_tool_fail_retry -------------------------------------------------


def test_fail_retry_empty_tool_name_skipped() -> None:
    events: list[dict[str, Any]] = [
        {"failed": True, "path": "a"},
        {"path": "a"},
    ]
    assert score_tool_fail_retry(events) is None


def test_fail_retry_failed_event_never_retried() -> None:
    events = [_ev("Read", path="a", failed=True), _ev("Read", path="b")]
    assert score_tool_fail_retry(events) is None


def test_fail_retry_only_failures_no_events_after() -> None:
    assert score_tool_fail_retry([_ev("Read", path="a", failed=True)]) is None


def test_fail_retry_retry_also_failed_is_not_a_retry() -> None:
    events = [
        _ev("Read", path="a", failed=True),
        _ev("Read", path="a", failed=True),
    ]
    assert score_tool_fail_retry(events) is None


def test_fail_retry_success_before_failure_does_not_count() -> None:
    events = [_ev("Read", path="a"), _ev("Read", path="a", failed=True)]
    assert score_tool_fail_retry(events) is None


def test_fail_retry_different_tool_same_path_is_not_retry() -> None:
    events = [_ev("Read", path="a", failed=True), _ev("Grep", path="a")]
    assert score_tool_fail_retry(events) is None


def test_fail_retry_hit_fields() -> None:
    events = [
        _ev("Read", path="a", failed=True),
        _ev("Grep", path="z"),
        _ev("Read", path="a"),
    ]
    hit = score_tool_fail_retry(events)
    assert hit is not None
    assert hit.class_id == "tool_fail_retry"
    assert hit.extreme is False
    assert hit.evidence == "Read failed then retried (a)"


def test_fail_retry_no_path_label() -> None:
    events = [_ev("Bash", failed=True), _ev("Bash")]
    hit = score_tool_fail_retry(events)
    assert hit is not None
    assert hit.evidence == "Bash failed then retried (no-path)"


def test_fail_retry_matches_on_cmd_fingerprint() -> None:
    events = [_ev("Bash", cmd="make", failed=True), _ev("Bash", cmd="make")]
    hit = score_tool_fail_retry(events)
    assert hit is not None
    assert "make" in hit.evidence


# --- score_correction ------------------------------------------------------

_THRASH_EVENTS = _grep(THRASH_MIN)


@pytest.mark.parametrize("text", [None, ""])
def test_correction_empty_text_is_none(text: str | None) -> None:
    assert score_correction(_THRASH_EVENTS, text) is None


def test_correction_no_lexicon_match_is_none() -> None:
    assert score_correction(_THRASH_EVENTS, "looks great, thanks") is None


def test_correction_word_boundary_not_substring() -> None:
    assert score_correction(_THRASH_EVENTS, "wrongdoing is unrelated") is None


@pytest.mark.parametrize(
    "phrase",
    [
        "wrong",
        "don't",
        "do not",
        "stop doing",
        "you should have",
        "instead of",
        "not what i asked",
        "not what i meant",
        "incorrect",
        "fix this",
    ],
)
def test_correction_each_lexicon_alternative_fires_with_thrash(phrase: str) -> None:
    hit = score_correction(_THRASH_EVENTS, f"Hey, {phrase.upper()} here")
    assert hit is not None
    assert hit.class_id == "correction"
    assert hit.extreme is False
    assert hit.evidence == f"user correction '{phrase.upper()}' with prior thrash"


def test_correction_with_correction_text_but_no_explore_tools_is_none() -> None:
    assert score_correction([], "that is wrong") is None
    assert score_correction(_grep(2), "that is wrong") is None


def test_correction_fewer_than_three_explore_tools_is_none() -> None:
    events = [_ev("Read"), _ev("Edit"), _ev("Read")]
    assert score_correction(events, "that is wrong") is None


def test_correction_soft_thrash_three_explore_tools_fires() -> None:
    events = [_ev("Read"), _ev("Edit"), _ev("Read"), _ev("Edit"), _ev("Read")]
    assert score_tool_thrash(events) is None  # prove it is the soft path
    hit = score_correction(events, "that is wrong")
    assert hit is not None
    assert hit.class_id == "correction"


def test_correction_soft_thrash_only_counts_last_window() -> None:
    events = _grep(3) + [_ev("Edit") for _ in range(THRASH_WINDOW)]
    assert score_correction(events, "that is wrong") is None


# --- score_events ----------------------------------------------------------


def _ids(hits: list[Any]) -> set[str]:
    return {h.class_id for h in hits}


def test_score_events_empty() -> None:
    assert score_events([], skill_bound=True) == []


def test_score_events_bash_info_loop_requires_skill_bound() -> None:
    events = [_ev("Bash", cmd="ls -la") for _ in range(BASH_INFO_MIN)]
    bound = score_events(events, skill_bound=True)
    assert _ids(bound) == {"bash_info_loop"}
    assert bound[0].evidence.startswith(f"{BASH_INFO_MIN} discovery Bash")
    assert "ls -la" in bound[0].evidence
    assert score_events(events, skill_bound=False) == []


def test_score_events_bash_info_loop_below_min() -> None:
    events = [_ev("Bash", cmd="ls -la") for _ in range(BASH_INFO_MIN - 1)]
    assert score_events(events, skill_bound=True) == []


def test_score_events_correction_aggregated_with_thrash() -> None:
    hits = score_events(
        _grep(THRASH_MIN),
        skill_bound=False,
        last_user_text="that is wrong",
    )
    assert _ids(hits) == {"tool_thrash", "correction"}
    assert len(hits) == 2


def test_score_events_last_user_text_plumbing() -> None:
    events = _grep(THRASH_MIN)
    without = score_events(events, skill_bound=False)
    assert _ids(without) == {"tool_thrash"}
    neutral = score_events(events, skill_bound=False, last_user_text="all good")
    assert _ids(neutral) == {"tool_thrash"}


def test_score_events_all_classes_distinct() -> None:
    events = (
        [_ev("Read", path="x", failed=True)]
        + _reads("x", REREAD_MIN)
        + [_ev("Bash", cmd="ls") for _ in range(BASH_INFO_MIN)]
        + _grep(THRASH_MIN)
    )
    hits = score_events(events, skill_bound=True, last_user_text="you should have")
    assert _ids(hits) == {
        "tool_thrash",
        "reread",
        "tool_fail_retry",
        "bash_info_loop",
        "correction",
    }
    assert len(hits) == 5


# --- fingerprint_cmd -------------------------------------------------------


def test_fingerprint_empty_and_none() -> None:
    assert fingerprint_cmd("") == ""
    assert fingerprint_cmd(None) == ""  # type: ignore[arg-type]
    assert fingerprint_cmd("   \n\t ") == ""


def test_fingerprint_collapses_whitespace_and_strips() -> None:
    assert fingerprint_cmd("  ls   -la\n\t/tmp  ") == "ls -la /tmp"


def test_fingerprint_truncates_at_default_120() -> None:
    assert len(fingerprint_cmd("x" * 119)) == 119
    assert fingerprint_cmd("x" * 120) == "x" * 120
    assert fingerprint_cmd("x" * 121) == "x" * 120
    assert len(fingerprint_cmd("x" * 500)) == 120


def test_fingerprint_custom_max_len() -> None:
    assert fingerprint_cmd("abcdefghij", max_len=4) == "abcd"


def test_fingerprint_truncates_after_collapse() -> None:
    # 200 spaces collapse to one before the cut, so the tail survives.
    assert fingerprint_cmd("a" + " " * 200 + "b", max_len=3) == "a b"


def test_fingerprint_redacts_secrets_before_truncation() -> None:
    out = fingerprint_cmd("curl --token supersecretvalue https://x")
    assert "supersecretvalue" not in out
    assert "[REDACTED]" in out
