"""Graph, numbering, and parent-walk tests (in-memory)."""

from __future__ import annotations

import validate_planning_script as vp
from helpers import error_codes, item, prd_rice


def test_broken_parent():
    issues = vp.check_parents(
        [
            item("ES-1", parent=None, moscow="Must"),
            item("MRD-1", parent="ES-99", kano="basic"),
        ]
    )
    assert "BROKEN_PARENT" in error_codes(issues)


def test_level_skip():
    # BRD's parent must be MRD; parenting straight to ES skips a cascade level.
    # (PRD is exempt: C2-7 lets it parent >=1 ES or >=1 BRD id directly.)
    issues = vp.check_parents(
        [
            item("ES-3", parent=None, moscow="Must"),
            item("BRD-1", parent="ES-3"),
        ]
    )
    assert "LEVEL_SKIP" in error_codes(issues)


def test_numbering_gap():
    issues = vp.check_numbering(
        [
            item("ES-1", parent=None, moscow="Must"),
            item("ES-3", parent=None, moscow="Must"),
        ]
    )
    assert "NUMBERING" in error_codes(issues)


def test_reserved_ids_fill_numbering_gap():
    items = [
        item("ES-1", parent=None, moscow="Must"),
        item("ES-3", parent=None, moscow="Must"),
    ]
    assert "NUMBERING" in error_codes(vp.check_numbering(items))
    assert error_codes(vp.check_numbering(items, {"executive-summary": [2]})) == set()


def test_reserved_nested_slots():
    items = [
        item("PRD-1", parent="BRD-1", kind="container", spec="draft"),
        prd_rice("PRD-1.1", parent="PRD-1"),
        prd_rice("PRD-1.3", parent="PRD-1"),
    ]
    assert "NUMBERING" in error_codes(vp.check_numbering(items))
    assert error_codes(vp.check_numbering(items, {"prd": ["1.2"]})) == set()


def test_depth_three_id_fails_id_pattern():
    # INVALID_ID is the id-pattern verdict; DEPTH itself is asserted in
    # test_vp_checks_graph.py.
    issues = vp.check_unique_and_ids(
        [
            item(
                "PRD-1.2.3",
                title="too deep",
                parent="PRD-1.2",
                spec="idea",
            )
        ]
    )
    invalid = [issue for issue in issues if issue.code == "INVALID_ID"]
    assert [(issue.item_id, issue.message) for issue in invalid] == [
        ("PRD-1.2.3", "malformed id 'PRD-1.2.3'")
    ]


def test_leaf_with_children():
    issues = vp.check_kind_and_children(
        [
            item("ES-1", parent=None, spec="draft"),
            item("ES-1.1", parent="ES-1", spec="draft", moscow="Must"),
        ]
    )
    assert "KIND" in error_codes(issues)


def test_container_without_children():
    issues = vp.check_kind_and_children(
        [item("ES-1", parent=None, kind="container", spec="draft")]
    )
    assert "KIND" in error_codes(issues)


def test_cycle():
    # A self-parented PRD walks into itself: CYCLE, plus LEVEL_SKIP because a
    # PRD cannot parent a PRD. No PARENT_SHAPE (that code is ES/nested only).
    issues = vp.check_parents([item("PRD-1", parent="PRD-1", spec="idea")])
    assert [(issue.code, issue.item_id) for issue in issues] == [
        ("LEVEL_SKIP", "PRD-1"),
        ("CYCLE", None),
    ]


def test_nested_parent_shape():
    issues = vp.check_parents(
        [
            item("PRD-1", parent="BRD-1", kind="container", spec="draft"),
            prd_rice("PRD-1.1", parent="BRD-1"),
        ]
    )
    assert "PARENT_SHAPE" in error_codes(issues)


def test_duplicate_id():
    issues = vp.check_unique_and_ids(
        [
            item("ES-1", parent=None, spec="idea"),
            item("ES-1", parent=None, spec="idea", title="Again"),
        ]
    )
    assert "DUPLICATE_ID" in error_codes(issues)


def test_supersede_dangling():
    issues = vp.check_parents(
        [
            prd_rice(
                "PRD-1.1",
                parent="PRD-1",
                spec="deprecated",
                superseded_by="PRD-9",
            )
        ]
    )
    assert "BROKEN_SUPERSEDE" in error_codes(issues)


def test_md_json_drift():
    md = [item("ES-1", parent=None, moscow="Must", title="Competitive window")]
    row = md[0].to_record()
    row["moscow"] = "Could"
    issues = vp.check_drift(md, [row])
    assert [(issue.code, issue.item_id, issue.message) for issue in issues] == [
        ("DRIFT", "ES-1", "moscow doc='Must' json='Could'")
    ]


def test_effort_drift_between_doc_and_json():
    md = [prd_rice("PRD-1", parent="BRD-1")]
    row = {**md[0].to_record(), "effort": "5"}
    issues = vp.check_drift(md, [row])
    assert [(issue.code, issue.message) for issue in issues] == [
        ("DRIFT", "effort doc='M' json='5'")
    ]


def test_drift_tolerates_json_null_for_key_absent_from_doc():
    # to_record() omits `status` when unset; a JSON `status: null` is equivalent.
    md = [item("ES-1", parent=None, moscow="Must", title="Competitive window")]
    row = md[0].to_record()
    assert "status" not in row
    row["status"] = None
    assert vp.check_drift(md, [row]) == []


def test_drift_flags_json_value_for_key_absent_from_doc():
    md = [item("ES-1", parent=None, moscow="Must", title="Competitive window")]
    row = md[0].to_record()
    row["status"] = "shipped"
    issues = vp.check_drift(md, [row])
    assert [(issue.code, issue.item_id, issue.message) for issue in issues] == [
        ("DRIFT", "ES-1", "status doc=None json='shipped'")
    ]


def test_drift_flags_doc_value_missing_from_json():
    md = [item("ES-1", parent=None, moscow="Must", status="shipped")]
    row = md[0].to_record()
    del row["status"]
    issues = vp.check_drift(md, [row])
    assert [(issue.code, issue.item_id, issue.message) for issue in issues] == [
        ("DRIFT", "ES-1", "status doc='shipped' json=None")
    ]
