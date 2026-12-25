"""validate.py branch tests: validate_dir phase merge, registry load, priority methods."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import validate_planning_script as vp
from helpers import VALID_FILES, error_codes, write_planning
from validate_planning_script.validate import (
    _check_json_priority_methods,
    _load_registry,
)

# --- _check_json_priority_methods -----------------------------------------


def test_json_row_without_priority_method_is_missing_key():
    rows = [{"id": "ES-1", "doc": "executive-summary"}]
    assert _check_json_priority_methods(rows) == [
        vp.Issue.error("MISSING_KEY", "json item missing priority_method", "ES-1")
    ]


def test_json_row_with_wrong_priority_method_is_priority_method():
    rows = [{"id": "ES-1", "doc": "executive-summary", "priority_method": "rice"}]
    assert _check_json_priority_methods(rows) == [
        vp.Issue.error(
            "PRIORITY_METHOD",
            "priority_method must be moscow for executive-summary",
            "ES-1",
        )
    ]


def test_json_row_with_matching_priority_method_is_clean():
    rows = [{"id": "PRD-1.1", "doc": "prd", "priority_method": "rice"}]
    assert _check_json_priority_methods(rows) == []


def test_json_row_with_unknown_doc_is_skipped():
    rows = [{"id": "XYZ-1", "doc": "unknown-doc", "priority_method": "anything"}]
    assert _check_json_priority_methods(rows) == []


# --- validate_dir: plan phase merges sibling discovery ---------------------


def _discovery_files() -> dict[str, str]:
    return {name: text for name, text in VALID_FILES.items() if name != "prd.md"}


def _write_track(
    root: Path,
    *,
    with_discovery: bool,
    names: tuple[str, str] = ("business", "requirements"),
) -> Path:
    track = root / "docs" / "rr" / "0.1"
    if with_discovery:
        write_planning(track / names[0], _discovery_files())
    return write_planning(track / names[1], {"prd.md": VALID_FILES["prd.md"]})


@pytest.mark.parametrize("names", [("business", "requirements"), ("discovery", "plan")])
def test_plan_dir_resolves_prd_parent_through_discovery_sibling(
    tmp_path: Path, names: tuple[str, str]
):
    plan = _write_track(tmp_path, with_discovery=True, names=names)
    issues = vp.validate_dir(plan)
    assert error_codes(issues) == set(), [i.format() for i in issues]


def test_plan_dir_without_discovery_sibling_has_broken_prd_parent(tmp_path: Path):
    plan = _write_track(tmp_path, with_discovery=False)
    broken = [i for i in vp.validate_dir(plan) if i.code == "BROKEN_PARENT"]
    assert [(i.item_id, i.severity) for i in broken] == [("PRD-1", "error")]


# --- _load_registry --------------------------------------------------------


def _session(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "session-state.json"
    path.write_text(text, encoding="utf-8")
    return path


def test_registry_missing_file_is_none(tmp_path: Path):
    assert _load_registry(tmp_path / "session-state.json") is None


def test_registry_invalid_json_is_none(tmp_path: Path):
    # Current contract: a corrupt session-state.json is swallowed, not reported.
    assert _load_registry(_session(tmp_path, "{")) is None


def test_registry_returns_item_registry_mapping(tmp_path: Path):
    path = _session(tmp_path, '{"item_registry": {"ES-1": {"spec": "ready"}}}')
    assert _load_registry(path) == {"ES-1": {"spec": "ready"}}


@pytest.mark.parametrize("registry", ["[]", '"ES-1"', "7", "null"])
def test_registry_non_mapping_item_registry_is_none(tmp_path: Path, registry: str):
    path = _session(tmp_path, f'{{"item_registry": {registry}}}')
    assert _load_registry(path) is None


def test_registry_object_without_item_registry_is_none(tmp_path: Path):
    assert _load_registry(_session(tmp_path, "{}")) is None


@pytest.mark.parametrize("payload", ["[]", '"text"', "3"])
def test_registry_non_object_payload_is_none(tmp_path: Path, payload: str):
    result: Any = _load_registry(_session(tmp_path, payload))
    assert result is None
