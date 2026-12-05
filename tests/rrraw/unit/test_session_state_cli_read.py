"""Unit tests for session_state_cli read-side commands and plumbing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import session_state_cli as cli


def _write(path: Path, data: Any) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _run(
    capsys: pytest.CaptureFixture[str], argv: list[str]
) -> tuple[int, dict[str, Any]]:
    code = cli.main(argv)
    out = capsys.readouterr().out
    assert out.endswith("\n")
    return code, json.loads(out)


@pytest.fixture
def state_file(tmp_path: Path) -> Path:
    return _write(
        tmp_path / "session-state.json",
        {
            "metadata": {"updated": "2026-01-01"},
            "checkpoint": {"phase": "discovery"},
            "preferences": {"tone": "terse"},
            "resolution": {"mode": "full"},
            "cuts": ["c1"],
            "project_posture": "greenfield",
            "discovery_complete": True,
            "frozen_levels": ["L1"],
            "decisions": [{"id": f"D{i}"} for i in range(1, 6)],
            "assumptions": [{"id": f"A{i}"} for i in range(1, 8)],
            "composed_docs": ["brd.md"],
            "note_sessions": ["s1"],
            "level_facts": {"L1": ["a", "b", "c"], "L2": "scalar"},
            "item_registry": {"R1": "secret-registry"},
        },
    )


# --- _envelope / _fail ---------------------------------------------------


@pytest.mark.parametrize(
    ("ok", "result", "error", "expected_code"),
    [
        (True, {"k": 1}, None, 0),
        (False, None, {"code": "X", "message": "m"}, 1),
    ],
)
def test_envelope_shape_and_exit_code(
    capsys: pytest.CaptureFixture[str],
    ok: bool,
    result: Any,
    error: dict | None,
    expected_code: int,
) -> None:
    code = cli._envelope("cmd", ok=ok, result=result, error=error)
    assert code == expected_code
    assert json.loads(capsys.readouterr().out) == {
        "command": "cmd",
        "ok": ok,
        "result": result,
        "error": error,
    }


def test_fail_builds_error_envelope(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli._fail("view", "BOOM", "went wrong")
    assert code == 1
    assert json.loads(capsys.readouterr().out) == {
        "command": "view",
        "ok": False,
        "result": None,
        "error": {"code": "BOOM", "message": "went wrong"},
    }


# --- _load / _tail -------------------------------------------------------


def test_load_returns_parsed_object(tmp_path: Path) -> None:
    path = _write(tmp_path / "s.json", {"a": 1})
    assert cli._load(path) == {"a": 1}


def test_load_rejects_non_object_root(tmp_path: Path) -> None:
    path = _write(tmp_path / "s.json", [1, 2])
    with pytest.raises(ValueError, match="root must be an object"):
        cli._load(path)


@pytest.mark.parametrize(
    ("items", "n", "expected"),
    [
        ("not-a-list", 3, []),
        ({"a": 1}, 3, []),
        ([1, 2, 3], 0, []),
        ([1, 2, 3], -1, []),
        ([1, 2, 3], 2, [2, 3]),
        ([1, 2, 3], 10, [1, 2, 3]),
    ],
)
def test_tail(items: Any, n: int, expected: list[Any]) -> None:
    assert cli._tail(items, n) == expected


# --- view ----------------------------------------------------------------


def test_view_missing_checkpoint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.json"
    code, env = _run(capsys, ["view", "--path", str(missing)])
    assert code == 1
    assert env["command"] == "view"
    assert env["ok"] is False
    assert env["error"] == {
        "code": "MISSING_CHECKPOINT",
        "message": f"not found: {missing}",
    }


def test_view_status_preset(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(capsys, ["view", "--path", str(state_file), "--preset", "status"])
    assert code == 0
    assert env["result"] == {
        "path": str(state_file),
        "preset": "status",
        "projection": {
            "metadata": {"updated": "2026-01-01"},
            "checkpoint": {"phase": "discovery"},
            "preferences": {"tone": "terse"},
        },
    }


def test_view_tail_preset_uses_requested_lengths(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(
        capsys,
        [
            "view",
            "--path",
            str(state_file),
            "--preset",
            "tail",
            "--decisions",
            "2",
            "--assumptions",
            "2",
        ],
    )
    assert code == 0
    assert env["result"]["projection"] == {
        "decisions_tail": [{"id": "D4"}, {"id": "D5"}],
        "assumptions_tail": [{"id": "A6"}, {"id": "A7"}],
        # list buckets are tailed with the assumptions length; scalars pass through
        "level_facts_tail": {"L1": ["b", "c"], "L2": "scalar"},
    }


def test_view_tail_preset_without_level_facts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {})
    code, env = _run(capsys, ["view", "--path", str(path), "--preset", "tail"])
    assert code == 0
    assert env["result"]["projection"] == {
        "decisions_tail": [],
        "assumptions_tail": [],
        "level_facts_tail": {},
    }


def test_view_default_is_resume_with_default_tails(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(capsys, ["view", "--path", str(state_file)])
    assert code == 0
    assert env["result"]["preset"] == "resume"
    # defaults: 3 decisions, 5 assumptions; item_registry/level_facts never projected
    assert env["result"]["projection"] == {
        "metadata": {"updated": "2026-01-01"},
        "checkpoint": {"phase": "discovery"},
        "preferences": {"tone": "terse"},
        "resolution": {"mode": "full"},
        "cuts": ["c1"],
        "project_posture": "greenfield",
        "discovery_complete": True,
        "frozen_levels": ["L1"],
        "decisions_tail": [{"id": "D3"}, {"id": "D4"}, {"id": "D5"}],
        "assumptions_tail": [{"id": f"A{i}"} for i in range(3, 8)],
        "composed_docs": ["brd.md"],
        "note_sessions": ["s1"],
    }


@pytest.mark.parametrize("preset", ["resume", "status", "tail"])
def test_view_never_projects_item_registry(
    state_file: Path, capsys: pytest.CaptureFixture[str], preset: str
) -> None:
    code = cli.main(["view", "--path", str(state_file), "--preset", preset])
    raw = capsys.readouterr().out
    assert code == 0
    assert "item_registry" not in raw
    assert "secret-registry" not in raw


# --- get -----------------------------------------------------------------


def test_get_missing_checkpoint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(capsys, ["get", "--path", str(tmp_path / "x.json"), "--keys", "a"])
    assert code == 1
    assert env["error"]["code"] == "MISSING_CHECKPOINT"
    assert env["command"] == "get"


@pytest.mark.parametrize("keys", ["", " , ,"])
def test_get_empty_keys_is_invalid_args(
    state_file: Path, capsys: pytest.CaptureFixture[str], keys: str
) -> None:
    code, env = _run(capsys, ["get", "--path", str(state_file), "--keys", keys])
    assert code == 1
    assert env["error"] == {
        "code": "INVALID_ARGS",
        "message": "provide --keys a,b,c",
    }


def test_get_projects_requested_keys_with_whitespace_trim(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(
        capsys, ["get", "--path", str(state_file), "--keys", " checkpoint , cuts "]
    )
    assert code == 0
    assert env["result"] == {
        "path": str(state_file),
        "keys": ["checkpoint", "cuts"],
        "projection": {"checkpoint": {"phase": "discovery"}, "cuts": ["c1"]},
    }


def test_get_blocks_item_registry_by_default(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(
        capsys, ["get", "--path", str(state_file), "--keys", "checkpoint,item_registry"]
    )
    assert code == 1
    assert env["error"] == {
        "code": "READ_BUDGET",
        "message": "item_registry blocked by default "
        "(use --allow-registry only when minting ids)",
    }
    assert env["result"] is None


def test_get_allow_registry_returns_registry(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(
        capsys,
        [
            "get",
            "--path",
            str(state_file),
            "--keys",
            "item_registry",
            "--allow-registry",
        ],
    )
    assert code == 0
    assert env["result"]["projection"] == {"item_registry": {"R1": "secret-registry"}}


def test_get_key_missing(state_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _run(
        capsys, ["get", "--path", str(state_file), "--keys", "checkpoint,ghost"]
    )
    assert code == 1
    assert env["error"] == {
        "code": "KEY_MISSING",
        "message": "missing top-level key: ghost",
    }


# --- dump ----------------------------------------------------------------


def test_dump_requires_i_know(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(capsys, ["dump", "--path", str(state_file)])
    assert code == 1
    assert env["error"] == {
        "code": "READ_BUDGET",
        "message": "full dump forbidden for agents; use view/get, "
        "or pass --i-know (anti-pattern)",
    }


def test_dump_missing_file_with_i_know(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "gone.json"
    code, env = _run(capsys, ["dump", "--path", str(missing), "--i-know"])
    assert code == 1
    assert env["error"] == {
        "code": "MISSING_CHECKPOINT",
        "message": f"not found: {missing}",
    }


def test_dump_success_returns_full_data_with_warning(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    expected = json.loads(state_file.read_text(encoding="utf-8"))
    code, env = _run(capsys, ["dump", "--path", str(state_file), "--i-know"])
    assert code == 0
    assert env["result"] == {
        "path": str(state_file),
        "data": expected,
        "warning": "full dump",
    }


# --- build_parser --------------------------------------------------------


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["view"],  # --path required
        ["get", "--path", "p"],  # --keys required
        ["append-decision", "--path", "p"],  # --json required
        ["append-level-fact", "--path", "p", "--level", "L1"],  # --text required
        ["append-completed", "--path", "p"],  # --id required
        ["view", "--path", "p", "--preset", "bogus"],  # invalid choice
        ["bogus-command"],
    ],
)
def test_parser_rejects_invalid_argv(argv: list[str]) -> None:
    parser = cli.build_parser()
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(argv)
    assert exc.value.code == 2


def test_parser_defaults_for_view() -> None:
    args = cli.build_parser().parse_args(["view", "--path", "p"])
    assert (args.command, args.path, args.preset) == ("view", "p", "resume")
    assert (args.decisions, args.assumptions) == (3, 5)
    assert args.func is cli.cmd_view


@pytest.mark.parametrize(
    ("argv", "func"),
    [
        (["get", "--path", "p", "--keys", "a"], cli.cmd_get),
        (["dump", "--path", "p"], cli.cmd_dump),
        (["append-decision", "--path", "p", "--json", "{}"], cli.cmd_append_decision),
        (
            ["append-assumption", "--path", "p", "--json", "{}"],
            cli.cmd_append_assumption,
        ),
        (["set-checkpoint", "--path", "p", "--json", "{}"], cli.cmd_set_checkpoint),
        (
            ["append-level-fact", "--path", "p", "--level", "L", "--text", "t"],
            cli.cmd_append_level_fact,
        ),
        (["append-completed", "--path", "p", "--id", "x"], cli.cmd_append_completed),
        (["set-resolution", "--path", "p", "--json", "{}"], cli.cmd_set_resolution),
        (["set-metadata", "--path", "p"], cli.cmd_set_metadata),
    ],
)
def test_parser_binds_subcommand_handler(argv: list[str], func: Any) -> None:
    assert cli.build_parser().parse_args(argv).func is func


# --- main ----------------------------------------------------------------


def test_main_dispatches_to_handler(
    state_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, env = _run(
        capsys, ["get", "--path", str(state_file), "--keys", "project_posture"]
    )
    assert code == 0
    assert env["command"] == "get"
    assert env["result"]["projection"] == {"project_posture": "greenfield"}


def test_main_surfaces_non_object_root_as_exception_envelope(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", [1, 2, 3])
    code, env = _run(capsys, ["view", "--path", str(path)])
    assert code == 1
    assert env["command"] == "view"
    assert env["error"] == {
        "code": "EXCEPTION",
        "message": "session-state root must be an object",
    }


def test_main_surfaces_invalid_json_file_as_exception_envelope(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "s.json"
    path.write_text("{not json", encoding="utf-8")
    code, env = _run(capsys, ["get", "--path", str(path), "--keys", "a"])
    assert code == 1
    assert env["command"] == "get"
    assert env["error"]["code"] == "EXCEPTION"
    assert env["error"]["message"].startswith("Expecting property name")
