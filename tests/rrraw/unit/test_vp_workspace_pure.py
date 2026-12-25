"""Path, frontmatter, and pin branch tests for validate_planning_script.workspace."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from validate_planning_script import workspace as ws

_FROZEN_STAMP = "2026-03-04T05:06:07Z"


def _phase(tmp_path: Path, *parts: str) -> Path:
    """Create a phase dir with a local status.yaml so ``phase_root`` stops there."""
    phase = tmp_path.joinpath(*parts)
    phase.mkdir(parents=True)
    (phase / "status.yaml").write_text("track: '0.1'\n", encoding="utf-8")
    return phase


# --- find_repo_root -------------------------------------------------------------


def test_find_repo_root_returns_nearest_git_ancestor(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    nested = repo / "docs" / "rr"
    nested.mkdir(parents=True)
    assert ws.find_repo_root(nested) == repo.resolve()


def test_find_repo_root_accepts_git_file_marker(tmp_path: Path) -> None:
    repo = tmp_path / "worktree"
    repo.mkdir()
    (repo / ".git").write_text("gitdir: ../elsewhere\n", encoding="utf-8")
    nested = repo / "a"
    nested.mkdir()
    assert ws.find_repo_root(nested) == repo.resolve()


# --- planning_doc_path ----------------------------------------------------------


def test_planning_doc_path_rejects_symlink_escaping_planning_dir(
    tmp_path: Path,
) -> None:
    planning = tmp_path / "plan"
    planning.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (planning / "prd.md").symlink_to(outside / "prd.md")
    with pytest.raises(ValueError, match="is outside planning dir"):
        ws.planning_doc_path(planning, "prd")


def test_planning_doc_path_returns_resolved_in_dir_path(tmp_path: Path) -> None:
    planning = tmp_path / "plan"
    planning.mkdir()
    assert ws.planning_doc_path(planning, "prd") == planning.resolve() / "prd.md"
    assert (
        ws.challenge_report_path(planning, "prd")
        == planning.resolve() / "_state" / "prd.challenge.report.md"
    )


# --- docs_root ------------------------------------------------------------------


def test_docs_root_override_is_resolved_under_repo(tmp_path: Path) -> None:
    custom = tmp_path / "custom-docs"
    assert ws.docs_root(tmp_path, override=custom) == custom.resolve()


def test_docs_root_override_outside_repo_rejected(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(ValueError, match="outside repo root"):
        ws.docs_root(repo, override=tmp_path / "elsewhere")


# --- phase_root / plans_root / track_for_phase / discovery_dir_for --------------


def test_plans_root_is_alias_of_phase_root(tmp_path: Path) -> None:
    phase = _phase(tmp_path, "plan")
    nested = phase / "sub" / "deeper"
    nested.mkdir(parents=True)
    assert ws.plans_root(nested) == phase.resolve()
    assert ws.plans_root(nested) == ws.phase_root(nested)


def test_track_for_phase_non_track_parent_is_none(tmp_path: Path) -> None:
    phase = _phase(tmp_path, "docs", "plan")
    assert ws.track_for_phase(phase) is None


def test_track_for_phase_track_parent_is_returned(tmp_path: Path) -> None:
    phase = _phase(tmp_path, "docs", "rr", "1.2", "plan")
    assert ws.track_for_phase(phase) == "1.2"


def test_discovery_dir_for_discovery_root_returns_itself(tmp_path: Path) -> None:
    discovery = _phase(tmp_path, "0.1", "discovery")
    assert ws.discovery_dir_for(discovery) == discovery.resolve()


def test_discovery_dir_for_unrelated_phase_is_none(tmp_path: Path) -> None:
    other = _phase(tmp_path, "0.1", "plans")
    assert ws.discovery_dir_for(other) is None


def test_discovery_dir_for_plan_without_sibling_is_none(tmp_path: Path) -> None:
    plan = _phase(tmp_path, "0.1", "plan")
    assert ws.discovery_dir_for(plan) is None


# --- _preserve_created ----------------------------------------------------------


def test_preserve_created_keeps_valid_string_stripped() -> None:
    assert ws._preserve_created(f"  {_FROZEN_STAMP} ") == _FROZEN_STAMP


def test_preserve_created_keeps_date_only_string() -> None:
    assert ws._preserve_created("2026-03-04") == "2026-03-04"


def test_preserve_created_invalid_string_falls_back_to_now(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ws, "_utc_now_stamp", lambda: "NOW-STAMP")
    assert ws._preserve_created("yesterday") == "NOW-STAMP"


@pytest.mark.parametrize("raw", [None, 20260304, ["2026-03-04"]])
def test_preserve_created_non_string_falls_back_to_now(
    raw: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ws, "_utc_now_stamp", lambda: "NOW-STAMP")
    assert ws._preserve_created(raw) == "NOW-STAMP"


def test_preserve_created_datetime_normalised_to_utc() -> None:
    naive = datetime(2026, 3, 4, 5, 6, 7)
    offset = datetime(2026, 3, 4, 7, 6, 7, tzinfo=timezone(timedelta(hours=2)))
    assert ws._preserve_created(naive) == _FROZEN_STAMP
    assert ws._preserve_created(offset) == _FROZEN_STAMP
    assert ws._preserve_created(datetime(2026, 3, 4, 5, 6, 7, tzinfo=UTC)) == (
        _FROZEN_STAMP
    )


# --- _frontmatter_pins ----------------------------------------------------------


def test_frontmatter_pins_frozen_parent_without_explicit_pin() -> None:
    levels: dict[str, Any] = {
        "brd": {"rev": 2, "digest": "sha256:brd"},
        "prd": {"rev": "?", "pins": {}},
    }
    assert ws._frontmatter_pins("prd", levels) == {
        "brd": {"rev": 2, "digest": "sha256:brd"}
    }


def test_frontmatter_pins_frozen_parent_without_child_row() -> None:
    levels: dict[str, Any] = {"brd": {"rev": 1, "digest": "sha256:brd"}}
    assert ws._frontmatter_pins("prd", levels) == {
        "brd": {"rev": 1, "digest": "sha256:brd"}
    }


def test_frontmatter_pins_explicit_pin_without_rev_uses_parent_rev() -> None:
    levels: dict[str, Any] = {
        "brd": {"rev": 4, "digest": "sha256:live"},
        "prd": {"pins": {"brd": {"digest": "sha256:pinned"}}},
    }
    assert ws._frontmatter_pins("prd", levels) == {
        "brd": {"rev": 4, "digest": "sha256:pinned"}
    }


@pytest.mark.parametrize("parent_rev", ["?", None, 0, True])
def test_frontmatter_pins_unfrozen_parent_is_empty(parent_rev: object) -> None:
    levels: dict[str, Any] = {
        "brd": {"rev": parent_rev, "digest": "sha256:brd"},
        "prd": {"pins": {"brd": {"rev": 2, "digest": "sha256:pinned"}}},
    }
    assert ws._frontmatter_pins("prd", levels) == {}


def test_frontmatter_pins_stem_without_parent_is_empty() -> None:
    levels: dict[str, Any] = {"executive-summary": {"rev": 3, "digest": "sha256:x"}}
    assert ws._frontmatter_pins("executive-summary", levels) == {}


# --- dump_frontmatter -----------------------------------------------------------


def test_dump_frontmatter_nonempty_pins_block_exact_yaml() -> None:
    fm = {
        "doc_type": "prd",
        "track": "0.1",
        "doc_rev": 3,
        "maturity": "draft",
        "pins": {"brd": {"rev": 2, "digest": "sha256:abc"}},
        "created": _FROZEN_STAMP,
    }
    assert ws.dump_frontmatter(fm) == (
        "---\n"
        "doc_type: prd\n"
        'track: "0.1"\n'
        "doc_rev: 3\n"
        "maturity: draft\n"
        "pins:\n"
        "  brd:\n"
        "    rev: 2\n"
        "    digest: sha256:abc\n"
        f"created: {_FROZEN_STAMP}\n"
        "---\n"
    )


def test_dump_frontmatter_empty_pins_and_open_rev_exact_yaml() -> None:
    fm = {
        "doc_type": "brd",
        "track": "0.2",
        "doc_rev": "?",
        "pins": {},
        "created": _FROZEN_STAMP,
    }
    assert ws.dump_frontmatter(fm) == (
        "---\n"
        "doc_type: brd\n"
        'track: "0.2"\n'
        'doc_rev: "?"\n'
        "pins: {}\n"
        f"created: {_FROZEN_STAMP}\n"
        "---\n"
    )


def test_dump_frontmatter_roundtrips_through_parse() -> None:
    fm = {
        "doc_type": "prd",
        "track": "0.1",
        "doc_rev": 3,
        "pins": {"brd": {"rev": 2, "digest": "sha256:abc"}},
        "created": _FROZEN_STAMP,
    }
    parsed = ws.parse_frontmatter(ws.dump_frontmatter(fm) + "# Body\n")
    assert parsed["pins"] == {"brd": {"rev": 2, "digest": "sha256:abc"}}
    assert parsed["doc_rev"] == 3
    assert parsed["track"] == "0.1"


# --- ensure_doc_frontmatter -----------------------------------------------------


def test_ensure_doc_frontmatter_retains_old_maturity_when_status_has_none() -> None:
    old_fm = {
        "doc_type": "prd",
        "track": "0.1",
        "doc_rev": "?",
        "maturity": "draft",
        "pins": {},
        "created": _FROZEN_STAMP,
    }
    text = ws.dump_frontmatter(old_fm) + "# Body\n"
    new_text, outcome = ws.ensure_doc_frontmatter(text, "prd", None)
    assert outcome == "ok"
    assert new_text == text


def test_ensure_doc_frontmatter_drops_unknown_old_maturity() -> None:
    text = (
        "---\n"
        "doc_type: prd\n"
        'track: "0.1"\n'
        'doc_rev: "?"\n'
        "maturity: bogus\n"
        "pins: {}\n"
        f"created: {_FROZEN_STAMP}\n"
        "---\n"
        "# Body\n"
    )
    new_text, outcome = ws.ensure_doc_frontmatter(text, "prd", None)
    assert outcome == "fixed"
    assert new_text == (
        "---\n"
        "doc_type: prd\n"
        'track: "0.1"\n'
        'doc_rev: "?"\n'
        "pins: {}\n"
        f"created: {_FROZEN_STAMP}\n"
        "---\n"
        "# Body\n"
    )


def test_ensure_doc_frontmatter_aligned_key_mismatch_is_fixed_not_created() -> None:
    # Partial frontmatter (required keys missing) would be "created" unless an
    # existing key disagrees with the rebuilt value, which wins as "fixed".
    text = '---\ndoc_type: prd\ntrack: "9.9"\n---\n# Body\n'
    new_text, outcome = ws.ensure_doc_frontmatter(text, "prd", None)
    assert outcome == "fixed"
    assert 'track: "0.1"' in new_text
    assert new_text.endswith("---\n# Body\n")


def test_ensure_doc_frontmatter_missing_keys_without_mismatch_is_created() -> None:
    text = '---\ndoc_type: prd\ntrack: "0.1"\n---\n# Body\n'
    _, outcome = ws.ensure_doc_frontmatter(text, "prd", None)
    assert outcome == "created"


# --- is_frozen_rev --------------------------------------------------------------


@pytest.mark.parametrize(
    ("rev", "expected"),
    [
        (1, True),
        (7, True),
        (True, False),
        (False, False),
        (0, False),
        (-3, False),
        ("1", False),
        (1.0, False),
        ("?", False),
        (None, False),
    ],
)
def test_is_frozen_rev(rev: object, expected: bool) -> None:
    assert ws.is_frozen_rev(rev) is expected


# --- keys a person added to the frontmatter -------------------------------------


_OWN_KEYS = {"reviewers": ["Ana", "Õie"], "epic": {"id": 7}, "due": date(2027, 1, 5)}


def test_ensure_doc_frontmatter_keeps_own_keys_and_drops_the_stub() -> None:
    own = "reviewers: [Ana, Õie]\nepic: {id: 7}\ndue: 2027-01-05\n"
    text = f"---\n{own}version: 1\ntraces_from: brd\n---\n# Body\n"
    new_text, outcome = ws.ensure_doc_frontmatter(text, "prd", None)
    assert outcome == "fixed"
    fm = ws.parse_frontmatter(new_text)
    assert {key: fm[key] for key in _OWN_KEYS} == _OWN_KEYS
    assert not {"version", "traces_from"} & fm.keys()
    assert new_text.endswith("---\n# Body\n")


def test_ensure_doc_frontmatter_with_own_keys_is_stable() -> None:
    text = "---\nnote: |\n  two\n  lines\nepic: {id: 7}\n---\n# Body\n"
    once, _ = ws.ensure_doc_frontmatter(text, "prd", None)
    assert ws.parse_frontmatter(once)["note"] == "two\nlines\n"
    assert ws.ensure_doc_frontmatter(once, "prd", None) == (once, "ok")
