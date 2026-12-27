"""Branch tests for validate_planning_script.parse (string/dir level)."""

from __future__ import annotations

from pathlib import Path

import pytest
import validate_planning_script as vp
from validate_planning_script import parse as parse_mod


def _error(code: str, message: str, item_id: str | None = None) -> vp.Issue:
    return vp.Issue.error(code, message, item_id)


def test_surface_key_closed_key_passes_through():
    assert parse_mod._surface_key("kind") == "kind"
    assert parse_mod._surface_key("goal-type") == "goal-type"


def test_surface_key_maps_yaml_surface_and_rejects_unknown():
    assert parse_mod._surface_key("MoSCoW") == "moscow"
    assert parse_mod._surface_key("bogus") is None


def test_inline_meta_segment_without_key_is_malformed():
    meta, errors = vp.parse_inline_meta_line("garbage | _kind_: leaf")
    assert errors == [("MALFORMED_META", "garbage")]
    assert meta == {"kind": "leaf"}


def test_record_meta_errors_emits_one_issue_per_code():
    issues: list[vp.Issue] = []
    parse_mod._record_meta_errors(
        [
            ("MALFORMED_META", "garbage"),
            ("UNKNOWN_KEY", "foo"),
            ("DUPLICATE_KEY", "kind"),
        ],
        "ES-1",
        issues,
    )
    assert issues == [
        _error(
            "MALFORMED_META",
            "expected '_key_: value' under ES-1, got 'garbage'",
            "ES-1",
        ),
        _error("UNKNOWN_KEY", "unknown metadata key 'foo'", "ES-1"),
        _error("DUPLICATE_KEY", "duplicate metadata key 'kind'", "ES-1"),
    ]


def test_record_meta_errors_ignores_unrecognised_code():
    issues: list[vp.Issue] = []
    parse_mod._record_meta_errors([("SOMETHING_ELSE", "x")], "ES-1", issues)
    assert issues == []


def test_capture_blockquote_stops_at_first_non_quote_line():
    lines = ["> first", ">second", "plain", "> after"]
    text, index = parse_mod._capture_blockquote(lines, 0)
    assert text == "first\nsecond"
    assert index == 2


def test_consume_list_meta_non_matching_line_is_malformed_and_skipped():
    issues: list[vp.Issue] = []
    lines = ["- **Parent:** BRD-1", "not a list line", "- **Kind:** leaf", "", "tail"]
    meta, index = parse_mod._consume_list_meta(lines, 0, "PRD-1", issues)
    assert meta == {"parent": "BRD-1", "kind": "leaf"}
    assert index == 3
    assert issues == [
        _error(
            "MALFORMED_META",
            "expected '- **Key:** value' under PRD-1, got 'not a list line'",
            "PRD-1",
        )
    ]


def test_inline_body_block_list_meta_leftover_is_stale_format():
    issues: list[vp.Issue] = []
    lines = ["- **Status:** delivered", "", "next"]
    index = parse_mod._parse_inline_body_block(lines, 0, "PRD-1", issues, migrate=False)
    assert index == 1
    assert issues == [
        _error("STALE_FORMAT", "list-meta leftover under inline metadata", "PRD-1")
    ]


def test_inline_body_block_list_meta_leftover_unknown_key_also_reported():
    issues: list[vp.Issue] = []
    parse_mod._parse_inline_body_block(
        ["- **Bogus:** x"], 0, "PRD-1", issues, migrate=False
    )
    assert issues == [
        _error("STALE_FORMAT", "list-meta leftover under inline metadata", "PRD-1"),
        _error("UNKNOWN_KEY", "unknown metadata key 'Bogus'", "PRD-1"),
    ]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, ""),
        (True, "true"),
        (False, "false"),
        (5, "5"),
        (0.5, "0.5"),
        ("  padded  ", "padded"),
    ],
)
def test_yaml_scalar_normalisation(value, expected):
    assert parse_mod._yaml_scalar(value) == expected


def test_yaml_meta_duplicate_surface_key_reports_duplicate():
    issues: list[vp.Issue] = []
    meta = parse_mod._yaml_meta_from_raw(
        {"title": "ignored", "Parent": "BRD-1", "parent": "BRD-2"}, "PRD-1", issues
    )
    assert meta == {"parent": "BRD-2"}
    assert issues == [
        _error("DUPLICATE_KEY", "duplicate metadata key 'parent'", "PRD-1")
    ]


def test_parse_yaml_doc_yaml_error_is_invalid_yaml():
    items, issues = vp.parse_yaml_doc("items: [unclosed", "prd.yaml")
    assert items == []
    assert [(i.severity, i.code, i.item_id) for i in issues] == [
        ("error", "INVALID_YAML", None)
    ]
    assert issues[0].message.startswith("prd.yaml: ")


def test_parse_yaml_doc_root_level_ids_without_items_key():
    text = """\
doc_type: prd
PRD-1:
  title: Checkout
  Parent: BRD-1
  Kind: container
  Spec: draft
"""
    items, issues = vp.parse_yaml_doc(text, "prd.yaml")
    assert issues == []
    assert [(i.id, i.title, i.parent, i.kind, i.spec) for i in items] == [
        ("PRD-1", "Checkout", "BRD-1", "container", "draft")
    ]


def test_parse_yaml_doc_root_level_ignores_non_id_keys():
    text = """\
doc_type: prd
notes: free text
"""
    items, issues = vp.parse_yaml_doc(text, "prd.yaml")
    assert items == []
    assert issues == []


def test_parse_yaml_doc_items_not_a_mapping():
    items, issues = vp.parse_yaml_doc("items: [a, b]\n", "prd.yaml")
    assert items == []
    assert issues == [_error("INVALID_YAML", "items must be a mapping")]


def test_validate_item_enums_invalid_kind():
    issues: list[vp.Issue] = []
    parse_mod._validate_item_enums("PRD-1", {"kind": "folder", "spec": "ready"}, issues)
    assert issues == [
        _error("INVALID_VALUE", "kind must be container|leaf, got 'folder'", "PRD-1")
    ]


def test_validate_item_enums_invalid_spec():
    issues: list[vp.Issue] = []
    parse_mod._validate_item_enums("PRD-1", {"kind": "leaf", "spec": "final"}, issues)
    assert issues == [
        _error(
            "INVALID_VALUE",
            "spec must be idea|draft|ready|deprecated, got 'final'",
            "PRD-1",
        )
    ]


_ENUM_REJECTIONS = [
    ("moscow", "Maybe", "moscow must be Could|Must|Should|Won't, got 'Maybe'"),
    ("kano", "wow", "kano must be basic|delighter|performance, got 'wow'"),
    ("goal-type", "secondary", "goal-type must be primary|support, got 'secondary'"),
    ("impact", "4", "impact must be 0.25|0.5|1|2|3, got '4'"),
    ("confidence", "certain", "confidence must be high|low|medium, got 'certain'"),
    ("effort", "huge", "effort must be L|M|S|XL, got 'huge'"),
]


@pytest.mark.parametrize(("field", "bad", "message"), _ENUM_REJECTIONS)
def test_validate_item_enums_rejects_value_outside_allowed_set(field, bad, message):
    issues: list[vp.Issue] = []
    parse_mod._validate_item_enums("PRD-1", {field: bad}, issues)
    assert issues == [_error("INVALID_VALUE", message, "PRD-1")]
    assert field in issues[0].message


_ENUM_ACCEPTED = [
    ("moscow", ["Must", "Should", "Could", "Won't"]),
    ("kano", ["basic", "performance", "delighter"]),
    ("goal-type", ["primary", "support"]),
    ("impact", ["0.25", "0.5", "1", "2", "3"]),
    ("confidence", ["low", "medium", "high"]),
    ("effort", ["S", "M", "L", "XL"]),
]


@pytest.mark.parametrize(("field", "values"), _ENUM_ACCEPTED)
def test_validate_item_enums_accepts_every_documented_value(field, values):
    for value in values:
        issues: list[vp.Issue] = []
        parse_mod._validate_item_enums("PRD-1", {field: value}, issues)
        assert issues == [], (field, value)


@pytest.mark.parametrize("field", [f for f, _, _ in _ENUM_REJECTIONS])
def test_validate_item_enums_null_sentinel_is_not_rejected(field):
    issues: list[vp.Issue] = []
    parse_mod._validate_item_enums("PRD-1", {field: "—"}, issues)
    assert issues == []


@pytest.mark.parametrize("value", ["1", "2", "3", "5", "8", "13", "29"])
def test_old_effort_points_are_a_warning(value):
    issues: list[vp.Issue] = []
    parse_mod._validate_item_enums("PRD-1", {"effort": value}, issues)
    assert issues == [
        vp.Issue.warn(
            "EFFORT_LEGACY",
            f"effort {value} is an old point value; use S|M|L|XL on the next re-score",
            "PRD-1",
        )
    ]


def test_parse_planning_dir_reports_doc_prefix_mismatch(tmp_path: Path):
    (tmp_path / "executive-summary.md").write_text(
        "## PRD-1: Misplaced\n_parent_: BRD-1 | _kind_: container | _spec_: draft\n",
        encoding="utf-8",
    )
    items, issues = vp.parse_planning_dir(tmp_path)
    assert [item.id for item in items] == ["PRD-1"]
    assert issues == [
        _error(
            "DOC_PREFIX",
            "id prefix PRD does not belong in executive-summary.md",
            "PRD-1",
        )
    ]


def test_parse_planning_dir_without_cascade_docs_is_no_docs(tmp_path: Path):
    items, issues = vp.parse_planning_dir(tmp_path)
    assert items == []
    assert issues == [_error("NO_DOCS", f"no planning md files in {tmp_path}")]
