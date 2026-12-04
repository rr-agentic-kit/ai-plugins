"""Status, challenge, and digest branch tests for validate_planning_script.workspace."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from validate_planning_script import workspace as ws

_STEMS = ("prd",)
_EMPTY_PRD_ROW: dict[str, Any] = {"rev": "?", "digest": None, "pins": {}}


def _status(**overrides: Any) -> dict[str, Any]:
    status = ws.default_unfrozen_status(1, stems=_STEMS)
    status.update(overrides)
    return status


# --- _fill_status_payload -------------------------------------------------------


def test_fill_status_payload_fills_only_missing_keys() -> None:
    data: dict[str, Any] = {"track": "0.9"}
    defaults = ws.default_unfrozen_status(1)
    assert ws._fill_status_payload(data, defaults) is True
    assert data == {
        "track": "0.9",
        "product": "0.1.0?",
        "docs": "0.1.0?",
        "next": None,
        "docs_shipped": False,
        "next_levels": {},
    }


def test_fill_status_payload_complete_payload_unchanged() -> None:
    data = _status()
    before = copy.deepcopy(data)
    assert ws._fill_status_payload(data, ws.default_unfrozen_status(1)) is False
    assert data == before


# --- _fill_status_levels --------------------------------------------------------


@pytest.mark.parametrize("raw", ["absent", None, "bogus", ["prd"]])
def test_fill_status_levels_absent_or_non_dict_replaced_by_defaults(
    raw: object,
) -> None:
    data: dict[str, Any] = {} if raw == "absent" else {"levels": raw}
    defaults = ws.default_unfrozen_status(1, stems=_STEMS)
    assert ws._fill_status_levels(data, defaults) is True
    assert data["levels"] == {"prd": _EMPTY_PRD_ROW}


def test_fill_status_levels_non_dict_row_replaced_with_copy() -> None:
    data: dict[str, Any] = {"levels": {"prd": "bogus"}}
    defaults = ws.default_unfrozen_status(1, stems=_STEMS)
    assert ws._fill_status_levels(data, defaults) is True
    assert data["levels"]["prd"] == _EMPTY_PRD_ROW
    assert data["levels"]["prd"] is not defaults["levels"]["prd"]


def test_fill_status_levels_missing_row_fields_filled_existing_kept() -> None:
    data: dict[str, Any] = {"levels": {"prd": {"rev": 3}}}
    defaults = ws.default_unfrozen_status(1, stems=_STEMS)
    assert ws._fill_status_levels(data, defaults) is True
    assert data["levels"]["prd"] == {"rev": 3, "digest": None, "pins": {}}


def test_fill_status_levels_complete_rows_unchanged() -> None:
    data: dict[str, Any] = {
        "levels": {"prd": {"rev": 2, "digest": "sha256:x", "pins": {"a": 1}}}
    }
    defaults = ws.default_unfrozen_status(1, stems=_STEMS)
    assert ws._fill_status_levels(data, defaults) is False
    assert data["levels"] == {"prd": {"rev": 2, "digest": "sha256:x", "pins": {"a": 1}}}


# --- fill_status_missing --------------------------------------------------------


def test_fill_status_missing_complete_status_reports_no_change() -> None:
    data = _status()
    assert ws.fill_status_missing(data, 1, stems=_STEMS) == (False, False)


def test_fill_status_missing_product_status_missing_is_meta_change() -> None:
    data = _status()
    del data["product_status"]
    assert ws.fill_status_missing(data, 1, stems=_STEMS) == (False, True)
    assert data["product_status"] == "?"


def test_fill_status_missing_config_version_drift_is_meta_change() -> None:
    data = _status()
    assert ws.fill_status_missing(data, 2, stems=_STEMS) == (False, True)
    assert data["claude_config_version"] == 2


def test_fill_status_missing_non_dict_challenge_keys_reset() -> None:
    data = _status(challenge="bogus", next_challenge=None)
    assert ws.fill_status_missing(data, 1, stems=_STEMS) == (False, True)
    assert data["challenge"] == {}
    assert data["next_challenge"] == {}


def test_fill_status_missing_payload_gap_is_payload_change() -> None:
    data = _status()
    del data["docs_shipped"]
    assert ws.fill_status_missing(data, 1, stems=_STEMS) == (True, False)
    assert data["docs_shipped"] is False


# --- fill_rrr_status_missing ----------------------------------------------------


def test_fill_rrr_status_missing_empty_data_gets_all_defaults() -> None:
    data: dict[str, Any] = {}
    assert ws.fill_rrr_status_missing(data, 1) is True
    assert data == ws.default_rrr_status(1)


def test_fill_rrr_status_missing_keeps_existing_values() -> None:
    data: dict[str, Any] = {"track": "0.7", "claude_config_version": 1}
    assert ws.fill_rrr_status_missing(data, 1) is True
    assert data == {**ws.default_rrr_status(1), "track": "0.7"}


def test_fill_rrr_status_missing_version_drift_updates_version() -> None:
    data = ws.default_rrr_status(1)
    assert ws.fill_rrr_status_missing(data, 2) is True
    assert data == ws.default_rrr_status(2)


def test_fill_rrr_status_missing_complete_data_unchanged() -> None:
    data = ws.default_rrr_status(3)
    assert ws.fill_rrr_status_missing(data, 3) is False
    assert data == ws.default_rrr_status(3)


# --- _canonical_pins / _canonical_level / _canonical_levels ---------------------


@pytest.mark.parametrize("raw", [None, "bogus", ["brd"], 7])
def test_canonical_pins_non_dict_raw_is_empty(raw: object) -> None:
    assert ws._canonical_pins(raw) == {}


def test_canonical_pins_normalises_dict_pins_and_keeps_scalar_pins() -> None:
    raw = {
        "brd": {"rev": 2, "digest": "sha256:b", "extra": "dropped"},
        "mrd": "legacy-pin",
        3: None,
    }
    assert ws._canonical_pins(raw) == {
        "brd": {"digest": "sha256:b", "rev": 2},
        "mrd": "legacy-pin",
        "3": None,
    }


def test_canonical_pins_dict_pin_missing_fields_become_none() -> None:
    assert ws._canonical_pins({"brd": {}}) == {"brd": {"digest": None, "rev": None}}


@pytest.mark.parametrize("raw", [None, "bogus", ["prd"], 1])
def test_canonical_level_non_dict_is_empty(raw: object) -> None:
    assert ws._canonical_level(raw) == {}


def test_canonical_level_projects_known_fields_only() -> None:
    raw = {
        "rev": 1,
        "digest": "sha256:p",
        "pins": {"brd": {"rev": 2, "digest": "sha256:b"}},
        "maturity": "draft",
    }
    assert ws._canonical_level(raw) == {
        "digest": "sha256:p",
        "pins": {"brd": {"digest": "sha256:b", "rev": 2}},
        "rev": 1,
    }


@pytest.mark.parametrize("raw", [None, "bogus", ["prd"], 1])
def test_canonical_levels_non_dict_is_empty(raw: object) -> None:
    assert ws._canonical_levels(raw) == {}


def test_canonical_levels_maps_non_dict_rows_to_empty() -> None:
    raw = {"prd": {"rev": 1, "digest": "d"}, "brd": "bogus", 5: None}
    assert ws._canonical_levels(raw) == {
        "prd": {"digest": "d", "pins": {}, "rev": 1},
        "brd": {},
        "5": {},
    }


# --- _live_digest ---------------------------------------------------------------


@pytest.mark.parametrize("levels", [None, "bogus", ["prd"]])
def test_live_digest_levels_not_mapping_is_none(levels: object) -> None:
    assert ws._live_digest({"levels": levels}, "prd", next_track=False) is None


def test_live_digest_missing_levels_key_is_none() -> None:
    assert ws._live_digest({}, "prd", next_track=False) is None


@pytest.mark.parametrize("row", [None, "bogus", ["digest"]])
def test_live_digest_row_not_mapping_is_none(row: object) -> None:
    assert ws._live_digest({"levels": {"prd": row}}, "prd", next_track=False) is None


@pytest.mark.parametrize("digest", [None, 12, ["sha256:x"]])
def test_live_digest_non_str_digest_is_none(digest: object) -> None:
    status = {"levels": {"prd": {"digest": digest}}}
    assert ws._live_digest(status, "prd", next_track=False) is None


def test_live_digest_reads_levels_or_next_levels_by_track() -> None:
    status = {
        "levels": {"prd": {"digest": "sha256:cur"}},
        "next_levels": {"prd": {"digest": "sha256:next"}},
    }
    assert ws._live_digest(status, "prd", next_track=False) == "sha256:cur"
    assert ws._live_digest(status, "prd", next_track=True) == "sha256:next"


# --- invalidate_challenge_* -----------------------------------------------------


def test_invalidate_challenge_on_compose_unknown_doc_is_noop() -> None:
    status = _status(challenge={"prd": {"status": "clean", "scanned_digest": "d"}})
    before = copy.deepcopy(status)
    ws.invalidate_challenge_on_compose(status, "not-a-doc")
    assert status == before


def test_invalidate_challenge_on_compose_missing_or_non_dict_row_is_noop() -> None:
    status = _status(challenge={"mrd": "bogus"})
    ws.invalidate_challenge_on_compose(status, "prd")
    ws.invalidate_challenge_on_compose(status, "mrd")
    assert status["challenge"] == {"mrd": "bogus"}


def test_invalidate_challenge_on_compose_pending_status_untouched() -> None:
    status = _status(challenge={"prd": {"status": "pending", "scanned_digest": "d"}})
    ws.invalidate_challenge_on_compose(status, "prd")
    assert status["challenge"]["prd"] == {"status": "pending", "scanned_digest": "d"}


def test_invalidate_challenge_on_compose_dirty_accepted_becomes_dirty() -> None:
    status = _status(
        challenge={"prd": {"status": "dirty-accepted", "scanned_digest": "d"}}
    )
    ws.invalidate_challenge_on_compose(status, "prd")
    assert status["challenge"]["prd"] == {"status": "dirty", "scanned_digest": "d"}


def test_invalidate_challenge_on_digest_change_skips_unknown_and_non_dict() -> None:
    status = _status(
        challenge={
            "bogus": {"status": "clean", "scanned_digest": "stale"},
            "prd": "not-a-row",
        }
    )
    before = copy.deepcopy(status)
    ws.invalidate_challenge_on_digest_change(status)
    assert status == before


def test_invalidate_challenge_on_digest_change_matching_digest_stays_clean() -> None:
    status = _status(challenge={"prd": {"status": "clean", "scanned_digest": "d"}})
    status["levels"]["prd"]["digest"] = "d"
    ws.invalidate_challenge_on_digest_change(status)
    assert status["challenge"]["prd"] == {"status": "clean", "scanned_digest": "d"}


def test_invalidate_challenge_on_digest_change_next_track_uses_next_levels() -> None:
    status = _status(
        next_levels={"prd": {"digest": "sha256:new"}},
        next_challenge={"prd": {"status": "clean", "scanned_digest": "sha256:old"}},
    )
    ws.invalidate_challenge_on_digest_change(status, next_track=True)
    assert status["next_challenge"]["prd"]["status"] == "dirty"
    assert status["challenge"] == {}


# --- _collect_dirty_stems / _collect_scanned_stems ------------------------------


def test_collect_dirty_stems_skips_non_dict_findings() -> None:
    findings = ["prd.md", 7, None, ["prd"], {"doc": "mrd.md"}]
    assert ws._collect_dirty_stems(findings) == {"mrd"}


def test_collect_dirty_stems_falls_back_to_doc_ref() -> None:
    findings = [
        {"doc": "unknown.md", "doc_ref": "brd.md § scope"},
        {"doc": "prd.md", "doc_ref": "mrd.md"},
        {},
    ]
    assert ws._collect_dirty_stems(findings) == {"brd", "prd"}


@pytest.mark.parametrize("reviewed", [None, [], ["unknown.md", 5, ""]])
def test_collect_scanned_stems_without_usable_docs_falls_back_to_dirty(
    reviewed: list[Any] | None,
) -> None:
    assert ws._collect_scanned_stems(reviewed, {"prd", "mrd"}) == {"prd", "mrd"}


def test_collect_scanned_stems_prefers_reviewed_docs_over_dirty() -> None:
    assert ws._collect_scanned_stems(["brd.md", "junk"], {"prd"}) == {"brd"}


def test_collect_scanned_stems_no_docs_no_dirty_is_empty() -> None:
    assert ws._collect_scanned_stems(None, set()) == set()


def test_stamp_challenge_status_dirty_subset_of_scanned() -> None:
    status = _status()
    status["levels"]["prd"]["digest"] = "sha256:p"
    ws.stamp_challenge_status(
        status, [{"doc": "prd.md"}], docs_reviewed=["prd.md", "brd.md"]
    )
    assert status["challenge"] == {
        "prd": {"status": "dirty", "scanned_digest": "sha256:p"},
        "brd": {"status": "clean", "scanned_digest": None},
    }


# --- accept_challenge_residual --------------------------------------------------


def test_accept_challenge_residual_unknown_doc_skipped() -> None:
    status = _status()
    ws.accept_challenge_residual(status, ["not-a-doc"])
    assert status["challenge"] == {}


def test_accept_challenge_residual_without_live_digest_sets_none() -> None:
    status = _status()
    status["levels"]["prd"]["digest"] = None
    ws.accept_challenge_residual(status, ["prd"])
    assert status["challenge"]["prd"] == {
        "scanned_digest": None,
        "status": "dirty-accepted",
    }


def test_accept_challenge_residual_without_live_digest_keeps_prior_scan() -> None:
    status = _status(challenge={"prd": {"status": "dirty", "scanned_digest": "old"}})
    status["levels"]["prd"]["digest"] = None
    ws.accept_challenge_residual(status, ["prd"])
    assert status["challenge"]["prd"] == {
        "status": "dirty-accepted",
        "scanned_digest": "old",
    }


def test_accept_challenge_residual_row_missing_scan_key_gets_none() -> None:
    status = _status(challenge={"prd": {"status": "dirty"}})
    ws.accept_challenge_residual(status, ["prd"])
    assert status["challenge"]["prd"] == {
        "status": "dirty-accepted",
        "scanned_digest": None,
    }


def test_accept_challenge_residual_non_dict_row_replaced() -> None:
    status = _status(challenge={"prd": "bogus"})
    status["levels"]["prd"]["digest"] = "sha256:p"
    ws.accept_challenge_residual(status, ["prd"])
    assert status["challenge"]["prd"] == {
        "scanned_digest": "sha256:p",
        "status": "dirty-accepted",
    }


# --- _load_frozen_levels --------------------------------------------------------


@pytest.mark.parametrize("payload", ["[1, 2]", '"prd"', "7", "null"])
def test_load_frozen_levels_payload_not_object_is_none(
    tmp_path: Path, payload: str
) -> None:
    (tmp_path / "session-state.json").write_text(payload, encoding="utf-8")
    assert ws._load_frozen_levels(tmp_path) is None


@pytest.mark.parametrize("frozen", ["prd", {"prd": 1}, None, 3])
def test_load_frozen_levels_frozen_levels_not_list_is_none(
    tmp_path: Path, frozen: object
) -> None:
    (tmp_path / "session-state.json").write_text(
        json.dumps({"frozen_levels": frozen}), encoding="utf-8"
    )
    assert ws._load_frozen_levels(tmp_path) is None


def test_load_frozen_levels_missing_key_is_none(tmp_path: Path) -> None:
    (tmp_path / "session-state.json").write_text("{}", encoding="utf-8")
    assert ws._load_frozen_levels(tmp_path) is None


def test_load_frozen_levels_stringifies_items(tmp_path: Path) -> None:
    (tmp_path / "session-state.json").write_text(
        json.dumps({"frozen_levels": [1, "prd"]}), encoding="utf-8"
    )
    assert ws._load_frozen_levels(tmp_path) == ["1", "prd"]


def test_load_frozen_levels_track_dir_falls_back_to_parent(tmp_path: Path) -> None:
    track = tmp_path / "0.2"
    track.mkdir()
    (tmp_path / "session-state.json").write_text(
        json.dumps({"frozen_levels": ["brd"]}), encoding="utf-8"
    )
    assert ws._load_frozen_levels(track) == ["brd"]


def test_load_frozen_levels_non_track_dir_does_not_read_parent(
    tmp_path: Path,
) -> None:
    child = tmp_path / "plan"
    child.mkdir()
    (tmp_path / "session-state.json").write_text(
        json.dumps({"frozen_levels": ["brd"]}), encoding="utf-8"
    )
    assert ws._load_frozen_levels(child) is None
