"""workspace.py baseline, business-case, execute-slice and plan-entry branches."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from helpers import VALID_FILES
from validate_planning_script import workspace as ws
from validate_planning_script.constants import BUSINESS_CASE_REQUIRED_FIELDS

BUSINESS_CASE_FILLED: dict[str, Any] = dict.fromkeys(
    sorted(BUSINESS_CASE_REQUIRED_FIELDS), "filled"
)


def _layout(root: Path) -> tuple[Path, Path]:
    """Real version-first layout: ``docs/rr/0.1/{plan,discovery}``."""
    track = root / "docs" / "rr" / "0.1"
    plan = track / "plan"
    discovery = track / "discovery"
    plan.mkdir(parents=True)
    discovery.mkdir()
    return plan, discovery


def _write_yaml(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def _write_status(phase_dir: Path, *, brd_rev: Any) -> None:
    status = ws.default_unfrozen_status(1)
    status["levels"]["brd"]["rev"] = brd_rev
    ws.write_status_yaml(phase_dir / "status.yaml", status)


def _business_case_text() -> str:
    return "".join(f"{key}: filled\n" for key in sorted(BUSINESS_CASE_FILLED))


def _codes_and_ids(issues: list[Any]) -> list[tuple[str, str | None]]:
    return [(issue.code, issue.item_id) for issue in issues]


# --- _load_parent_items -----------------------------------------------------


def test_load_parent_items_reads_local_parent_markdown(tmp_path: Path) -> None:
    plan, discovery = _layout(tmp_path)
    (plan / "brd.md").write_text(VALID_FILES["brd.md"], encoding="utf-8")
    (discovery / "brd.md").write_text(
        "# BRD\n\n## BRD-9: Other\n_parent_: MRD-1 | _kind_: leaf | _spec_: ready\n",
        encoding="utf-8",
    )
    items = ws._load_parent_items(plan, "brd")
    assert [item.id for item in items] == ["BRD-1"]


def test_load_parent_items_falls_back_to_discovery_markdown(tmp_path: Path) -> None:
    plan, discovery = _layout(tmp_path)
    (discovery / "brd.md").write_text(VALID_FILES["brd.md"], encoding="utf-8")
    items = ws._load_parent_items(plan, "brd")
    assert [item.id for item in items] == ["BRD-1"]
    assert items[0].source_file == "brd.md"


def test_load_parent_items_without_discovery_is_empty(tmp_path: Path) -> None:
    plan = tmp_path / "docs" / "rr" / "0.1" / "plan"
    plan.mkdir(parents=True)
    assert ws._load_parent_items(plan, "brd") == []


def test_load_parent_items_discovery_without_sources_is_empty(
    tmp_path: Path,
) -> None:
    plan, _ = _layout(tmp_path)
    assert ws._load_parent_items(plan, "brd") == []


def test_load_parent_items_corrupt_items_json_is_empty(tmp_path: Path) -> None:
    plan, discovery = _layout(tmp_path)
    (discovery / "items.json").write_text("{bad", encoding="utf-8")
    assert ws._load_parent_items(plan, "brd") == []


@pytest.mark.parametrize(
    "payload",
    [["BRD-1"], {"items": {"BRD-1": {}}}, {"items": "BRD-1"}, {"other": []}],
    ids=["list-payload", "dict-items", "str-items", "missing-items"],
)
def test_load_parent_items_non_conforming_payload_is_empty(
    tmp_path: Path, payload: Any
) -> None:
    plan, discovery = _layout(tmp_path)
    _write_json(discovery / "items.json", payload)
    assert ws._load_parent_items(plan, "brd") == []


def test_load_parent_items_skips_foreign_non_dict_and_non_str_id_rows(
    tmp_path: Path,
) -> None:
    plan, discovery = _layout(tmp_path)
    rows = [
        "junk",
        {"doc": "mrd", "id": "MRD-1"},
        {"doc": "brd", "id": 7},
        {
            "doc": "brd",
            "id": "BRD-3",
            "title": "Keep",
            "parent": "MRD-1",
            "kind": "container",
            "spec": "ready",
            "status": "active",
        },
    ]
    _write_json(discovery / "items.json", {"items": rows})
    items = ws._load_parent_items(plan, "brd")
    assert len(items) == 1
    kept = items[0]
    assert (
        kept.id,
        kept.title,
        kept.prefix,
        kept.doc,
        kept.parent,
        kept.kind,
        kept.spec,
        kept.status,
        kept.source_file,
    ) == (
        "BRD-3",
        "Keep",
        "BRD",
        "brd",
        "MRD-1",
        "container",
        "ready",
        "active",
        str(discovery / "items.json"),
    )


# --- _merged_levels_for_pins ------------------------------------------------


def test_merged_levels_without_discovery_status_returns_levels(
    tmp_path: Path,
) -> None:
    plan, _ = _layout(tmp_path)
    levels = {"prd": {"rev": "?"}}
    assert ws._merged_levels_for_pins(plan, levels) == levels


def test_merged_levels_with_corrupt_discovery_status_returns_levels(
    tmp_path: Path,
) -> None:
    plan, discovery = _layout(tmp_path)
    _write_yaml(discovery / "status.yaml", "levels: [\n")
    levels = {"prd": {"rev": "?"}}
    assert ws._merged_levels_for_pins(plan, levels) == levels


# --- check_baselines --------------------------------------------------------


def test_check_baselines_corrupt_status_returns_load_issue(tmp_path: Path) -> None:
    plan, _ = _layout(tmp_path)
    _write_yaml(plan / "status.yaml", "track: [\n")
    issues = ws.check_baselines(plan, [])
    assert [(i.severity, i.code) for i in issues] == [("error", "HAND_BUMP")]
    assert issues[0].message.startswith("status.yaml: ")


# --- check_business_case ----------------------------------------------------


def test_check_business_case_resolves_from_discovery_sibling(tmp_path: Path) -> None:
    plan, discovery = _layout(tmp_path)
    _write_yaml(discovery / "business-case.yaml", _business_case_text())
    assert ws.check_business_case(plan) == []


def test_check_business_case_missing_everywhere(tmp_path: Path) -> None:
    plan, _ = _layout(tmp_path)
    issues = ws.check_business_case(plan)
    assert [(i.code, i.message) for i in issues] == [
        ("MISSING_BUSINESS_CASE", "business-case.yaml is required")
    ]


def test_check_business_case_invalid_yaml(tmp_path: Path) -> None:
    plan, _ = _layout(tmp_path)
    _write_yaml(plan / "business-case.yaml", "vision: [\n")
    issues = ws.check_business_case(plan)
    assert [i.code for i in issues] == ["BUSINESS_CASE_PARSE"]
    assert issues[0].message.startswith("business-case.yaml is not valid YAML: ")


def test_check_business_case_non_mapping(tmp_path: Path) -> None:
    plan, _ = _layout(tmp_path)
    _write_yaml(plan / "business-case.yaml", "- vision\n- problem\n")
    issues = ws.check_business_case(plan)
    assert [(i.code, i.message) for i in issues] == [
        ("BUSINESS_CASE_SHAPE", "business-case.yaml must be a mapping")
    ]


def test_check_business_case_empty_required_text_fields(tmp_path: Path) -> None:
    plan, _ = _layout(tmp_path)
    payload = {
        **BUSINESS_CASE_FILLED,
        "vision": "",
        "problem": None,
        "north_star": "   ",
    }
    _write_json(plan / "business-case.yaml", payload)
    issues = ws.check_business_case(plan)
    assert _codes_and_ids(issues) == [
        ("BUSINESS_CASE_EMPTY", "vision"),
        ("BUSINESS_CASE_EMPTY", "problem"),
        ("BUSINESS_CASE_EMPTY", "north_star"),
    ]
    assert issues[0].message == "business-case.yaml field 'vision' must be non-empty"


# --- execute-slice ----------------------------------------------------------


_NO_ROOT = Path("unused")


def _slice_issues(payload: dict[str, Any], delta_root: Path) -> list[ws.Issue]:
    """Slice issues except missing required fields and the old-kernel warning."""
    issues = ws._check_slice_payload(payload, delta_root, "execute-slice.yaml")
    ignored = {"EXECUTE_SLICE_FIELDS", "EXECUTE_SLICE_LEGACY_PINS"}
    return [issue for issue in issues if issue.code not in ignored]


def _delta_issues(delta_paths: list[Any], delta_root: Path) -> list[ws.Issue]:
    return _slice_issues({"pins": {"delta_paths": delta_paths}}, delta_root)


def test_execute_slice_empty_fields_flag_blank_values_in_order() -> None:
    issues = _slice_issues(
        {"why": "", "success_signal": None, "slice_id": "  "}, _NO_ROOT
    )
    assert _codes_and_ids(issues) == [
        ("EXECUTE_SLICE_EMPTY", "why"),
        ("EXECUTE_SLICE_EMPTY", "success_signal"),
        ("EXECUTE_SLICE_EMPTY", "slice_id"),
    ]
    assert (
        issues[1].message
        == "execute-slice.yaml field 'success_signal' must be non-empty"
    )


def test_execute_slice_empty_fields_accept_filled_and_absent_keys() -> None:
    assert _slice_issues({"why": "because"}, _NO_ROOT) == []


def test_execute_slice_delta_paths_reject_non_string_and_blank_entries(
    tmp_path: Path,
) -> None:
    issues = _delta_issues([123, "   "], tmp_path)
    assert _codes_and_ids(issues) == [
        ("EXECUTE_SLICE_DELTA_PATH", "pins.delta_paths"),
        ("EXECUTE_SLICE_DELTA_PATH", "pins.delta_paths"),
    ]
    assert issues[0].message == (
        "execute-slice.yaml pins.delta_paths entry must be a non-empty string"
    )


def test_execute_slice_delta_paths_reject_symlink_escape(tmp_path: Path) -> None:
    plan = tmp_path / "plan"
    plan.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("secret\n", encoding="utf-8")
    (plan / "link.md").symlink_to(outside)
    issues = _delta_issues(["link.md"], plan)
    assert [(i.code, i.message, i.item_id) for i in issues] == [
        (
            "EXECUTE_SLICE_DELTA_PATH",
            "execute-slice.yaml delta path escapes plan/: link.md",
            "link.md",
        )
    ]


def test_execute_slice_delta_paths_accept_existing_relative_file(
    tmp_path: Path,
) -> None:
    (tmp_path / "delta.md").write_text("d\n", encoding="utf-8")
    assert _delta_issues(["delta.md"], tmp_path) == []


def test_execute_slice_pins_must_be_mapping_when_present(tmp_path: Path) -> None:
    issues = _slice_issues({"pins": ["a"]}, tmp_path)
    assert [(i.code, i.message, i.item_id) for i in issues] == [
        ("EXECUTE_SLICE_PINS", "execute-slice.yaml pins must be a mapping", "pins")
    ]


def test_execute_slice_pins_absent_is_not_checked(tmp_path: Path) -> None:
    assert _slice_issues({}, tmp_path) == []


def test_execute_slice_pins_missing_delta_paths(tmp_path: Path) -> None:
    issues = _slice_issues({"pins": {}}, tmp_path)
    assert [(i.code, i.message, i.item_id) for i in issues] == [
        (
            "EXECUTE_SLICE_PINS",
            "execute-slice.yaml pins.delta_paths is required",
            "pins.delta_paths",
        )
    ]


def test_execute_slice_pins_delta_paths_not_a_list(tmp_path: Path) -> None:
    issues = _slice_issues({"pins": {"delta_paths": "delta.md"}}, tmp_path)
    assert [(i.code, i.message, i.item_id) for i in issues] == [
        (
            "EXECUTE_SLICE_PINS",
            "execute-slice.yaml pins.delta_paths must be a list",
            "pins.delta_paths",
        )
    ]


def test_execute_slice_pins_valid_delta_paths(tmp_path: Path) -> None:
    (tmp_path / "delta.md").write_text("d\n", encoding="utf-8")
    issues = _slice_issues({"pins": {"delta_paths": ["delta.md"]}}, tmp_path)
    assert issues == []


_SCOPE_PINS: dict[str, Any] = {
    "horizon": "B1",
    "posture": "brownfield",
    "metrics": ["activation rate"],
}


def _scope_issues(**pins: Any) -> list[tuple[str, str, str | None]]:
    payload = {"pins": {"delta_paths": [], **pins}}
    issues = ws._check_slice_payload(payload, _NO_ROOT, "slice.yaml")
    return [
        (issue.code, issue.message.removeprefix("slice.yaml pins."), issue.item_id)
        for issue in issues
        if issue.code != "EXECUTE_SLICE_FIELDS"
    ]


@pytest.mark.parametrize("metrics", [[], ["activation rate", "weekly saves"]])
def test_slice_scope_pins_valid(metrics: list[str]) -> None:
    assert _scope_issues(**{**_SCOPE_PINS, "metrics": metrics}) == []


@pytest.mark.parametrize("missing", ["horizon", "posture", "metrics"])
def test_slice_scope_pins_come_together(missing: str) -> None:
    pins = {key: value for key, value in _SCOPE_PINS.items() if key != missing}
    assert _scope_issues(**pins) == [
        ("EXECUTE_SLICE_PINS", f"{missing} is required", f"pins.{missing}")
    ]


@pytest.mark.parametrize(
    ("pin", "value", "problem"),
    [
        ("posture", "docs_ahead", "must be greenfield|brownfield, got 'docs_ahead'"),
        ("posture", None, "must be greenfield|brownfield, got null"),
        (
            "posture",
            ["brownfield"],
            "must be greenfield|brownfield, got a list",
        ),
        ("horizon", "H1", "must be B0|B1|B2|B3|B4 on brownfield, got 'H1'"),
        ("horizon", {"B1": 1}, "must be B0|B1|B2|B3|B4 on brownfield, got a mapping"),
        ("horizon", None, "must be B0|B1|B2|B3|B4 on brownfield, got null"),
        ("metrics", None, "must be a list of metric names"),
        ("metrics", "activation rate", "must be a list of metric names"),
        ("metrics", ["activation rate", " "], "must be a list of metric names"),
        ("metrics", [1], "must be a list of metric names"),
    ],
)
def test_slice_scope_pin_values(pin: str, value: object, problem: str) -> None:
    assert _scope_issues(**{**_SCOPE_PINS, pin: value}) == [
        ("EXECUTE_SLICE_PINS", f"{pin} {problem}", f"pins.{pin}")
    ]


def test_slice_horizon_is_checked_without_a_usable_posture() -> None:
    any_horizon = "must be H0|H1|H2|H3|B0|B1|B2|B3|B4, got 'H9'"
    bad = {"posture": "docs_ahead", "horizon": "H9", "metrics": []}
    horizon_issue = ("EXECUTE_SLICE_PINS", f"horizon {any_horizon}", "pins.horizon")
    assert horizon_issue in _scope_issues(**bad)
    assert horizon_issue in _scope_issues(horizon="H9", metrics=[])
    assert len(_scope_issues(**{**bad, "horizon": "B2"})) == 1


def test_slice_pin_problems_are_reported_in_one_run() -> None:
    issues = ws._check_slice_payload(
        {"pins": {"horizon": "H9", "posture": "greenfield"}}, _NO_ROOT, "slice.yaml"
    )
    assert [i.item_id for i in issues if i.code == "EXECUTE_SLICE_PINS"] == [
        "pins.delta_paths",
        "pins.metrics",
        "pins.horizon",
    ]


def test_check_execute_slice_absent_file_is_ok(tmp_path: Path) -> None:
    assert ws.check_execute_slice(tmp_path) == []


def test_check_execute_slice_invalid_yaml(tmp_path: Path) -> None:
    _write_yaml(tmp_path / "execute-slice.yaml", "why: [\n")
    issues = ws.check_execute_slice(tmp_path)
    assert [i.code for i in issues] == ["EXECUTE_SLICE_PARSE"]
    assert issues[0].message.startswith("execute-slice.yaml is not valid YAML: ")


def test_check_execute_slice_non_mapping(tmp_path: Path) -> None:
    _write_yaml(tmp_path / "execute-slice.yaml", "- why\n")
    issues = ws.check_execute_slice(tmp_path)
    assert [(i.code, i.message) for i in issues] == [
        ("EXECUTE_SLICE_SHAPE", "execute-slice.yaml must be a mapping")
    ]


# --- _discovery_brd_frozen --------------------------------------------------


def test_discovery_brd_frozen_without_status_is_false(tmp_path: Path) -> None:
    _, discovery = _layout(tmp_path)
    assert ws._discovery_brd_frozen(discovery) is False


def test_discovery_brd_frozen_with_corrupt_status_is_false(tmp_path: Path) -> None:
    _, discovery = _layout(tmp_path)
    _write_yaml(discovery / "status.yaml", "levels: [\n")
    assert ws._discovery_brd_frozen(discovery) is False


def test_discovery_brd_frozen_with_integer_rev_is_true(tmp_path: Path) -> None:
    _, discovery = _layout(tmp_path)
    _write_status(discovery, brd_rev=1)
    assert ws._discovery_brd_frozen(discovery) is True


def test_discovery_brd_frozen_with_open_rev_is_false(tmp_path: Path) -> None:
    _, discovery = _layout(tmp_path)
    _write_status(discovery, brd_rev="?")
    assert ws._discovery_brd_frozen(discovery) is False


def test_discovery_brd_frozen_without_brd_row_is_false(tmp_path: Path) -> None:
    _, discovery = _layout(tmp_path)
    status = ws.default_unfrozen_status(1, stems=("mrd",))
    ws.write_status_yaml(discovery / "status.yaml", status)
    assert ws._discovery_brd_frozen(discovery) is False


# --- check_plan_entry -------------------------------------------------------


def test_plan_entry_brd_frozen_via_discovery_session_state(tmp_path: Path) -> None:
    plan, discovery = _layout(tmp_path)
    _write_json(discovery / "session-state.json", {"frozen_levels": ["brd"]})
    _write_yaml(discovery / "business-case.yaml", _business_case_text())
    assert ws.check_plan_entry(plan) == []


def test_plan_entry_brd_frozen_via_discovery_status(tmp_path: Path) -> None:
    plan, discovery = _layout(tmp_path)
    _write_status(discovery, brd_rev=2)
    _write_yaml(plan / "business-case.yaml", _business_case_text())
    assert ws.check_plan_entry(plan) == []


def test_plan_entry_frozen_levels_in_plan_dir_include_brd(tmp_path: Path) -> None:
    plan, _ = _layout(tmp_path)
    _write_json(plan / "session-state.json", {"frozen_levels": ["brd", "prd"]})
    _write_yaml(plan / "business-case.yaml", _business_case_text())
    assert ws.check_plan_entry(plan) == []


def test_plan_entry_frozen_levels_without_brd_and_unfrozen_discovery(
    tmp_path: Path,
) -> None:
    plan, discovery = _layout(tmp_path)
    _write_json(plan / "session-state.json", {"frozen_levels": ["prd"]})
    _write_status(discovery, brd_rev="?")
    _write_yaml(plan / "business-case.yaml", _business_case_text())
    issues = ws.check_plan_entry(plan)
    assert [i.code for i in issues] == ["PLAN_ENTRY_BRD"]


def test_plan_entry_unfrozen_brd_reports_brd_before_business_case(
    tmp_path: Path,
) -> None:
    plan, _ = _layout(tmp_path)
    issues = ws.check_plan_entry(plan)
    assert [i.code for i in issues] == ["PLAN_ENTRY_BRD", "MISSING_BUSINESS_CASE"]


# --- has_prd_doc ------------------------------------------------------------


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("prd.md", True),
        ("prd.yaml", True),
        ("brd.md", False),
    ],
)
def test_has_prd_doc_detects_markdown_and_legacy_yaml(
    tmp_path: Path, filename: str, expected: bool
) -> None:
    (tmp_path / filename).write_text("x\n", encoding="utf-8")
    assert ws.has_prd_doc(tmp_path) is expected


def test_has_prd_doc_empty_dir_is_false(tmp_path: Path) -> None:
    assert ws.has_prd_doc(tmp_path) is False
