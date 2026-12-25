"""Branch tests for context_budget_script.cli (error paths, hook mode, main dispatch)."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from context_budget_script import SOFT_THRESHOLD, hook
from context_budget_script.cli import (
    _report_file,
    main,
    measure_file,
    measure_plan_dir,
    require_python,
    run_file,
    run_hook_mode,
    run_plan_dir,
)
from context_budget_script.hook import emit_payload
from context_budget_script.tokenize import count_tokens


class _BrokenStdin:
    def read(self) -> str:
        raise OSError("stdin closed")


def _set_stdin(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(text))


def _deny_read(monkeypatch: pytest.MonkeyPatch, *names: str) -> None:
    """Make Path.read_text raise OSError('denied') for files with these names."""
    original = Path.read_text

    def fake(self: Path, *args: Any, **kwargs: Any) -> str:
        if self.name in names:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", fake)


@pytest.fixture
def plan_dir(tmp_path: Path) -> Path:
    plan = tmp_path / "docs" / "rr" / "0.1" / "plan"
    plan.mkdir(parents=True)
    return plan


def _pad(min_tokens: int) -> str:
    text = "word " * 50
    while count_tokens(text) < min_tokens:
        text += "word " * 50
    return text


# --- require_python ---


def test_require_python_old_interpreter_exits_127(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "version_info", (3, 13, 0, "final", 0))
    with pytest.raises(SystemExit) as exc:
        require_python()
    assert exc.value.code == 127
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "context_budget: need CPython 3.14+ with tiktoken "
        "(uv sync --all-groups from monorepo root)\n"
    )


def test_main_old_interpreter_exits_127_before_parsing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "version_info", (3, 13, 0, "final", 0))
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 127


def test_require_python_current_interpreter_is_silent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    require_python()
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


# --- _report_file / measure_file ---


def test_report_file_unreadable_prints_and_returns_none(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target = tmp_path / "notes.md"
    target.write_text("hello\n", encoding="utf-8")
    _deny_read(monkeypatch, "notes.md")

    assert _report_file(target) is None
    assert capsys.readouterr().err == f"context_budget: cannot read {target}: denied\n"


def test_report_file_readable_returns_exact_report(tmp_path: Path) -> None:
    target = tmp_path / "notes.md"
    target.write_text("hello world\n", encoding="utf-8")

    assert _report_file(target) == {
        "path": str(target.resolve()),
        "tokens": count_tokens("hello world\n"),
        "tier": "ok",
    }


def test_measure_file_not_a_file_returns_none(tmp_path: Path) -> None:
    assert measure_file(tmp_path / "missing.md") is None
    assert measure_file(tmp_path) is None


def test_measure_file_non_markdown_returns_empty_list(tmp_path: Path) -> None:
    target = tmp_path / "data.yaml"
    target.write_text("a: 1\n", encoding="utf-8")
    assert measure_file(target) == []


def test_measure_file_uppercase_extension_is_markdown(tmp_path: Path) -> None:
    target = tmp_path / "NOTES.MD"
    target.write_text("hello\n", encoding="utf-8")
    reports = measure_file(target)
    assert reports is not None
    assert [report["tokens"] for report in reports] == [count_tokens("hello\n")]


def test_measure_file_unreadable_markdown_returns_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "notes.md"
    target.write_text("hello\n", encoding="utf-8")
    _deny_read(monkeypatch, "notes.md")
    assert measure_file(target) is None


# --- measure_plan_dir ---


def test_measure_plan_dir_not_a_dir_returns_none(tmp_path: Path) -> None:
    assert measure_plan_dir(tmp_path / "missing") is None


def test_measure_plan_dir_skips_non_markdown_linked_files(plan_dir: Path) -> None:
    (plan_dir / "constitution.md").write_text(
        "See [cfg](settings.yaml).\n", encoding="utf-8"
    )
    (plan_dir / "settings.yaml").write_text("a: 1\n", encoding="utf-8")

    assert measure_plan_dir(plan_dir) == [
        {
            "path": str((plan_dir / "constitution.md").resolve()),
            "tokens": count_tokens("See [cfg](settings.yaml).\n"),
            "tier": "ok",
        }
    ]


def test_measure_plan_dir_skips_unreadable_report(
    plan_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (plan_dir / "good.md").write_text("fine\n", encoding="utf-8")
    (plan_dir / "bad.md").write_text("secret\n", encoding="utf-8")
    _deny_read(monkeypatch, "bad.md")

    reports = measure_plan_dir(plan_dir)

    assert reports == [
        {
            "path": str((plan_dir / "good.md").resolve()),
            "tokens": count_tokens("fine\n"),
            "tier": "ok",
        }
    ]


# --- run_file / run_plan_dir ---


def test_run_file_not_a_file_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.md"
    assert run_file(missing) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"context_budget: not a file: {missing}\n"


def test_run_file_unreadable_exits_2(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target = tmp_path / "notes.md"
    target.write_text("hello\n", encoding="utf-8")
    _deny_read(monkeypatch, "notes.md")

    assert run_file(target) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"context_budget: cannot read {target}: denied\n"


def test_run_file_non_markdown_emits_empty_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "data.txt"
    target.write_text("x\n", encoding="utf-8")

    assert run_file(target) == 0
    assert json.loads(capsys.readouterr().out) == {"files": []}


def test_run_plan_dir_not_a_dir_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing"
    assert run_plan_dir(missing) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"context_budget: not a directory: {missing}\n"


# --- run_hook_mode ---


def test_run_hook_mode_writes_inject_json_with_newline_appended(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(hook, "run_hook", lambda **_: '{"inject": true}')
    _set_stdin(monkeypatch, "{}")

    assert run_hook_mode("cursor") == 0
    assert capsys.readouterr().out == '{"inject": true}\n'


def test_run_hook_mode_keeps_single_trailing_newline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(hook, "run_hook", lambda **_: '{"inject": true}\n')
    _set_stdin(monkeypatch, "{}")

    assert run_hook_mode("claude") == 0
    assert capsys.readouterr().out == '{"inject": true}\n'


def test_run_hook_mode_passes_runtime_and_stdin_to_run_hook(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    def fake(**kwargs: Any) -> None:
        seen.update(kwargs)

    monkeypatch.setattr(hook, "run_hook", fake)
    _set_stdin(monkeypatch, '{"a": 1}')

    assert run_hook_mode("claude") == 0
    assert seen == {"runtime": "claude", "stdin_text": '{"a": 1}'}


def test_run_hook_mode_silent_when_run_hook_returns_none(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(hook, "run_hook", lambda **_: None)
    _set_stdin(monkeypatch, "{}")

    assert run_hook_mode("cursor") == 0
    assert capsys.readouterr().out == ""


def test_run_hook_mode_stdin_oserror_returns_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", _BrokenStdin())

    assert run_hook_mode("cursor") == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


def test_run_hook_mode_run_hook_exception_fails_open(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(**_: Any) -> str:
        raise RuntimeError("boom")

    monkeypatch.setattr(hook, "run_hook", boom)
    _set_stdin(monkeypatch, "{}")

    assert run_hook_mode("claude") == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


def test_run_hook_mode_end_to_end_soft_plan_file(
    plan_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    text = _pad(SOFT_THRESHOLD)
    target = plan_dir / "architecture.md"
    target.write_text(text, encoding="utf-8")
    _set_stdin(monkeypatch, json.dumps({"file_path": str(target)}))

    assert run_hook_mode("cursor") == 0

    message = (
        "rrraw context budget: plan doc(s) need attention "
        "(tiktoken cl100k_base; soft≥5k hard≥8k):\n"
        f"- {target.resolve()}: {count_tokens(text)} tokens (soft) — "
        "needs attention; consider rr-requirements --optimize"
    )
    assert capsys.readouterr().out == json.dumps(emit_payload("cursor", message)) + "\n"


# --- main ---


def test_main_hook_without_runtime_is_parser_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--hook"])
    assert exc.value.code == 2
    assert "--hook requires --runtime cursor|claude" in capsys.readouterr().err


def test_main_hook_with_runtime_dispatches_to_hook_mode(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(hook, "run_hook", lambda **_: '{"ok": 1}')
    _set_stdin(monkeypatch, "{}")

    assert main(["--hook", "--runtime", "claude"]) == 0
    assert capsys.readouterr().out == '{"ok": 1}\n'


def test_main_no_mode_is_parser_error_naming_required_group(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2
    assert (
        "one of the arguments --file --plan-dir --hook --pack is required"
        in capsys.readouterr().err
    )


def test_main_modes_are_mutually_exclusive(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--file", "a.md", "--plan-dir", "b"])
    assert exc.value.code == 2
    assert "not allowed with argument --file" in capsys.readouterr().err


def test_main_invalid_runtime_choice_rejected(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--hook", "--runtime", "vscode"])
    assert exc.value.code == 2
    assert "invalid choice: 'vscode'" in capsys.readouterr().err


def test_main_file_ok_prints_report_exit_0(
    plan_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = plan_dir / "constitution.md"
    target.write_text("hello world\n", encoding="utf-8")

    assert main(["--file", str(target)]) == 0

    assert json.loads(capsys.readouterr().out) == {
        "files": [
            {
                "path": str(target.resolve()),
                "tokens": count_tokens("hello world\n"),
                "tier": "ok",
            }
        ]
    }


def test_main_file_soft_exit_0(
    plan_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = plan_dir / "architecture.md"
    target.write_text(_pad(SOFT_THRESHOLD), encoding="utf-8")

    assert main(["--file", str(target)]) == 0
    assert [f["tier"] for f in json.loads(capsys.readouterr().out)["files"]] == ["soft"]


def test_main_file_missing_exit_2_with_resolved_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.md"

    assert main(["--file", str(missing)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"context_budget: not a file: {missing.resolve()}\n"


def test_main_plan_dir_reports_plan_and_linked_docs(
    plan_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (plan_dir / "deltas").mkdir()
    (plan_dir / "constitution.md").write_text(
        "See [delta](deltas/PRD-1.md).\n", encoding="utf-8"
    )
    (plan_dir / "deltas" / "PRD-1.md").write_text("delta\n", encoding="utf-8")

    assert main(["--plan-dir", str(plan_dir)]) == 0

    files = json.loads(capsys.readouterr().out)["files"]
    assert [(Path(f["path"]).name, f["tier"]) for f in files] == [
        ("constitution.md", "ok"),
        ("PRD-1.md", "ok"),
    ]


def test_main_plan_dir_hard_doc_exit_1(
    plan_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from context_budget_script import HARD_THRESHOLD

    (plan_dir / "architecture.md").write_text(_pad(HARD_THRESHOLD), encoding="utf-8")

    assert main(["--plan-dir", str(plan_dir)]) == 1
    files = json.loads(capsys.readouterr().out)["files"]
    assert [(Path(f["path"]).name, f["tier"]) for f in files] == [
        ("architecture.md", "hard")
    ]


def test_main_plan_dir_missing_exit_2_with_resolved_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope"

    assert main(["--plan-dir", str(missing)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"context_budget: not a directory: {missing.resolve()}\n"
