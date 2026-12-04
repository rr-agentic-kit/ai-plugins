"""Branch tests for validate_planning_script.ledger (isolated inputs)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import validate_planning_script as vp
from helpers import item, prd_rice
from validate_planning_script import ledger as ledger_mod


def _error(code: str, message: str, item_id: str | None = None) -> vp.Issue:
    return vp.Issue.error(code, message, item_id)


def _record(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "decision": "accept",
        "flips_when": [{"kind": "event", "text": "Incumbent ships"}],
    }
    base.update(overrides)
    return base


# --- is_ranked_leaf -------------------------------------------------------


def test_is_ranked_leaf_container_is_false_even_with_priority_value():
    container = item("ES-1", parent=None, kind="container", moscow="Must")
    assert ledger_mod.is_ranked_leaf(container) is False


def test_is_ranked_leaf_control_ranked_moscow_leaf_is_true():
    assert ledger_mod.is_ranked_leaf(item("ES-1", parent=None, moscow="Must")) is True


def test_is_ranked_leaf_unknown_method_is_false(monkeypatch: pytest.MonkeyPatch):
    leaf = prd_rice("PRD-1.1", parent="PRD-1")
    assert ledger_mod.is_ranked_leaf(leaf) is True
    monkeypatch.setitem(ledger_mod.DOC_METHOD, "prd", "bespoke")
    assert ledger_mod.is_ranked_leaf(leaf) is False


# --- load_ledger ----------------------------------------------------------


def test_load_ledger_yaml_syntax_error_is_ledger_malformed(tmp_path: Path):
    path = tmp_path / "decision-ledger.yaml"
    path.write_text("rationales: [unclosed\n", encoding="utf-8")
    data, issues = vp.load_ledger(path)
    assert data is None
    assert [(i.severity, i.code, i.item_id) for i in issues] == [
        ("error", "LEDGER_MALFORMED", None)
    ]
    assert issues[0].message.startswith("decision-ledger.yaml: ")


# --- _check_queue_section -------------------------------------------------


def test_queue_section_not_a_list():
    issues = ledger_mod._check_queue_section({"re_decision_queue": {"a": 1}}, {})
    assert issues == [_error("LEDGER_MALFORMED", "re_decision_queue must be a list")]


def test_queue_section_entry_not_a_mapping_is_flagged_by_index():
    issues = ledger_mod._check_queue_section(
        {"re_decision_queue": [{"status": "open"}, "stray"]}, {}
    )
    assert issues == [
        _error("LEDGER_MALFORMED", "re_decision_queue[1] must be a mapping")
    ]


# --- _check_metric_flip ---------------------------------------------------

_OPS_SUFFIX = "in ['!=', '<', '<=', '==', '>', '>=']"


@pytest.mark.parametrize(
    "entry",
    [
        {"kind": "metric", "op": ">", "value": 1},
        {"kind": "metric", "metric": "", "op": ">", "value": 1},
        {"kind": "metric", "metric": "nps", "value": 1},
        {"kind": "metric", "metric": "nps", "op": "~", "value": 1},
    ],
)
def test_metric_flip_missing_or_invalid_metric_or_op(entry):
    issues = ledger_mod._check_metric_flip("r-001", 3, entry)
    assert issues == [
        _error(
            "LEDGER_MALFORMED",
            f"flips_when[3] metric requires metric and op {_OPS_SUFFIX}",
            "r-001",
        )
    ]


def test_metric_flip_missing_value_is_the_only_issue():
    issues = ledger_mod._check_metric_flip(
        "r-001", 0, {"kind": "metric", "metric": "nps", "op": ">="}
    )
    assert issues == [
        _error("LEDGER_MALFORMED", "flips_when[0] metric requires value", "r-001")
    ]


def test_metric_flip_complete_entry_is_clean():
    entry = {"kind": "metric", "metric": "nps", "op": ">=", "value": 0}
    assert ledger_mod._check_metric_flip("r-001", 0, entry) == []


# --- _check_fact_flip -----------------------------------------------------


@pytest.mark.parametrize(
    "entry",
    [
        {"kind": "fact"},
        {"kind": "fact", "evidence": "bogus"},
        {"kind": "fact", "evidence": 1},
        {"kind": "fact", "evidence": "e-1"},
    ],
)
def test_fact_flip_malformed_evidence_pointer(entry):
    issues = ledger_mod._check_fact_flip("r-001", 2, entry, {"e-001"})
    assert issues == [
        _error(
            "LEDGER_MALFORMED",
            "flips_when[2] fact requires evidence e-NNN",
            "r-001",
        )
    ]


def test_fact_flip_well_formed_but_unknown_pointer_is_broken_rationale():
    issues = ledger_mod._check_fact_flip(
        "r-001", 0, {"kind": "fact", "evidence": "e-002"}, {"e-001"}
    )
    assert issues == [
        _error(
            "BROKEN_RATIONALE", "flips_when[0] evidence e-002 does not exist", "r-001"
        )
    ]


def test_fact_flip_known_pointer_is_clean():
    entry = {"kind": "fact", "evidence": "e-001"}
    assert ledger_mod._check_fact_flip("r-001", 0, entry, {"e-001"}) == []


# --- _check_flip_entry ----------------------------------------------------


def test_flip_entry_not_a_mapping():
    issues = ledger_mod._check_flip_entry("r-001", 2, "stray", set())
    assert issues == [
        _error("LEDGER_MALFORMED", "flips_when[2] must be a mapping", "r-001")
    ]


@pytest.mark.parametrize(
    ("entry", "got"),
    [
        ({"kind": "magic"}, "'magic'"),
        ({"text": "no kind"}, "None"),
    ],
)
def test_flip_entry_kind_outside_metric_fact_event(entry, got):
    issues = ledger_mod._check_flip_entry("r-001", 1, entry, set())
    assert issues == [
        _error(
            "LEDGER_MALFORMED",
            f"flips_when[1] kind must be metric|fact|event, got {got}",
            "r-001",
        )
    ]


# --- _check_rationale_record ---------------------------------------------


def test_rationale_record_control_is_clean():
    assert ledger_mod._check_rationale_record("r-001", _record(), set()) == []


def test_rationale_record_invalid_status():
    issues = ledger_mod._check_rationale_record("r-001", _record(status="dead"), set())
    assert issues == [
        _error(
            "LEDGER_MALFORMED",
            "status must be live|invalidated|superseded, got 'dead'",
            "r-001",
        )
    ]


def test_rationale_record_invalid_condition_strength():
    issues = ledger_mod._check_rationale_record(
        "r-001", _record(condition_strength="strong"), set()
    )
    assert issues == [
        _error(
            "LEDGER_MALFORMED",
            "condition_strength must be measurable|observable|vague, got 'strong'",
            "r-001",
        )
    ]


# --- check_rationale ------------------------------------------------------


def test_check_rationale_rationales_not_a_mapping_returns_empty():
    ranked_without_rationale = [item("ES-1", parent=None, moscow="Must")]
    assert vp.check_rationale(ranked_without_rationale, {"rationales": ["r-001"]}) == []


def test_check_rationale_ledger_without_rationales_key_returns_empty():
    ranked_without_rationale = [item("ES-1", parent=None, moscow="Must")]
    assert vp.check_rationale(ranked_without_rationale, {"version": 1}) == []


def test_check_rationale_ranked_leaf_without_rationale_is_flagged_control():
    issues = vp.check_rationale(
        [item("ES-1", parent=None, moscow="Must")], {"rationales": {}}
    )
    assert issues == [
        _error("MISSING_RATIONALE", "ranked leaf missing Rationale", "ES-1")
    ]


def test_check_rationale_unranked_leaf_without_rationale_is_skipped():
    unranked = item("PRD-1.1", parent="PRD-1")
    assert vp.check_rationale([unranked], {"rationales": {}}) == []
