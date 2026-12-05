"""Graph, parent, supersede, and reserved-slot error codes in validate_planning_script.checks."""

from __future__ import annotations

from collections import defaultdict

import pytest
import validate_planning_script as vp
from helpers import item, prd_rice
from validate_planning_script import checks


def _pairs(issues: list[vp.Issue]) -> list[tuple[str, str | None]]:
    """Exact (code, item_id) pairs, order preserved."""
    return [(issue.code, issue.item_id) for issue in issues]


def _cascade_chain() -> list[vp.Item]:
    return [
        item("ES-1", parent=None, moscow="Must"),
        item("MRD-1", parent="ES-1", kano="basic"),
        item("BRD-1", parent="MRD-1", moscow="Must"),
    ]


# --- check_unique_and_ids: DEPTH ------------------------------------------------


def test_depth_three_id_reports_depth_and_invalid_id_in_order():
    """DEPTH is reachable: it is gated on '.' count, not on ID_RE.

    'PRD-1.2.3' fails ID_RE (INVALID_ID) *and* has two dots (DEPTH), so both are
    emitted, INVALID_ID first.
    """
    issues = vp.check_unique_and_ids([item("PRD-1.2.3", parent="PRD-1.2", spec="idea")])

    assert _pairs(issues) == [
        ("INVALID_ID", "PRD-1.2.3"),
        ("DEPTH", "PRD-1.2.3"),
    ]


def test_depth_one_dot_id_has_no_depth_issue():
    issues = vp.check_unique_and_ids([prd_rice("PRD-1.2", parent="PRD-1")])

    assert issues == []


# --- _check_nested_parent / _check_es_parent / _check_cross_doc_parent ----------


def test_nested_parent_missing_reports_broken_parent_only():
    # Parent shape is correct (PRD-1) but PRD-1 is absent from the item set.
    issues = vp.check_parents([prd_rice("PRD-1.1", parent="PRD-1")])

    assert _pairs(issues) == [("BROKEN_PARENT", "PRD-1.1")]
    assert issues[0].message == "parent PRD-1 does not exist"


def test_nested_parent_wrong_and_missing_reports_both_codes_in_order():
    issues = vp.check_parents([prd_rice("PRD-1.1", parent="BRD-9")])

    assert _pairs(issues) == [
        ("PARENT_SHAPE", "PRD-1.1"),
        ("BROKEN_PARENT", "PRD-1.1"),
    ]


def test_es_with_parent_reports_parent_shape():
    issues = vp.check_parents(
        [
            item("ES-1", parent=None, moscow="Must"),
            item("ES-2", parent="ES-1", moscow="Must"),
        ]
    )

    assert _pairs(issues) == [("PARENT_SHAPE", "ES-2")]
    assert issues[0].message == "ES top-level parent must be —"


def test_es_without_parent_has_no_issues():
    assert vp.check_parents([item("ES-1", parent=None, moscow="Must")]) == []


def test_non_es_top_level_without_parent_reports_broken_parent():
    issues = vp.check_parents([item("MRD-1", parent=None, kano="basic")])

    assert _pairs(issues) == [("BROKEN_PARENT", "MRD-1")]
    assert issues[0].message == "missing cross-doc parent"


def test_non_es_top_level_parent_not_in_set_reports_broken_parent():
    issues = vp.check_parents([item("MRD-1", parent="ES-9", kano="basic")])

    assert _pairs(issues) == [("BROKEN_PARENT", "MRD-1")]
    assert issues[0].message == "parent ES-9 does not exist"


# --- PRD exception C2-7 ---------------------------------------------------------


def test_prd_may_parent_directly_to_brd():
    items = [*_cascade_chain(), prd_rice("PRD-1", parent="BRD-1", kind="leaf")]

    assert vp.check_parents(items) == []


def test_prd_may_parent_directly_to_es():
    # child_lv(3) - 3 == ES level (0): only reachable via the PRD exception.
    items = [
        item("ES-1", parent=None, moscow="Must"),
        prd_rice("PRD-1", parent="ES-1"),
    ]

    assert vp.check_parents(items) == []


def test_prd_may_parent_directly_to_mrd_as_implemented():
    """Characterisation: the exception also admits MRD (child_lv - 2).

    The pack text expected PRD->MRD to be rejected; the implementation allows it
    (allowed_levels = {2, 1, 0} for PRD), so the oracle pins the real contract.
    """
    items = [
        item("ES-1", parent=None, moscow="Must"),
        item("MRD-1", parent="ES-1", kano="basic"),
        prd_rice("PRD-1", parent="MRD-1"),
    ]

    assert vp.check_parents(items) == []


def test_prd_parent_prd_is_level_skip():
    items = [
        *_cascade_chain(),
        prd_rice("PRD-1", parent="BRD-1"),
        prd_rice("PRD-2", parent="PRD-1"),
    ]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [("LEVEL_SKIP", "PRD-2")]
    assert issues[0].message == "parent PRD-1 skips cascade level"


@pytest.mark.parametrize(
    ("child", "parent_id"),
    [
        ("BRD-2", "ES-1"),
        ("BRD-2", "BRD-1"),
        ("MRD-2", "MRD-1"),
    ],
)
def test_non_prd_boundary_outside_previous_level_is_level_skip(child, parent_id):
    # The exception is PRD-only: every other prefix must parent exactly one up.
    kwargs = {"kano": "basic"} if child.startswith("MRD") else {"moscow": "Must"}
    items = [*_cascade_chain(), item(child, parent=parent_id, **kwargs)]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [("LEVEL_SKIP", child)]


# --- _check_cycles --------------------------------------------------------------


def test_three_node_parent_cycle_reports_single_cycle_issue():
    # Listed so the DFS must recurse A -> B -> C before it meets A again (grey).
    a = item("ES-1", parent="ES-2", moscow="Must")
    b = item("ES-2", parent="ES-3", moscow="Must")
    c = item("ES-3", parent="ES-1", moscow="Must")

    issues = checks._check_cycles([a, b, c])

    assert issues == [vp.Issue.error("CYCLE", "parent walk contains a cycle")]


def test_check_parents_reports_cycle_code_for_three_node_cycle():
    items = [
        item("ES-1", parent="ES-2", moscow="Must"),
        item("ES-2", parent="ES-3", moscow="Must"),
        item("ES-3", parent="ES-1", moscow="Must"),
    ]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [
        ("PARENT_SHAPE", "ES-1"),
        ("PARENT_SHAPE", "ES-2"),
        ("PARENT_SHAPE", "ES-3"),
        ("CYCLE", None),
    ]


def test_self_parent_reports_cycle():
    issues = checks._check_cycles([item("PRD-1", parent="PRD-1", spec="idea")])

    assert _pairs(issues) == [("CYCLE", None)]


def test_acyclic_deep_chain_reports_no_cycle_even_when_listed_child_first():
    chain = [*_cascade_chain(), prd_rice("PRD-1", parent="BRD-1")]

    assert checks._check_cycles(list(reversed(chain))) == []
    assert vp.check_parents(chain) == []


def test_shared_ancestor_is_not_a_cycle():
    # Second sibling reaches an already-finished (black) parent: must not trip.
    items = [
        item("ES-1", parent=None, moscow="Must"),
        item("MRD-1", parent="ES-1", kano="basic"),
        item("MRD-2", parent="ES-1", kano="basic"),
    ]

    assert checks._check_cycles(items) == []


# --- _check_supersedes_link -----------------------------------------------------


def test_supersedes_target_missing_reports_broken_supersede():
    issues = vp.check_parents(
        [item("ES-1", parent=None, moscow="Must", supersedes="ES-9")]
    )

    assert _pairs(issues) == [("BROKEN_SUPERSEDE", "ES-1")]
    assert issues[0].message == "supersedes ES-9 does not exist"


def test_supersedes_old_not_pointing_back_reports_supersede_pair_on_new_item():
    items = [
        item("ES-1", parent=None, moscow="Must", spec="deprecated"),
        item("ES-2", parent=None, moscow="Must", supersedes="ES-1"),
    ]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [("SUPERSEDE_PAIR", "ES-2")]
    assert issues[0].message == "ES-1 must set superseded_by ES-2"


def test_supersedes_old_not_deprecated_reports_supersede_pair_on_old_item():
    items = [
        item("ES-1", parent=None, moscow="Must", spec="ready", superseded_by="ES-2"),
        item("ES-2", parent=None, moscow="Must", supersedes="ES-1"),
    ]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [("SUPERSEDE_PAIR", "ES-1")]
    assert issues[0].message == "ES-1 must be spec:deprecated when superseded"


def test_supersedes_neither_backref_nor_deprecated_reports_both_pair_issues():
    items = [
        item("ES-1", parent=None, moscow="Must", spec="ready"),
        item("ES-2", parent=None, moscow="Must", supersedes="ES-1"),
    ]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [("SUPERSEDE_PAIR", "ES-2"), ("SUPERSEDE_PAIR", "ES-1")]


def test_valid_supersede_pair_has_no_issues():
    items = [
        item(
            "ES-1", parent=None, moscow="Must", spec="deprecated", superseded_by="ES-2"
        ),
        item("ES-2", parent=None, moscow="Must", supersedes="ES-1"),
    ]

    assert vp.check_parents(items) == []


# --- _check_superseded_by_link --------------------------------------------------


def test_superseded_by_partner_without_supersedes_reports_supersede_pair():
    items = [
        item(
            "ES-1", parent=None, moscow="Must", spec="deprecated", superseded_by="ES-2"
        ),
        item("ES-2", parent=None, moscow="Must"),
    ]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [("SUPERSEDE_PAIR", "ES-1")]
    assert issues[0].message == "ES-2 must set supersedes ES-1"


def test_superseded_by_partner_pointing_elsewhere_reports_supersede_pair():
    items = [
        item(
            "ES-1", parent=None, moscow="Must", spec="deprecated", superseded_by="ES-2"
        ),
        item("ES-2", parent=None, moscow="Must", supersedes="ES-3"),
        item(
            "ES-3", parent=None, moscow="Must", spec="deprecated", superseded_by="ES-2"
        ),
    ]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [("SUPERSEDE_PAIR", "ES-1")]
    assert issues[0].message == "ES-2 must set supersedes ES-1"


def test_superseded_by_target_missing_reports_broken_supersede():
    items = [
        item(
            "ES-1", parent=None, moscow="Must", spec="deprecated", superseded_by="ES-9"
        )
    ]

    issues = vp.check_parents(items)

    assert _pairs(issues) == [("BROKEN_SUPERSEDE", "ES-1")]
    assert issues[0].message == "superseded_by ES-9 does not exist"


# --- _add_reserved_raw / _reserved_slots ----------------------------------------


def _slots(raw: object, prefix: str = "ES"):
    top: dict[str, set[int]] = defaultdict(set)
    nested: dict[tuple[str, str], set[int]] = defaultdict(set)
    checks._add_reserved_raw(raw, prefix, top, nested)
    return dict(top), dict(nested)


def test_add_reserved_raw_bool_true_is_ignored():
    assert _slots(True) == ({}, {})
    assert _slots(False) == ({}, {})


def test_add_reserved_raw_int_counts_as_top_level_slot():
    assert _slots(2) == ({"ES": {2}}, {})


def test_add_reserved_raw_digit_string_counts_as_top_level_slot():
    assert _slots("2") == ({"ES": {2}}, {})


def test_add_reserved_raw_dotted_string_counts_as_nested_slot():
    assert _slots("1.2", "PRD") == ({}, {("PRD", "PRD-1"): {2}})


@pytest.mark.parametrize("raw", ["abc", "", "1.x", "x.2", "1.2.3x", None, 1.5, ["2"]])
def test_add_reserved_raw_garbage_is_ignored(raw):
    assert _slots(raw) == ({}, {})


def test_reserved_bool_does_not_fill_numbering_gap():
    # If True were treated as int 1, slots {1, 2} would be dense and hide the gap.
    items = [item("ES-2", parent=None, moscow="Must")]

    issues = vp.check_numbering(items, {"executive-summary": [True]})

    assert _pairs(issues) == [("NUMBERING", None)]


def test_reserved_digit_string_fills_numbering_gap():
    items = [
        item("ES-1", parent=None, moscow="Must"),
        item("ES-3", parent=None, moscow="Must"),
    ]

    assert vp.check_numbering(items, {"executive-summary": ["2"]}) == []


def test_reserved_slots_skips_unknown_stem_and_non_list_values():
    top, nested = checks._reserved_slots(
        {
            "unknown-stem": [1],
            "executive-summary": "2",
            "mrd": {"a": 1},
            "brd": 3,
        }
    )

    assert (dict(top), dict(nested)) == ({}, {})


def test_reserved_slots_keeps_valid_stem_next_to_skipped_ones():
    top, nested = checks._reserved_slots(
        {
            "unknown-stem": [1],
            "executive-summary": [2, True, "x"],
            "prd": ["1.2"],
        }
    )

    assert (dict(top), dict(nested)) == ({"ES": {2}}, {("PRD", "PRD-1"): {2}})


@pytest.mark.parametrize("empty", [None, {}])
def test_reserved_slots_empty_input_yields_no_slots(empty):
    top, nested = checks._reserved_slots(empty)

    assert (dict(top), dict(nested)) == ({}, {})
