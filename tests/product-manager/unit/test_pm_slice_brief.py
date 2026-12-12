"""slice-brief.yaml static checks — PM freeze handoff + engineering-sourced Effort."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pm_validate as vp
import pytest
import yaml
from pm_validate import workspace as ws

_GOOD_SOURCE = "eng:alice/2026-12-01"


def _brief(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "track": "0.1",
        "docs": "0.1.0",
        "slice_id": "S1",
        "why": "Prove invite flow lifts activation",
        "capabilities": ["PRD-1"],
        "constraints": ["CON-1"],
        "non_goals": ["SSO"],
        "success_signal": "Activation +10% in 4 weeks",
        "selected_items": ["PRD-1.1"],
        "effort_sources": {"PRD-1.1": _GOOD_SOURCE},
        "pins": {"prd": 2},
    }
    payload.update(overrides)
    return payload


def _write(plan: Path, payload: Any) -> None:
    plan.mkdir(parents=True, exist_ok=True)
    (plan / vp.SLICE_BRIEF_NAME).write_text(yaml.safe_dump(payload), encoding="utf-8")


def _codes(plan: Path) -> list[str]:
    return [issue.code for issue in ws.check_slice_brief(plan)]


def test_absent_brief_is_ok(tmp_path: Path) -> None:
    assert ws.check_slice_brief(tmp_path) == []


def test_complete_brief_passes(tmp_path: Path) -> None:
    _write(tmp_path, _brief())
    assert _codes(tmp_path) == []


def test_invalid_yaml_reports_parse(tmp_path: Path) -> None:
    (tmp_path / vp.SLICE_BRIEF_NAME).write_text("a: [", encoding="utf-8")
    assert _codes(tmp_path) == ["SLICE_BRIEF_PARSE"]


def test_non_mapping_reports_shape(tmp_path: Path) -> None:
    _write(tmp_path, ["not", "a", "mapping"])
    assert _codes(tmp_path) == ["SLICE_BRIEF_SHAPE"]


def test_missing_fields_listed(tmp_path: Path) -> None:
    payload = _brief()
    del payload["success_signal"]
    del payload["non_goals"]
    _write(tmp_path, payload)
    issues = ws.check_slice_brief(tmp_path)
    assert [i.code for i in issues] == ["SLICE_BRIEF_FIELDS"]
    assert "non_goals, success_signal" in issues[0].message


@pytest.mark.parametrize("key", ["why", "success_signal", "slice_id"])
def test_blank_required_text_is_empty_error(tmp_path: Path, key: str) -> None:
    _write(tmp_path, _brief(**{key: "  "}))
    assert _codes(tmp_path) == ["SLICE_BRIEF_EMPTY"]


def test_pins_must_be_mapping(tmp_path: Path) -> None:
    _write(tmp_path, _brief(pins=["prd@2"]))
    assert _codes(tmp_path) == ["SLICE_BRIEF_PINS"]


@pytest.mark.parametrize("selected", [[], "PRD-1.1"])
def test_selected_items_must_be_non_empty_list(tmp_path: Path, selected: Any) -> None:
    _write(tmp_path, _brief(selected_items=selected))
    assert _codes(tmp_path) == ["SLICE_BRIEF_SELECTION"]


def test_selected_items_reject_blank_entries(tmp_path: Path) -> None:
    _write(tmp_path, _brief(selected_items=["PRD-1.1", ""]))
    assert _codes(tmp_path) == ["SLICE_BRIEF_SELECTION"]


def test_unsourced_effort_blocks_freeze(tmp_path: Path) -> None:
    _write(tmp_path, _brief(selected_items=["PRD-1.1", "PRD-1.2"]))
    issues = ws.check_slice_brief(tmp_path)
    assert [(i.code, i.item_id) for i in issues] == [("EFFORT_UNSOURCED", "PRD-1.2")]


@pytest.mark.parametrize(
    "source",
    ["pm:alice/2026-12-01", "eng:alice", "eng:/2026-12-01", "eng:alice/12-01-2026", 3],
)
def test_effort_source_must_be_engineering_with_date(
    tmp_path: Path, source: Any
) -> None:
    _write(tmp_path, _brief(effort_sources={"PRD-1.1": source}))
    assert _codes(tmp_path) == ["EFFORT_UNSOURCED"]


def test_effort_sources_must_be_mapping(tmp_path: Path) -> None:
    _write(tmp_path, _brief(effort_sources=[_GOOD_SOURCE]))
    assert _codes(tmp_path) == ["SLICE_BRIEF_EFFORT"]


def _items(plan: Path, rows: list[dict[str, Any]]) -> None:
    (plan / "items.json").write_text(json.dumps({"items": rows}), encoding="utf-8")


def test_selected_item_missing_from_items_json(tmp_path: Path) -> None:
    _write(tmp_path, _brief())
    _items(tmp_path, [{"id": "PRD-2", "effort": "3"}])
    assert _codes(tmp_path) == ["SLICE_BRIEF_SELECTION"]


def test_selected_prd_item_without_effort_value(tmp_path: Path) -> None:
    _write(tmp_path, _brief())
    _items(tmp_path, [{"id": "PRD-1.1"}])
    assert _codes(tmp_path) == ["EFFORT_UNSOURCED"]


def test_selected_item_with_effort_value_passes(tmp_path: Path) -> None:
    _write(tmp_path, _brief())
    _items(tmp_path, [{"id": "PRD-1.1", "effort": "2"}])
    assert _codes(tmp_path) == []


@pytest.mark.parametrize(
    "raw", ["{bad json", json.dumps(["list"]), json.dumps({"items": 1})]
)
def test_unreadable_items_json_is_skipped(tmp_path: Path, raw: str) -> None:
    _write(tmp_path, _brief())
    (tmp_path / "items.json").write_text(raw, encoding="utf-8")
    assert _codes(tmp_path) == []


def test_validate_dir_runs_slice_brief(tmp_path: Path) -> None:
    _write(tmp_path, _brief(selected_items=["PRD-9"]))
    issues = vp.validate_dir(tmp_path)
    assert "EFFORT_UNSOURCED" in {i.code for i in issues}


def test_status_defaults_have_no_product_ship_fields() -> None:
    summary = ws.default_rrr_status(1)
    phase = ws.default_unfrozen_status(1)
    for data in (summary, phase):
        assert not {"product", "product_status", "docs_shipped"} & set(data)


def test_layout_constants_are_pm_scoped() -> None:
    assert vp.RR_DIR == "pm"
    assert vp.RRR_STATUS_NAME == "pm-status.yaml"
    assert "tasks directory" not in vp.SETUP_SECTIONS
    assert not hasattr(vp, "check_execute_slice")
