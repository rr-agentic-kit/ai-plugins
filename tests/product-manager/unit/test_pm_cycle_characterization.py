"""Characterization of pm_validate.checks._check_cycles (behavior-preserving refactor pin)."""

from __future__ import annotations

import pytest
from pm_helpers import item
from pm_validate import Issue, checks

CYCLE = [Issue.error("CYCLE", "parent walk contains a cycle")]


def _n(nid: str, parent: str | None):
    return item(nid, parent=parent, moscow="Must")


def test_empty_list_has_no_cycle():
    assert checks._check_cycles([]) == []


def test_no_cycle_single_root():
    assert checks._check_cycles([_n("ES-1", None)]) == []


def test_two_node_cycle():
    assert checks._check_cycles([_n("ES-1", "ES-2"), _n("ES-2", "ES-1")]) == CYCLE


def test_self_parent_is_cycle():
    assert checks._check_cycles([_n("ES-1", "ES-1")]) == CYCLE


def test_long_chain_without_cycle():
    items = [_n(f"ES-{i}", f"ES-{i + 1}") for i in range(1, 200)] + [_n("ES-200", None)]
    assert checks._check_cycles(items) == []


def test_cycle_reachable_from_non_cyclic_child():
    items = [_n("ES-1", "ES-2"), _n("ES-2", "ES-3"), _n("ES-3", "ES-2")]
    assert checks._check_cycles(items) == CYCLE
    assert checks._check_cycles(list(reversed(items))) == CYCLE


def test_unknown_parent_is_ignored():
    assert checks._check_cycles([_n("ES-1", "ES-99")]) == []


def test_unknown_parent_does_not_mask_real_cycle():
    items = [_n("ES-1", "ES-99"), _n("ES-2", "ES-3"), _n("ES-3", "ES-2")]
    assert checks._check_cycles(items) == CYCLE


@pytest.mark.parametrize("flip", [False, True])
def test_multiple_disjoint_cycles_report_single_issue(flip):
    items = [
        _n("ES-1", "ES-2"),
        _n("ES-2", "ES-1"),
        _n("ES-3", "ES-4"),
        _n("ES-4", "ES-3"),
        _n("ES-5", "ES-5"),
    ]
    assert checks._check_cycles(items[::-1] if flip else items) == CYCLE


def test_very_deep_chain_does_not_hit_recursion_limit():
    items = [_n(f"ES-{i}", f"ES-{i + 1}") for i in range(1, 5000)] + [
        _n("ES-5000", None)
    ]
    assert checks._check_cycles(items) == []
