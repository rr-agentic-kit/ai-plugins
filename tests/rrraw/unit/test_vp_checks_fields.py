"""Field, DOR, revive and drift error-code tests for validate_planning_script.checks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import validate_planning_script as vp
from helpers import item
from validate_planning_script.checks import (
    _check_container_fields,
    _compare_drift_field,
    load_items_json,
)

# --- load_items_json -------------------------------------------------------


def _write_items(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "items.json"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_items_json_invalid_syntax_is_invalid_json(tmp_path: Path):
    path = _write_items(tmp_path, "{")
    try:
        json.loads("{")
    except json.JSONDecodeError as exc:
        detail = str(exc)
    records, issues = load_items_json(path)
    assert records == []
    assert issues == [vp.Issue.error("INVALID_JSON", f"items.json: {detail}")]


@pytest.mark.parametrize("text", ["[]", "{}", '{"rows": []}'])
def test_load_items_json_root_without_items_object(tmp_path: Path, text: str):
    records, issues = load_items_json(_write_items(tmp_path, text))
    assert records == []
    assert issues == [
        vp.Issue.error("INVALID_JSON", "items.json must be an object with items[]")
    ]


def test_load_items_json_items_not_a_list(tmp_path: Path):
    records, issues = load_items_json(_write_items(tmp_path, '{"items": {}}'))
    assert records == []
    assert issues == [vp.Issue.error("INVALID_JSON", "items must be an array")]


def test_load_items_json_non_object_row_is_reported_and_skipped(tmp_path: Path):
    payload = {"items": ["ES-1", {"id": "ES-2"}]}
    records, issues = load_items_json(_write_items(tmp_path, json.dumps(payload)))
    assert records == [{"id": "ES-2"}]
    assert issues == [vp.Issue.error("INVALID_JSON", "items[0] is not an object")]


# --- container / required fields ------------------------------------------


@pytest.mark.parametrize(
    ("field", "code", "message"),
    [
        ("status", "STATUS_SCOPE", "status is PRD leaves only"),
        ("priority", "PRIORITY_SCOPE", "priority is PRD leaves only"),
        ("moscow", "CONTAINER_RANK", "containers stay unmarked"),
        ("kano", "CONTAINER_RANK", "containers stay unmarked"),
    ],
)
def test_container_field_scope_error(field: str, code: str, message: str):
    container = item("PRD-1", parent="BRD-1", kind="container", spec="draft")
    setattr(container, field, "P1")
    assert _check_container_fields(container) == [
        vp.Issue.error(code, message, "PRD-1")
    ]


def test_check_required_fields_routes_container_to_container_rules():
    container = item("PRD-1", parent="BRD-1", kind="container", spec="draft")
    container.moscow = "Must"
    assert vp.check_required_fields([container]) == [
        vp.Issue.error("CONTAINER_RANK", "containers stay unmarked", "PRD-1")
    ]


def test_check_required_fields_priority_on_es_item_is_priority_scope():
    es = item("ES-1", parent=None, spec="idea", moscow="Must", priority="P1")
    assert vp.check_required_fields([es]) == [
        vp.Issue.error("PRIORITY_SCOPE", "priority is PRD leaves only", "ES-1")
    ]


# --- ready-leaf DOR --------------------------------------------------------


def test_ready_kano_leaf_missing_kano_is_dor():
    mrd = item("MRD-1", parent=None, spec="ready")
    assert vp.check_status([mrd]) == [
        vp.Issue.error("DOR", "ready leaf missing kano", "MRD-1")
    ]


def test_ready_kano_leaf_with_kano_has_no_dor():
    mrd = item("MRD-1", parent=None, spec="ready", kano="basic")
    assert vp.check_status([mrd]) == []


def test_ready_rice_empty_goal_type_is_dor():
    prd = item(
        "PRD-1.1",
        parent=None,
        raw_keys={"parent", "kind", "spec", "goal-type"},
    )
    assert vp.check_status([prd]) == [
        vp.Issue.error("DOR", "ready leaf missing goal-type", "PRD-1.1")
    ]


@pytest.mark.parametrize("key", ["reach", "impact", "confidence"])
def test_ready_rice_empty_factor_is_dor(key: str):
    prd = item(
        "PRD-1.1",
        parent=None,
        raw_keys={"parent", "kind", "spec", key},
    )
    assert vp.check_status([prd]) == [
        vp.Issue.error("DOR", f"ready leaf missing {key}", "PRD-1.1")
    ]


def test_ready_rice_empty_effort_is_dor():
    prd = item(
        "PRD-1.1",
        parent=None,
        reach="40% of monthly active users",
        raw_keys={"parent", "kind", "spec", "reach", "effort"},
    )
    assert vp.check_status([prd]) == [
        vp.Issue.error("DOR", "ready leaf missing effort", "PRD-1.1")
    ]


# --- check_revive skip branches -------------------------------------------


def test_revive_skips_non_dict_prior_row():
    es = item("ES-1", parent=None, spec="ready", moscow="Must")
    assert vp.check_revive([es], {"ES-1": "deprecated"}) == []


def test_revive_skips_prior_row_that_was_not_deprecated():
    es = item("ES-1", parent=None, spec="ready", moscow="Must")
    assert vp.check_revive([es], {"ES-1": {"spec": "ready"}}) == []


def test_revive_skips_deprecated_prior_when_item_was_removed():
    assert vp.check_revive([], {"ES-1": {"spec": "deprecated"}}) == []


def test_revive_flags_deprecated_prior_that_is_live_again():
    es = item("ES-1", parent=None, spec="ready", moscow="Must")
    assert vp.check_revive([es], {"ES-1": {"spec": "deprecated"}}) == [
        vp.Issue.error(
            "REVIVE", "deprecated is terminal; revive requires a new id", "ES-1"
        )
    ]


# --- drift -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("md_record", "json_row"),
    [
        ({}, {}),
        ({}, {"tag": None}),
        ({"tag": "regulatory"}, {"tag": "regulatory"}),
    ],
)
def test_compare_drift_field_tolerates_absent_or_null(
    md_record: dict[str, Any], json_row: dict[str, Any]
):
    assert _compare_drift_field("ES-1", "tag", md_record, json_row) is None


@pytest.mark.parametrize(
    ("md_record", "json_row", "message"),
    [
        ({"tag": "regulatory"}, {}, "tag doc='regulatory' json=None"),
        ({}, {"tag": "regulatory"}, "tag doc=None json='regulatory'"),
    ],
)
def test_compare_drift_field_reports_one_sided_value(
    md_record: dict[str, Any], json_row: dict[str, Any], message: str
):
    assert _compare_drift_field("ES-1", "tag", md_record, json_row) == vp.Issue.error(
        "DRIFT", message, "ES-1"
    )


def test_drift_id_only_in_items_json():
    es1 = item("ES-1", parent=None, moscow="Must")
    rows = [
        es1.to_record(),
        item("ES-2", parent=None, moscow="Must").to_record(),
    ]
    assert vp.check_drift([es1], rows) == [
        vp.Issue.error("DRIFT", "present in items.json but not doc", "ES-2")
    ]


def test_drift_id_only_in_doc():
    es1 = item("ES-1", parent=None, moscow="Must")
    es2 = item("ES-2", parent=None, moscow="Must")
    assert vp.check_drift([es1, es2], [es1.to_record()]) == [
        vp.Issue.error("DRIFT", "present in doc but not items.json", "ES-2")
    ]
