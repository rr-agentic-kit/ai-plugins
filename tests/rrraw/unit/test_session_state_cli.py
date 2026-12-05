"""Unit tests for session_state_cli mutators."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from session_state_cli import main


def _seed(tmp_path: Path) -> Path:
    path = tmp_path / "session-state.json"
    path.write_text(
        json.dumps(
            {
                "decisions": [{"id": "d-001", "text": "a"}],
                "level_facts": {"mrd": ["old fact one", "other fact"]},
            }
        ),
        encoding="utf-8",
    )
    return path


def _run(capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, Any]:
    code = main(argv)
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 1  # single JSON envelope
    return code, json.loads(out[0])


def _state(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def test_append_decision_rejects_duplicate_id(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _seed(tmp_path)
    code, env = _run(
        capsys,
        ["append-decision", "--path", str(path), "--json", '{"id": "d-001"}'],
    )
    assert code == 1
    assert env["error"]["code"] == "DUPLICATE_ID"
    assert len(_state(path)["decisions"]) == 1

    code, env = _run(
        capsys,
        ["append-decision", "--path", str(path), "--json", '{"id": "d-002"}'],
    )
    assert code == 0
    assert env["result"]["decisions_len"] == 2


def test_rename_decision_latest_occurrence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "session-state.json"
    path.write_text(
        json.dumps({"decisions": [{"id": "d-016", "n": 1}, {"id": "d-016", "n": 2}]}),
        encoding="utf-8",
    )
    code, env = _run(
        capsys,
        ["rename-decision", "--path", str(path), "--from", "d-016", "--to", "d-017"],
    )
    assert code == 0
    assert env["result"]["occurrences"] == 2
    assert [d["id"] for d in _state(path)["decisions"]] == ["d-016", "d-017"]


def test_rename_decision_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _seed(tmp_path)
    code, env = _run(
        capsys,
        ["rename-decision", "--path", str(path), "--from", "d-404", "--to", "d-005"],
    )
    assert (code, env["error"]["code"]) == (1, "NO_MATCH")
    code, env = _run(
        capsys,
        ["rename-decision", "--path", str(path), "--from", "d-001", "--to", "d-001"],
    )
    assert (code, env["error"]["code"]) == (1, "DUPLICATE_ID")


def test_replace_level_fact_replace_and_remove(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _seed(tmp_path)
    base = ["replace-level-fact", "--path", str(path), "--level", "mrd"]
    code, _ = _run(capsys, [*base, "--match", "old fact", "--text", "new fact"])
    assert code == 0
    assert _state(path)["level_facts"]["mrd"] == ["new fact", "other fact"]

    code, env = _run(capsys, [*base, "--match", "fact", "--remove"])
    assert (code, env["error"]["code"]) == (1, "AMBIGUOUS_MATCH")

    code, env = _run(capsys, [*base, "--match", "missing", "--text", "x"])
    assert (code, env["error"]["code"]) == (1, "NO_MATCH")

    code, env = _run(capsys, [*base, "--match", "other", "--remove"])
    assert code == 0
    assert env["result"]["removed"] is True
    assert _state(path)["level_facts"]["mrd"] == ["new fact"]

    code, env = _run(capsys, [*base, "--match", "new"])
    assert (code, env["error"]["code"]) == (1, "INVALID_ARGS")


def test_append_note_index_appends_and_upserts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _seed(tmp_path)
    base = ["append-note-index", "--path", str(path), "--level", "prd"]
    entry = {
        "id": "n-001",
        "sidecar": "../plan/prd.notes.yaml",
        "completeness": "partial",
    }
    code, env = _run(capsys, [*base, "--json", json.dumps(entry)])
    assert code == 0
    assert env["result"]["len"] == 1

    code, env = _run(
        capsys,
        [*base, "--json", '{"id": "n-001", "completeness": "ready_to_incorporate"}'],
    )
    assert code == 0
    assert env["result"]["upserted"] is True
    rows = _state(path)["note_sessions"]["prd"]
    assert rows == [{**entry, "completeness": "ready_to_incorporate"}]

    code, env = _run(capsys, [*base, "--json", '{"sidecar": "x"}'])
    assert (code, env["error"]["code"]) == (1, "INVALID_JSON")


def test_mutators_missing_checkpoint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "absent.json")
    for argv in (
        ["rename-decision", "--path", path, "--from", "a", "--to", "b"],
        ["replace-level-fact", "--path", path, "--level", "es", "--match", "a"],
        ["append-note-index", "--path", path, "--level", "prd", "--json", "{}"],
    ):
        code, env = _run(capsys, argv)
        assert (code, env["error"]["code"]) == (1, "MISSING_CHECKPOINT")
