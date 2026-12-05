"""Unit tests for session_state_cli mutating commands and atomic writes."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
import session_state_cli as cli


def _write(path: Path, data: Any) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _disk(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _run(
    capsys: pytest.CaptureFixture[str], argv: list[str]
) -> tuple[int, dict[str, Any]]:
    code = cli.main(argv)
    return code, json.loads(capsys.readouterr().out)


def _assert_failure_leaves_file_unchanged(
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
    path: Path,
    code_name: str,
) -> dict[str, Any]:
    before = path.read_bytes()
    code, env = _run(capsys, argv)
    assert code == 1
    assert env["ok"] is False
    assert env["result"] is None
    assert env["error"]["code"] == code_name
    assert path.read_bytes() == before
    return env


# --- _atomic_write -------------------------------------------------------


def test_atomic_write_creates_parent_and_writes_formatted_json(
    tmp_path: Path,
) -> None:
    target = tmp_path / "nested" / "deeper" / "state.json"
    cli._atomic_write(target, {"k": "é", "n": [1]})
    assert target.read_text(encoding="utf-8") == (
        '{\n  "k": "é",\n  "n": [\n    1\n  ]\n}\n'
    )
    assert [p.name for p in target.parent.iterdir()] == ["state.json"]


def test_atomic_write_replaces_existing_file(tmp_path: Path) -> None:
    target = _write(tmp_path / "state.json", {"old": True})
    cli._atomic_write(target, {"new": True})
    assert _disk(target) == {"new": True}
    assert [p.name for p in tmp_path.iterdir()] == ["state.json"]


def test_atomic_write_cleans_tmp_and_keeps_original_on_replace_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = _write(tmp_path / "state.json", {"old": True})
    original = target.read_bytes()

    def boom(src: str, dst: Path) -> None:
        raise RuntimeError("replace failed")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(RuntimeError, match="replace failed"):
        cli._atomic_write(target, {"new": True})
    assert target.read_bytes() == original
    assert [p.name for p in tmp_path.iterdir()] == ["state.json"]


def test_atomic_write_cleanup_tolerates_already_removed_tmp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "state.json"

    def boom(src: str, dst: Path) -> None:
        os.unlink(src)  # tmp vanishes before cleanup; unlink must not mask the error
        raise RuntimeError("replace failed")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(RuntimeError, match="replace failed"):
        cli._atomic_write(target, {"new": True})
    assert list(tmp_path.iterdir()) == []


# --- _parse_json_arg -----------------------------------------------------


def test_parse_json_arg_valid() -> None:
    assert cli._parse_json_arg('{"a": 1}', "cmd") == ({"a": 1}, None)


def test_parse_json_arg_invalid_returns_failure_code(
    capsys: pytest.CaptureFixture[str],
) -> None:
    value, err = cli._parse_json_arg("{nope", "cmd")
    assert value is None
    assert err == 1
    env = json.loads(capsys.readouterr().out)
    assert env["command"] == "cmd"
    assert env["error"]["code"] == "INVALID_JSON"
    assert env["error"]["message"].startswith("Expecting property name")


# --- shared failure matrix ----------------------------------------------

_JSON_COMMANDS = [
    "append-decision",
    "append-assumption",
    "set-checkpoint",
    "set-resolution",
]


@pytest.mark.parametrize(
    "argv_tail",
    [
        ["append-decision", "--json", "{}"],
        ["append-assumption", "--json", "{}"],
        ["set-checkpoint", "--json", "{}"],
        ["append-level-fact", "--level", "L1", "--text", "t"],
        ["append-completed", "--id", "x"],
        ["set-resolution", "--json", "{}"],
        ["set-metadata", "--updated", "now"],
    ],
)
def test_every_mutator_reports_missing_checkpoint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv_tail: list[str]
) -> None:
    missing = tmp_path / "absent.json"
    code, env = _run(capsys, [argv_tail[0], "--path", str(missing), *argv_tail[1:]])
    assert code == 1
    assert env["command"] == argv_tail[0]
    assert env["error"] == {
        "code": "MISSING_CHECKPOINT",
        "message": f"not found: {missing}",
    }
    assert not missing.exists()


@pytest.mark.parametrize("command", _JSON_COMMANDS)
def test_json_mutators_reject_invalid_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    path = _write(tmp_path / "s.json", {"decisions": [], "assumptions": []})
    _assert_failure_leaves_file_unchanged(
        capsys, [command, "--path", str(path), "--json", "{bad"], path, "INVALID_JSON"
    )


@pytest.mark.parametrize(
    ("command", "message"),
    [
        ("append-decision", "decision must be a JSON object"),
        ("append-assumption", "assumption must be a JSON object"),
        ("set-checkpoint", "checkpoint patch must be an object"),
        ("set-resolution", "resolution must be an object"),
    ],
)
@pytest.mark.parametrize("raw", ["[1]", '"str"', "3", "null"])
def test_json_mutators_reject_non_object_payload(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    command: str,
    message: str,
    raw: str,
) -> None:
    path = _write(tmp_path / "s.json", {"decisions": [], "assumptions": []})
    env = _assert_failure_leaves_file_unchanged(
        capsys, [command, "--path", str(path), "--json", raw], path, "INVALID_JSON"
    )
    assert env["error"]["message"] == message
    assert env["command"] == command


# --- append-decision -----------------------------------------------------


def test_append_decision_appends_and_stamps_updated(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"decisions": [{"id": "D1"}]})
    code, env = _run(
        capsys,
        [
            "append-decision",
            "--path",
            str(path),
            "--json",
            '{"id": "D2", "why": "x"}',
            "--updated",
            "2026-02-02",
        ],
    )
    assert code == 0
    assert env["result"] == {"path": str(path), "id": "D2", "decisions_len": 2}
    assert _disk(path) == {
        "decisions": [{"id": "D1"}, {"id": "D2", "why": "x"}],
        "metadata": {"updated": "2026-02-02"},
    }


def test_append_decision_creates_decisions_list_without_updated(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {})
    code, env = _run(
        capsys, ["append-decision", "--path", str(path), "--json", '{"why": "y"}']
    )
    assert code == 0
    assert env["result"] == {"path": str(path), "id": None, "decisions_len": 1}
    assert _disk(path) == {"decisions": [{"why": "y"}]}


def test_append_decision_updated_skipped_when_metadata_not_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"metadata": "legacy"})
    code, _ = _run(
        capsys,
        [
            "append-decision",
            "--path",
            str(path),
            "--json",
            '{"id": "D1"}',
            "--updated",
            "t",
        ],
    )
    assert code == 0
    assert _disk(path) == {"metadata": "legacy", "decisions": [{"id": "D1"}]}


def test_append_decision_shape_error_when_decisions_not_list(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"decisions": {"a": 1}})
    env = _assert_failure_leaves_file_unchanged(
        capsys,
        ["append-decision", "--path", str(path), "--json", '{"id": "D1"}'],
        path,
        "SHAPE",
    )
    assert env["error"]["message"] == "decisions is not a list"


# --- append-assumption ---------------------------------------------------


def test_append_assumption_appends_new_id(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"assumptions": [{"id": "A1", "t": "a"}]})
    code, env = _run(
        capsys,
        ["append-assumption", "--path", str(path), "--json", '{"id": "A2", "t": "b"}'],
    )
    assert code == 0
    assert env["result"] == {"path": str(path), "id": "A2", "assumptions_len": 2}
    assert _disk(path) == {
        "assumptions": [{"id": "A1", "t": "a"}, {"id": "A2", "t": "b"}]
    }


def test_append_assumption_upserts_by_id_with_merge(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(
        tmp_path / "s.json",
        {"assumptions": ["scalar-row", {"id": "A1", "t": "old", "keep": 1}]},
    )
    code, env = _run(
        capsys,
        [
            "append-assumption",
            "--path",
            str(path),
            "--json",
            '{"id": "A1", "t": "new", "extra": 2}',
        ],
    )
    assert code == 0
    assert env["result"] == {"path": str(path), "id": "A1", "upserted": True}
    assert _disk(path) == {
        "assumptions": ["scalar-row", {"id": "A1", "t": "new", "keep": 1, "extra": 2}]
    }


def test_append_assumption_without_id_always_appends(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {})
    for expected_len in (1, 2):
        code, env = _run(
            capsys, ["append-assumption", "--path", str(path), "--json", '{"t": "x"}']
        )
        assert code == 0
        assert env["result"] == {
            "path": str(path),
            "id": None,
            "assumptions_len": expected_len,
        }
    assert _disk(path) == {"assumptions": [{"t": "x"}, {"t": "x"}]}


def test_append_assumption_shape_error_when_not_list(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"assumptions": "oops"})
    env = _assert_failure_leaves_file_unchanged(
        capsys,
        ["append-assumption", "--path", str(path), "--json", '{"id": "A1"}'],
        path,
        "SHAPE",
    )
    assert env["error"]["message"] == "assumptions is not a list"


# --- set-checkpoint ------------------------------------------------------


def test_set_checkpoint_shallow_merges_and_sets_metadata(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(
        tmp_path / "s.json",
        {"checkpoint": {"phase": "a", "nested": {"x": 1}, "xs": [1, 2]}},
    )
    code, env = _run(
        capsys,
        [
            "set-checkpoint",
            "--path",
            str(path),
            "--json",
            '{"phase": "b", "nested": {"y": 2}, "xs": [3]}',
            "--updated",
            "2026-03-03",
            "--raw-history-path",
            "hist/raw.md",
        ],
    )
    merged = {"phase": "b", "nested": {"y": 2}, "xs": [3]}
    assert code == 0
    assert env["result"] == {"path": str(path), "checkpoint": merged}
    assert _disk(path) == {
        "checkpoint": merged,
        "metadata": {"updated": "2026-03-03", "raw_history_path": "hist/raw.md"},
    }


def test_set_checkpoint_creates_checkpoint_without_metadata_flags(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {})
    code, _ = _run(
        capsys, ["set-checkpoint", "--path", str(path), "--json", '{"phase": "p"}']
    )
    assert code == 0
    assert _disk(path) == {"checkpoint": {"phase": "p"}}


def test_set_checkpoint_metadata_flags_skipped_when_metadata_not_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"metadata": ["legacy"]})
    code, _ = _run(
        capsys,
        [
            "set-checkpoint",
            "--path",
            str(path),
            "--json",
            '{"phase": "p"}',
            "--updated",
            "t",
            "--raw-history-path",
            "h",
        ],
    )
    assert code == 0
    assert _disk(path) == {"metadata": ["legacy"], "checkpoint": {"phase": "p"}}


def test_set_checkpoint_shape_error_when_checkpoint_not_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"checkpoint": "flat"})
    env = _assert_failure_leaves_file_unchanged(
        capsys,
        ["set-checkpoint", "--path", str(path), "--json", '{"phase": "p"}'],
        path,
        "SHAPE",
    )
    assert env["error"]["message"] == "checkpoint is not an object"


# --- append-level-fact ---------------------------------------------------


def test_append_level_fact_creates_bucket_then_appends(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {})
    for text, expected_len in (("first", 1), ("second", 2)):
        code, env = _run(
            capsys,
            [
                "append-level-fact",
                "--path",
                str(path),
                "--level",
                "L1",
                "--text",
                text,
            ],
        )
        assert code == 0
        assert env["result"] == {"path": str(path), "level": "L1", "len": expected_len}
    assert _disk(path) == {"level_facts": {"L1": ["first", "second"]}}


def test_append_level_fact_leaves_other_buckets_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"level_facts": {"L1": ["a"], "L2": ["z"]}})
    code, _ = _run(
        capsys,
        ["append-level-fact", "--path", str(path), "--level", "L1", "--text", "b"],
    )
    assert code == 0
    assert _disk(path) == {"level_facts": {"L1": ["a", "b"], "L2": ["z"]}}


@pytest.mark.parametrize(
    ("state", "message"),
    [
        ({"level_facts": [1]}, "level_facts is not an object"),
        ({"level_facts": {"L1": "scalar"}}, "level_facts.L1 is not a list"),
    ],
)
def test_append_level_fact_shape_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    state: dict[str, Any],
    message: str,
) -> None:
    path = _write(tmp_path / "s.json", state)
    env = _assert_failure_leaves_file_unchanged(
        capsys,
        ["append-level-fact", "--path", str(path), "--level", "L1", "--text", "t"],
        path,
        "SHAPE",
    )
    assert env["error"]["message"] == message


# --- append-completed ----------------------------------------------------


def test_append_completed_dedupes_repeated_id(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {})
    lens = []
    for level_id in ("L1", "L2", "L1"):
        code, env = _run(
            capsys, ["append-completed", "--path", str(path), "--id", level_id]
        )
        assert code == 0
        lens.append(env["result"]["levels_completed_len"])
    assert lens == [1, 2, 2]
    assert _disk(path) == {"checkpoint": {"levels_completed": ["L1", "L2"]}}


@pytest.mark.parametrize(
    ("state", "message"),
    [
        ({"checkpoint": "flat"}, "checkpoint is not an object"),
        (
            {"checkpoint": {"levels_completed": "L1"}},
            "levels_completed is not a list",
        ),
    ],
)
def test_append_completed_shape_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    state: dict[str, Any],
    message: str,
) -> None:
    path = _write(tmp_path / "s.json", state)
    env = _assert_failure_leaves_file_unchanged(
        capsys,
        ["append-completed", "--path", str(path), "--id", "L1"],
        path,
        "SHAPE",
    )
    assert env["error"]["message"] == message


# --- set-resolution ------------------------------------------------------


def test_set_resolution_replaces_rather_than_merges(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"resolution": {"old": 1, "keep": 2}, "z": 0})
    code, env = _run(
        capsys, ["set-resolution", "--path", str(path), "--json", '{"new": 3}']
    )
    assert code == 0
    assert env["result"] == {"path": str(path), "resolution": {"new": 3}}
    assert _disk(path) == {"resolution": {"new": 3}, "z": 0}


# --- set-metadata --------------------------------------------------------


def test_set_metadata_applies_flags_then_json_patch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"metadata": {"keep": 1, "updated": "old"}})
    code, env = _run(
        capsys,
        [
            "set-metadata",
            "--path",
            str(path),
            "--updated",
            "2026-04-04",
            "--raw-history-path",
            "h.md",
            "--json",
            '{"extra": true, "updated": "from-json"}',
        ],
    )
    expected = {
        "keep": 1,
        "updated": "from-json",  # --json is applied after --updated
        "raw_history_path": "h.md",
        "extra": True,
    }
    assert code == 0
    assert env["result"] == {"path": str(path), "metadata": expected}
    assert _disk(path) == {"metadata": expected}


def test_set_metadata_without_options_creates_empty_metadata(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"a": 1})
    code, env = _run(capsys, ["set-metadata", "--path", str(path)])
    assert code == 0
    assert env["result"] == {"path": str(path), "metadata": {}}
    assert _disk(path) == {"a": 1, "metadata": {}}


def test_set_metadata_shape_error_when_metadata_not_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"metadata": "flat"})
    env = _assert_failure_leaves_file_unchanged(
        capsys, ["set-metadata", "--path", str(path), "--updated", "t"], path, "SHAPE"
    )
    assert env["error"]["message"] == "metadata is not an object"


def test_set_metadata_invalid_json_leaves_file_unchanged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "s.json", {"metadata": {"a": 1}})
    _assert_failure_leaves_file_unchanged(
        capsys,
        ["set-metadata", "--path", str(path), "--updated", "t", "--json", "{bad"],
        path,
        "INVALID_JSON",
    )


@pytest.mark.parametrize("raw", ["[1]", "5", "null"])
def test_set_metadata_rejects_non_object_patch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], raw: str
) -> None:
    path = _write(tmp_path / "s.json", {"metadata": {"a": 1}})
    env = _assert_failure_leaves_file_unchanged(
        capsys,
        ["set-metadata", "--path", str(path), "--updated", "t", "--json", raw],
        path,
        "INVALID_JSON",
    )
    assert env["error"]["message"] == "metadata patch must be an object"
