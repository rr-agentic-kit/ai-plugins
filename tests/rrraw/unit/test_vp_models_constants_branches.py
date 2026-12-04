"""Branch tests for validate_planning_script.models and constants.matches_created_ts."""

from __future__ import annotations

import dataclasses

import pytest
from helpers import item, prd_rice
from validate_planning_script import models
from validate_planning_script.constants import matches_created_ts

# --- Item.parts / is_nested -----------------------------------------------------


@pytest.mark.parametrize(
    ("item_id", "expected_parts", "expected_nested"),
    [
        ("ES-4", (4, 0), False),
        ("PRD-12.3", (12, 3), True),
        ("BRD-7.10", (7, 10), True),
    ],
)
def test_item_parts_well_formed_ids(item_id, expected_parts, expected_nested):
    built = item(item_id, parent=None)

    assert built.parts == expected_parts
    assert built.is_nested is expected_nested


@pytest.mark.parametrize("bad_id", ["ES-x", "PRD-1.2.3", "es-1", "ES-", "", "FOO-1"])
def test_item_parts_malformed_id_falls_back_to_zero_pair(bad_id):
    malformed = dataclasses.replace(item("ES-1", parent=None), id=bad_id)

    assert malformed.parts == (0, 0)
    assert malformed.is_nested is False


# --- Item.to_record -------------------------------------------------------------


def test_to_record_leaf_omits_every_optional_field_when_unset():
    record = item("ES-1", parent=None, moscow="Must", title="Window").to_record()

    assert record == {
        "id": "ES-1",
        "parent": None,
        "kind": "leaf",
        "spec": "ready",
        "priority_method": "moscow",
        "title": "Window",
        "doc": "executive-summary",
        "moscow": "Must",
    }


def test_to_record_container_emits_optional_fields_only_when_set():
    container = item(
        "BRD-1",
        parent="MRD-1",
        kind="container",
        spec="draft",
        title="Group",
        status="shipped",
        priority="high",
        tag="core",
        supersedes="BRD-0",
        superseded_by="BRD-2",
        rationale="r-001",
    )

    assert container.to_record() == {
        "id": "BRD-1",
        "parent": "MRD-1",
        "kind": "container",
        "spec": "draft",
        "priority_method": "moscow",
        "title": "Group",
        "doc": "brd",
        "status": "shipped",
        "priority": "high",
        "tag": "core",
        "supersedes": "BRD-0",
        "superseded_by": "BRD-2",
        "rationale": "r-001",
    }


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "shipped"),
        ("priority", "high"),
        ("supersedes", "ES-9"),
        ("superseded_by", "ES-8"),
    ],
)
def test_to_record_each_optional_field_is_emitted_independently(field, value):
    base = item("ES-1", parent=None, moscow="Must").to_record()
    with_field = item("ES-1", parent=None, moscow="Must", **{field: value}).to_record()

    assert with_field == {**base, field: value}


@pytest.mark.parametrize("field", ["supersedes", "superseded_by", "rationale"])
def test_to_record_empty_string_link_fields_are_omitted(field):
    built = item("ES-1", parent=None, moscow="Must", **{field: ""})

    assert field not in built.to_record()


def test_to_record_empty_string_status_is_still_emitted():
    # status/priority/tag use `is not None`; only the link fields use truthiness.
    record = item(
        "ES-1", parent=None, moscow="Must", status="", priority=""
    ).to_record()

    assert (record["status"], record["priority"]) == ("", "")


def test_to_record_container_skips_leaf_priority_fields():
    record = item("MRD-1", parent="ES-1", kind="container", kano="basic").to_record()

    assert "kano" not in record
    assert "moscow" not in record


def test_to_record_kano_leaf_emits_kano():
    record = item("MRD-1", parent="ES-1", kano="basic").to_record()

    assert record["priority_method"] == "kano"
    assert record["kano"] == "basic"


# --- _apply_leaf_priority_fields ------------------------------------------------


def test_apply_leaf_priority_rice_emits_goal_type_and_factors():
    leaf = prd_rice("PRD-1", parent="BRD-1", goal_type="growth")
    record: dict[str, object] = {}

    models._apply_leaf_priority_fields(record, "rice", leaf)

    assert record == {
        "goal_type": "growth",
        "reach": "40% of monthly active users",
        "impact": "2",
        "confidence": "medium",
        "effort": "5",
    }


def test_apply_leaf_priority_rice_omits_goal_type_when_unset():
    leaf = prd_rice("PRD-1", parent="BRD-1")
    record: dict[str, object] = {}

    models._apply_leaf_priority_fields(record, "rice", leaf)

    assert record == {
        "reach": "40% of monthly active users",
        "impact": "2",
        "confidence": "medium",
        "effort": "5",
    }


def test_apply_leaf_priority_rice_emits_only_the_factors_that_are_set():
    leaf = item("PRD-1", parent="BRD-1", effort="3")
    record: dict[str, object] = {}

    models._apply_leaf_priority_fields(record, "rice", leaf)

    assert record == {"effort": "3"}


def test_apply_leaf_priority_moscow_and_kano_emit_single_key():
    moscow_record: dict[str, object] = {}
    kano_record: dict[str, object] = {}

    models._apply_leaf_priority_fields(
        moscow_record, "moscow", item("ES-1", parent=None, moscow="Should")
    )
    models._apply_leaf_priority_fields(
        kano_record, "kano", item("MRD-1", parent="ES-1", kano="delighter")
    )

    assert moscow_record == {"moscow": "Should"}
    assert kano_record == {"kano": "delighter"}


def test_apply_leaf_priority_unknown_method_leaves_record_untouched():
    record: dict[str, object] = {"keep": 1}

    models._apply_leaf_priority_fields(
        record, "wsjf", item("ES-1", parent=None, moscow="Must")
    )

    assert record == {"keep": 1}


def test_to_record_prd_leaf_includes_goal_type_end_to_end():
    record = prd_rice("PRD-1.1", parent="PRD-1", goal_type="retention").to_record()

    assert record["goal_type"] == "retention"
    assert record["priority_method"] == "rice"


# --- constants.matches_created_ts -----------------------------------------------


@pytest.mark.parametrize(
    "stamp",
    [
        "2026-10-11",
        "  2026-10-11  ",
        "2026-10-11T12:30:45",
        "2026-10-11 12:30:45",
        "2026-10-11T12:30:45Z",
        "2026-10-11T12:30:45+02:00",
        "2026-10-11T12:30:45-0300",
        "2026-10-11 12:30:45+0530",
    ],
)
def test_matches_created_ts_accepts_date_and_datetime_forms(stamp):
    assert matches_created_ts(stamp) is True


@pytest.mark.parametrize(
    "stamp",
    [
        "",
        "2026-10",
        "2026-10-1",
        "abcdefghij",
        "2026/10/11",
        "20261011T12:30:45",
        "2026-10-11T",
        "2026-10-11T12:30",
        "2026-10-11T1:30:45",
        "2026-10-11x",
        "2026-10-11T12:30:45+2",
        "2026-10-11T12:30:45 Z",
        "2026-10-11T12:30:45Zjunk",
        "2026-10-11-12:30:45",
    ],
)
def test_matches_created_ts_rejects_short_and_invalid_stamps(stamp):
    assert matches_created_ts(stamp) is False
