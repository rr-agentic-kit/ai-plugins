"""Rationale closed key, ledger shape, drift (in-memory)."""

from __future__ import annotations

from pathlib import Path

import pytest
import validate_planning_script as vp
import yaml
from helpers import VALID_LEDGER, codes, error_codes, item, prd_rice
from validate_planning_script.ledger import check_ledger_shape


def _ledger() -> dict:
    data = yaml.safe_load(VALID_LEDGER)
    assert isinstance(data, dict)
    return data


def test_missing_rationale_on_ranked_leaf():
    issues = vp.check_rationale(
        [
            item("PRD-1", parent="BRD-1", kind="container", spec="draft"),
            prd_rice("PRD-1.1", parent="PRD-1"),
        ],
        _ledger(),
    )
    assert "MISSING_RATIONALE" in error_codes(issues)


def test_dangling_rationale_id():
    issues = vp.check_rationale(
        [prd_rice("PRD-1.1", parent="PRD-1", rationale="r-999")],
        _ledger(),
    )
    assert "BROKEN_RATIONALE" in error_codes(issues)


def test_valid_rationale_on_ranked_leaf():
    issues = vp.check_rationale(
        [prd_rice("PRD-1.1", parent="PRD-1", rationale="r-004")],
        _ledger(),
    )
    assert error_codes(issues) == set()


def test_container_skips_rationale():
    issues = vp.check_rationale(
        [item("PRD-1", parent="BRD-1", kind="container", spec="draft")],
        _ledger(),
    )
    assert error_codes(issues) == set()


def test_malformed_ledger_not_mapping(tmp_path: Path):
    path = tmp_path / "decision-ledger.yaml"
    path.write_text("just a string\n", encoding="utf-8")
    ledger, issues = vp.load_ledger(path)
    assert ledger is None
    assert "LEDGER_MALFORMED" in error_codes(issues)


def test_malformed_ledger_missing_flips_when():
    issues = check_ledger_shape(
        {
            "evidence": {},
            "rationales": {
                "r-001": {
                    "decision": "accept",
                    "subject": "ES-3",
                    "flips_when": [],
                    "status": "live",
                }
            },
        }
    )
    assert "LEDGER_MALFORMED" in error_codes(issues)


def test_missing_ledger_is_warning():
    ledger, issues = vp.load_ledger(Path("/no/such/decision-ledger.yaml"))
    assert ledger is None
    assert "LEDGER_MISSING" in codes(issues)
    assert "LEDGER_MISSING" not in error_codes(issues)
    ranked = [item("ES-1", parent=None, moscow="Must")]
    assert "MISSING_RATIONALE" not in error_codes(vp.check_rationale(ranked, None))


def test_rationale_key_drift():
    md = [prd_rice("PRD-1.1", parent="PRD-1", rationale="r-004")]
    row = md[0].to_record()
    row["rationale"] = "r-001"
    issues = vp.check_drift(md, [row])
    assert "DRIFT" in error_codes(issues)


def _live_rationale(flip: dict) -> dict:
    return {
        "rationales": {
            "r-001": {"decision": "accept", "status": "live", "flips_when": [flip]}
        }
    }


# id -> (ledger, expected code, message fragment, expected item_id)
_LEDGER_SHAPE_BRANCHES = {
    "evidence-not-mapping": (
        {"evidence": [], "rationales": {}},
        "LEDGER_MALFORMED",
        "evidence must be a mapping",
        None,
    ),
    "evidence-bad-id": (
        {"evidence": {"nope": {"status": "supported"}}, "rationales": {}},
        "LEDGER_MALFORMED",
        "malformed evidence id",
        "nope",
    ),
    "evidence-record-not-mapping": (
        {"evidence": {"e-001": "x"}, "rationales": {}},
        "LEDGER_MALFORMED",
        "e-001 must be a mapping",
        "e-001",
    ),
    "evidence-bad-status": (
        {"evidence": {"e-001": {"status": "bogus"}}, "rationales": {}},
        "LEDGER_MALFORMED",
        "evidence status 'bogus'",
        "e-001",
    ),
    "rationales-not-mapping": (
        {"rationales": []},
        "LEDGER_MALFORMED",
        "rationales must be a mapping",
        None,
    ),
    "rationale-bad-id": (
        {"rationales": {"nope": {}}},
        "LEDGER_MALFORMED",
        "malformed rationale id",
        "nope",
    ),
    "rationale-record-not-mapping": (
        {"rationales": {"r-001": "x"}},
        "LEDGER_MALFORMED",
        "r-001 must be a mapping",
        "r-001",
    ),
    "flip-fact-unknown-evidence": (
        _live_rationale({"kind": "fact", "evidence": "e-999"}),
        "BROKEN_RATIONALE",
        "evidence e-999 does not exist",
        "r-001",
    ),
    "flip-metric-missing-value": (
        _live_rationale({"kind": "metric", "metric": "x", "op": "<"}),
        "LEDGER_MALFORMED",
        "metric requires value",
        "r-001",
    ),
    "flip-event-empty-text": (
        _live_rationale({"kind": "event", "text": ""}),
        "LEDGER_MALFORMED",
        "event requires text",
        "r-001",
    ),
    "queue-bad-status": (
        {"rationales": {}, "re_decision_queue": [{"status": "bogus"}]},
        "LEDGER_MALFORMED",
        "re_decision_queue[0] status 'bogus'",
        None,
    ),
    "queue-unknown-rationale": (
        {"rationales": {}, "re_decision_queue": [{"rationale": "r-001"}]},
        "BROKEN_RATIONALE",
        "queue points at unknown rationale r-001",
        None,
    ),
}


@pytest.mark.parametrize(
    ("ledger", "code", "fragment", "item_id"),
    list(_LEDGER_SHAPE_BRANCHES.values()),
    ids=list(_LEDGER_SHAPE_BRANCHES),
)
def test_check_ledger_shape_branch(ledger, code, fragment, item_id):
    issues = check_ledger_shape(ledger)
    matches = [
        issue
        for issue in issues
        if issue.code == code and fragment in issue.message and issue.item_id == item_id
    ]
    assert matches, [issue.format() for issue in issues]
