"""Unit tests for plugins/product-manager/scripts/pm_mint_ids.py."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[3] / "plugins" / "product-manager" / "scripts"
)
sys.path.insert(0, str(SCRIPTS))

import pm_mint_ids as mci  # noqa: E402


def test_mint_docstring_example() -> None:
    payload = {
        "doc_type": "prd",
        "frozen": False,
        "reserved_ids": {"prd": [4]},
        "existing_ids": ["PRD-1", "PRD-2", "PRD-4"],
        "slots": [
            {"slot_key": "s1", "parent_slot_key": None, "keep_id": "PRD-1"},
            {"slot_key": "s2", "parent_slot_key": "s1"},
            {"slot_key": "s3", "parent_slot_key": None},
        ],
    }
    result = mci.mint(payload)
    assert result["ok"] is True
    assert result["assignments"] == {"s1": "PRD-1", "s2": "PRD-1.1", "s3": "PRD-2"}
    assert result["items_removed"] == ["PRD-4"]
    assert result["error"] is None


def test_mint_rejects_unsupported_doc_type() -> None:
    with pytest.raises(ValueError, match="unsupported doc_type"):
        mci.mint({"doc_type": "nope", "slots": [{"slot_key": "a"}]})


def test_mint_keep_id_cannot_use_reserved() -> None:
    with pytest.raises(ValueError, match="reserved"):
        mci.mint(
            {
                "doc_type": "prd",
                "reserved_ids": {"prd": [1]},
                "slots": [{"slot_key": "a", "keep_id": "PRD-1"}],
            }
        )


def test_mint_frozen_appends_after_max() -> None:
    result = mci.mint(
        {
            "doc_type": "mrd",
            "frozen": True,
            "existing_ids": ["MRD-1", "MRD-2"],
            "slots": [
                {"slot_key": "a", "keep_id": "MRD-1"},
                {"slot_key": "b", "keep_id": "MRD-2"},
                {"slot_key": "c"},
            ],
        }
    )
    assert result["assignments"]["c"] == "MRD-3"


def test_parse_reserved_nested_and_string_ints() -> None:
    top, nested = mci._parse_reserved({"prd": [1, "2", "3.4", True, "x"]}, "prd")
    assert top == {1, 2}
    assert nested == {3: {4}}


def test_safe_input_path_rejects_escape(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    outside = tmp_path.parent / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="outside the allowed directory"):
        mci._safe_input_path(str(outside))


def test_main_reads_safe_input_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    payload = {
        "doc_type": "brd",
        "slots": [{"slot_key": "root"}],
    }
    path = tmp_path / "slots.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert mci.main(["--input", "slots.json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True
    assert out["assignments"] == {"root": "BRD-1"}


def test_main_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    payload = json.dumps({"doc_type": "prd", "slots": [{"slot_key": "a"}]})
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
    assert mci.main([]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["assignments"]["a"] == "PRD-1"


def test_main_rejects_path_escape(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    outside = tmp_path.parent / "escape.json"
    outside.write_text("{}", encoding="utf-8")
    assert mci.main(["--input", str(outside)]) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is False
    assert "outside the allowed directory" in out["error"]
