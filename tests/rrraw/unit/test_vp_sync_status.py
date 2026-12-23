"""Branch tests for validate_planning_script.sync_status."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from validate_planning_script import sync_status as ss
from validate_planning_script.models import Issue

_PHASE = Path("phase")


def _patch(
    monkeypatch: pytest.MonkeyPatch,
    status: dict[str, Any] | None,
    *,
    parse_issues: list[Issue] | None = None,
    status_path: Path | None = _PHASE / "status.yaml",
    written: list[Any] | None = None,
    dirty_docs: tuple[str, ...] = (),
) -> None:
    monkeypatch.setattr(ss, "parse_planning_dir", lambda _d: ([], parse_issues or []))
    monkeypatch.setattr(ss, "find_status_path", lambda _d: status_path)
    monkeypatch.setattr(
        ss, "load_status", lambda _p: (status, [Issue.error("BAD", "load")])
    )
    monkeypatch.setattr(ss, "stems_for_dir", lambda _d: ["prd", "ghost", "frozen"])
    monkeypatch.setattr(ss, "compute_doc_digest", lambda _i, _d: "sha256:newnewne")
    monkeypatch.setattr(
        ss, "compute_mint_hash", lambda s: "m-" + s["levels"]["prd"]["digest"]
    )
    monkeypatch.setattr(ss, "_levels_for_dir", lambda s, _d: s["levels"])

    def _invalidate(s: dict[str, Any], *, next_track: bool) -> None:
        for doc in dirty_docs:
            s["challenge"][doc]["status"] = "dirty"

    monkeypatch.setattr(ss, "invalidate_challenge_on_digest_change", _invalidate)
    monkeypatch.setattr(ss, "challenge_map", lambda s, *, next_track: s["challenge"])
    monkeypatch.setattr(
        ss,
        "write_status_yaml",
        lambda p, s: written.append((p, s)) if written is not None else None,
    )


def _status() -> dict[str, Any]:
    return {
        "mint_hash": "m-sha256:oldoldol",
        "levels": {
            "prd": {"rev": "?", "digest": "sha256:oldoldol"},
            "frozen": {"rev": "1", "digest": "sha256:frozen00"},
            "bad": "not-a-dict",
        },
        "challenge": {"prd": {"status": "clear"}, "other": "x"},
    }


def test_short_strips_prefix_and_handles_empty() -> None:
    assert ss._short("sha256:abcdef1234") == "abcdef12"
    assert ss._short(None) == "none"


def test_parse_errors_short_circuit(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, _status(), parse_issues=[Issue.error("E", "boom")])
    changes, issues = ss.sync_status(_PHASE)
    assert changes == []
    assert issues[0].code == "E"


def test_missing_status_path(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, _status(), status_path=None)
    changes, issues = ss.sync_status(_PHASE)
    assert changes == []
    assert issues[0].code == "NO_STATUS"


def test_unloadable_status(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, None)
    changes, issues = ss.sync_status(_PHASE)
    assert changes == []
    assert issues[0].code == "BAD"


def test_open_synced_frozen_skipped_challenge_dirtied_mint_updated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written: list[Any] = []
    status = _status()
    _patch(monkeypatch, status, written=written, dirty_docs=("prd",))
    changes, issues = ss.sync_status(_PHASE)
    assert issues == []
    assert "sync\tdigest\tprd\toldoldol>newnewne" in changes
    assert any(c.startswith("skip\tfrozen\tfrozen") for c in changes)
    assert "sync\tchallenge\tprd\tclear>dirty" in changes
    assert status["levels"]["prd"]["digest"] == "sha256:newnewne"
    assert status["mint_hash"] == "m-sha256:newnewne"
    assert len(written) == 1


def test_hand_bumped_mint_hash_is_not_laundered(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written: list[Any] = []
    status = _status()
    status["mint_hash"] = "stale"
    _patch(monkeypatch, status, written=written)
    changes, _ = ss.sync_status(_PHASE)
    assert status["mint_hash"] == "stale"
    assert not any("mint_hash" in c for c in changes)
    assert len(written) == 1


def test_no_change_writes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    written: list[Any] = []
    status = _status()
    status["levels"]["prd"]["digest"] = "sha256:newnewne"
    del status["levels"]["frozen"]
    _patch(monkeypatch, status, written=written)
    changes, issues = ss.sync_status(_PHASE)
    assert changes == []
    assert issues == []
    assert written == []
