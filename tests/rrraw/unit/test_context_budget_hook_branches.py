"""Branch tests for context_budget_script.hook (exact-value oracles)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from context_budget_script.hook import (
    FileAction,
    PlanDirAction,
    _default_measure_file,
    _default_measure_plan_dir,
    _workspace_roots,
    emit_payload,
    find_plan_dir,
    parse_hook_payload,
    resolve_action,
    run_hook,
)
from context_budget_script.tokenize import count_tokens

_TRUNCATION_MARKER = "\n…(truncated)"


def _pad_to_tokens(min_tokens: int) -> str:
    chunk = "word " * 50
    text = chunk
    while count_tokens(text) < min_tokens:
        text += chunk
    return text


def _mkplan(root: Path, track: str = "0.1") -> Path:
    plan = root / "docs" / "rr" / track / "plan"
    plan.mkdir(parents=True)
    return plan


# --- parse_hook_payload ----------------------------------------------------


@pytest.mark.parametrize("raw", ["[1, 2]", '"text"', "42", "null", "true"])
def test_parse_hook_payload_non_object_json_is_none(raw: str) -> None:
    assert parse_hook_payload(raw) is None


def test_parse_hook_payload_object_roundtrip() -> None:
    assert parse_hook_payload('{"a": 1}') == {"a": 1}


# --- find_plan_dir ---------------------------------------------------------


def test_find_plan_dir_start_is_plan_dir(tmp_path: Path) -> None:
    plan = _mkplan(tmp_path)
    assert find_plan_dir(plan) == plan


def test_find_plan_dir_from_nested_dir_and_file(tmp_path: Path) -> None:
    plan = _mkplan(tmp_path)
    nested = plan / "deltas"
    nested.mkdir()
    doc = nested / "PRD-1.md"
    doc.write_text("x\n", encoding="utf-8")
    assert find_plan_dir(nested) == plan
    assert find_plan_dir(doc) == plan


def test_find_plan_dir_plan_with_discovery_sibling_outside_docs_rr(
    tmp_path: Path,
) -> None:
    plan = tmp_path / "proj" / "plan"
    plan.mkdir(parents=True)
    (tmp_path / "proj" / "discovery").mkdir()
    assert find_plan_dir(plan / "x.md") == plan


def test_find_plan_dir_plain_plan_dir_without_markers_is_none(
    tmp_path: Path,
) -> None:
    plain = tmp_path / "proj" / "plan"
    plain.mkdir(parents=True)
    assert find_plan_dir(plain) is None


def test_find_plan_dir_descends_to_first_track_with_plan(tmp_path: Path) -> None:
    rr = tmp_path / "docs" / "rr"
    (rr / "0.1").mkdir(parents=True)
    (rr / "0.2" / "plan").mkdir(parents=True)
    (rr / "0.3" / "plan").mkdir(parents=True)
    (rr / "notes.txt").write_text("x\n", encoding="utf-8")
    assert find_plan_dir(tmp_path) == rr / "0.2" / "plan"


@pytest.mark.parametrize("area", ["requirements", "solution"])
def test_find_plan_dir_area_layout(tmp_path: Path, area: str) -> None:
    track = tmp_path / "docs" / "rr" / "0.1"
    nested = track / area / "sub"
    nested.mkdir(parents=True)
    (track / "business").mkdir()
    assert find_plan_dir(nested) == track / area
    assert find_plan_dir(track / "business") == track / area
    assert find_plan_dir(tmp_path) == track / area


def test_find_plan_dir_none_when_nothing_found(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    assert find_plan_dir(empty) is None


@pytest.mark.parametrize(
    ("depth", "found"),
    [(11, True), (12, False)],
)
def test_find_plan_dir_parent_walk_is_capped_at_twelve_levels(
    tmp_path: Path, depth: int, found: bool
) -> None:
    plan = _mkplan(tmp_path)
    deep = tmp_path
    for i in range(depth):
        deep = deep / f"d{i}"
    deep.mkdir(parents=True)
    assert find_plan_dir(deep) == (plan if found else None)


# --- _workspace_roots ------------------------------------------------------


def test_workspace_roots_cwd_string() -> None:
    assert _workspace_roots({"cwd": "/work/a"}) == ["/work/a"]


def test_workspace_roots_list_is_preserved() -> None:
    assert _workspace_roots({"workspace_roots": ["/a", "/b"], "cwd": "/c"}) == [
        "/a",
        "/b",
    ]


def test_workspace_roots_string_roots_wrapped() -> None:
    assert _workspace_roots({"workspace_roots": "/solo"}) == ["/solo"]


def test_workspace_roots_empty_roots_fall_back_to_cwd() -> None:
    assert _workspace_roots({"workspace_roots": [], "cwd": "/fallback"}) == [
        "/fallback"
    ]


@pytest.mark.parametrize(
    "data",
    [{}, {"workspace_roots": []}, {"workspace_roots": [], "cwd": ""}],
)
def test_workspace_roots_nothing_available_is_empty(data: dict[str, Any]) -> None:
    assert _workspace_roots(data) == []


# --- resolve_action --------------------------------------------------------


def test_resolve_action_plan_markdown_file(tmp_path: Path) -> None:
    plan = _mkplan(tmp_path)
    doc = plan / "constitution.md"
    assert resolve_action({"file_path": str(doc)}) == FileAction(path=doc)


def test_resolve_action_cwd_fallback_finds_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proj = tmp_path / "proj"
    plan = _mkplan(proj)
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr(Path, "cwd", lambda: proj)
    action = resolve_action(
        {
            "prompt": "run rr-requirements",
            "cwd": str(empty),
            "workspace_roots": [str(empty)],
        }
    )
    assert action == PlanDirAction(path=plan)


def test_resolve_action_no_roots_uses_cwd_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proj = tmp_path / "proj"
    plan = _mkplan(proj)
    monkeypatch.setattr(Path, "cwd", lambda: proj)
    assert resolve_action({"prompt": "/rr-requirements"}) == PlanDirAction(path=plan)


def test_resolve_action_no_plan_anywhere_is_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.setattr(Path, "cwd", lambda: other)
    action = resolve_action(
        {
            "prompt": "run rr-requirements",
            "cwd": str(empty),
            "workspace_roots": [str(empty)],
        }
    )
    assert action is None


# --- emit_payload ----------------------------------------------------------


def test_emit_payload_truncates_long_message_cursor() -> None:
    payload = emit_payload("cursor", "x" * 10_001)
    expected = "x" * 9900 + _TRUNCATION_MARKER
    assert payload == {"additional_context": expected, "agent_message": expected}
    assert len(expected) == 9900 + len(_TRUNCATION_MARKER)


def test_emit_payload_truncates_long_message_claude() -> None:
    payload = emit_payload("claude", "y" * 20_000)
    assert payload == {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": "y" * 9900 + _TRUNCATION_MARKER,
        }
    }


def test_emit_payload_message_at_cap_is_untouched() -> None:
    message = "z" * 10_000
    assert emit_payload("cursor", message) == {
        "additional_context": message,
        "agent_message": message,
    }


# --- default measure wiring -----------------------------------------------


def test_default_measure_file_missing_path_is_empty_list(tmp_path: Path) -> None:
    assert _default_measure_file(tmp_path / "absent.md") == []


def test_default_measure_file_non_markdown_is_empty_list(tmp_path: Path) -> None:
    path = tmp_path / "data.txt"
    path.write_text("hi\n", encoding="utf-8")
    assert _default_measure_file(path) == []


def test_default_measure_file_real_report(tmp_path: Path) -> None:
    path = _mkplan(tmp_path) / "constitution.md"
    path.write_text("hello world\n", encoding="utf-8")
    assert _default_measure_file(path) == [
        {
            "path": str(path.resolve()),
            "tokens": count_tokens("hello world\n"),
            "tier": "ok",
        }
    ]


def test_default_measure_plan_dir_missing_dir_is_empty_list(tmp_path: Path) -> None:
    assert _default_measure_plan_dir(tmp_path / "absent") == []


def test_default_measure_plan_dir_real_report(tmp_path: Path) -> None:
    plan = _mkplan(tmp_path)
    doc = plan / "constitution.md"
    doc.write_text("hello world\n", encoding="utf-8")
    assert _default_measure_plan_dir(plan) == [
        {
            "path": str(doc.resolve()),
            "tokens": count_tokens("hello world\n"),
            "tier": "ok",
        }
    ]


def test_run_hook_default_wiring_missing_file_is_silent(tmp_path: Path) -> None:
    doc = tmp_path / "docs" / "rr" / "0.1" / "plan" / "ghost.md"
    out = run_hook(runtime="cursor", stdin_text=json.dumps({"file_path": str(doc)}))
    assert out is None


def test_run_hook_default_wiring_soft_file_exact_payload(tmp_path: Path) -> None:
    doc = _mkplan(tmp_path) / "constitution.md"
    text = _pad_to_tokens(5_000)
    doc.write_text(text, encoding="utf-8")
    tokens = count_tokens(text)
    raw = run_hook(runtime="cursor", stdin_text=json.dumps({"file_path": str(doc)}))
    message = (
        "rrraw context budget: plan doc(s) need attention "
        "(tiktoken cl100k_base; soft≥5k hard≥8k):\n"
        f"- {doc.resolve()}: {tokens} tokens (soft) — needs attention; "
        "consider rr-requirements --optimize"
    )
    assert raw is not None
    assert json.loads(raw) == {"additional_context": message, "agent_message": message}


def test_run_hook_default_wiring_plan_dir_prompt(tmp_path: Path) -> None:
    plan = _mkplan(tmp_path)
    (plan / "constitution.md").write_text("tiny\n", encoding="utf-8")
    out = run_hook(
        runtime="claude",
        stdin_text=json.dumps(
            {
                "prompt": "run rr-requirements",
                "cwd": str(tmp_path),
                "workspace_roots": [str(tmp_path)],
            }
        ),
    )
    assert out is None


# --- run_hook failure branches --------------------------------------------


def test_run_hook_unsupported_runtime_never_measures(tmp_path: Path) -> None:
    doc = _mkplan(tmp_path) / "constitution.md"
    calls: list[Path] = []

    def measure(path: Path) -> list[dict[str, Any]]:
        calls.append(path)
        return [{"path": str(path), "tokens": 9000, "tier": "hard"}]

    out = run_hook(
        runtime="vscode",
        stdin_text=json.dumps({"file_path": str(doc)}),
        measure_file_fn=measure,
    )
    assert out is None
    assert calls == []


def test_run_hook_oserror_from_file_measure_is_silent(tmp_path: Path) -> None:
    doc = _mkplan(tmp_path) / "constitution.md"

    def boom(_path: Path) -> list[dict[str, Any]]:
        raise OSError("disk gone")

    out = run_hook(
        runtime="claude",
        stdin_text=json.dumps({"file_path": str(doc)}),
        measure_file_fn=boom,
    )
    assert out is None


def test_run_hook_oserror_from_plan_dir_measure_is_silent(tmp_path: Path) -> None:
    _mkplan(tmp_path)

    def boom(_path: Path) -> list[dict[str, Any]]:
        raise OSError("disk gone")

    out = run_hook(
        runtime="cursor",
        stdin_text=json.dumps(
            {
                "prompt": "run rr-requirements",
                "cwd": str(tmp_path),
                "workspace_roots": [str(tmp_path)],
            }
        ),
        measure_plan_dir_fn=boom,
    )
    assert out is None


def test_run_hook_non_object_payload_is_silent() -> None:
    assert run_hook(runtime="cursor", stdin_text="[1, 2]") is None


def test_run_hook_no_action_is_silent() -> None:
    assert run_hook(runtime="cursor", stdin_text=json.dumps({"other": 1})) is None
