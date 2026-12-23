"""Unit tests for validate_planning_script.workspace uncovered branches."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from validate_planning_script import workspace as ws


def test_resolve_within_root_rejects_escape(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(ValueError, match="outside repo root"):
        ws.resolve_within_root(outside, repo)


def test_planning_doc_path_invalid_stem(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="invalid planning doc stem"):
        ws.planning_doc_path(tmp_path, "not-a-doc")


def test_load_status_invalid_yaml(tmp_path: Path) -> None:
    path = tmp_path / "status.yaml"
    path.write_text("track: [\n", encoding="utf-8")
    data, issues = ws.load_status(path)
    assert data is None
    assert issues[0].code == "HAND_BUMP"


def test_load_status_not_mapping(tmp_path: Path) -> None:
    path = tmp_path / "status.yaml"
    path.write_text("- list\n", encoding="utf-8")
    data, issues = ws.load_status(path)
    assert data is None
    assert "mapping" in issues[0].message


def test_challenge_map_replaces_non_dict() -> None:
    status: dict = {"challenge": "bogus"}
    result = ws.challenge_map(status)
    assert result == {}
    assert status["challenge"] == {}


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", None),
        ("  ", None),
        ("prd.md § goals", "prd"),
        ("unknown.md", None),
        (42, None),
    ],
)
def test_challenge_doc_stem(value: object, expected: str | None) -> None:
    assert ws.challenge_doc_stem(value) == expected


def test_invalidate_challenge_on_compose_marks_dirty() -> None:
    status = ws.default_unfrozen_status(1)
    status["challenge"]["prd"] = {
        "status": "clean",
        "scanned_digest": "sha256:old",
    }
    ws.invalidate_challenge_on_compose(status, "prd")
    assert status["challenge"]["prd"]["status"] == "dirty"


def test_invalidate_challenge_on_digest_change() -> None:
    status = ws.default_unfrozen_status(1)
    status["levels"]["prd"]["digest"] = "sha256:new"
    status["challenge"]["prd"] = {
        "status": "clean",
        "scanned_digest": "sha256:old",
    }
    ws.invalidate_challenge_on_digest_change(status)
    assert status["challenge"]["prd"]["status"] == "dirty"


def test_accept_challenge_residual_sets_dirty_accepted() -> None:
    status = ws.default_unfrozen_status(1)
    status["levels"]["prd"]["digest"] = "sha256:prd"
    ws.accept_challenge_residual(status, ["prd"])
    assert status["challenge"]["prd"]["status"] == "dirty-accepted"
    assert status["challenge"]["prd"]["scanned_digest"] == "sha256:prd"


def test_ensure_doc_frontmatter_creates_missing_keys() -> None:
    text = "# Exec summary\n\nBody.\n"
    new_text, outcome = ws.ensure_doc_frontmatter(text, "executive-summary", None)
    assert outcome == "created"
    assert new_text.startswith("---\n")
    assert "doc_type: executive-summary" in new_text


def test_ensure_doc_frontmatter_ok_when_unchanged() -> None:
    status = ws.default_unfrozen_status(1)
    text, _ = ws.ensure_doc_frontmatter("# Body\n", "executive-summary", status)
    new_text, outcome = ws.ensure_doc_frontmatter(text, "executive-summary", status)
    assert outcome == "ok"
    assert new_text == text


def test_ensure_doc_frontmatter_preserves_status_maturity() -> None:
    status = ws.default_unfrozen_status(1, stems=("executive-summary",))
    status["levels"]["executive-summary"]["maturity"] = "code-extraction"
    text, outcome = ws.ensure_doc_frontmatter("# Body\n", "executive-summary", status)
    assert outcome == "created"
    assert "maturity: code-extraction\n" in text


def test_check_maturity_consistent_open_doc_has_no_issues() -> None:
    issues = ws._check_maturity(
        "executive-summary",
        {"executive-summary": {"maturity": "code-extraction"}},
        {"executive-summary": {"maturity": "code-extraction", "doc_rev": "?"}},
        "?",
    )
    assert issues == []


def test_check_maturity_blocks_frozen_status_rev_while_code_extraction() -> None:
    issues = ws._check_maturity(
        "executive-summary",
        {"executive-summary": {"maturity": "code-extraction", "rev": 1}},
        {"executive-summary": {"maturity": "code-extraction"}},
        1,
    )
    assert [(i.code, i.item_id) for i in issues] == [
        ("CODE_EXTRACTION_FROZEN", "executive-summary")
    ]
    assert issues[0].message == (
        "executive-summary maturity is code-extraction — freeze/rev mint blocked"
    )


def test_check_maturity_blocks_frozen_frontmatter_doc_rev() -> None:
    issues = ws._check_maturity(
        "executive-summary",
        {"executive-summary": {"maturity": "code-extraction"}},
        {"executive-summary": {"maturity": "code-extraction", "doc_rev": 1}},
        "?",
    )
    assert [(i.code, i.item_id) for i in issues] == [
        ("CODE_EXTRACTION_FROZEN", "executive-summary")
    ]
    assert issues[0].message == (
        "executive-summary frontmatter doc_rev frozen while maturity is "
        "code-extraction"
    )


def test_check_maturity_rejects_unknown_status_maturity() -> None:
    issues = ws._check_maturity(
        "executive-summary",
        {"executive-summary": {"maturity": "ready"}},
        {},
        "?",
    )
    assert [(i.code, i.item_id) for i in issues] == [
        ("INVALID_MATURITY", "executive-summary")
    ]
    assert issues[0].message == (
        "executive-summary status maturity 'ready' not in "
        "['code-extraction', 'draft']"
    )


def test_frontmatter_pins_from_frozen_parent() -> None:
    levels = {
        "brd": {"rev": 2, "digest": "sha256:brd"},
        "prd": {
            "rev": "?",
            "pins": {"brd": {"rev": 2, "digest": "sha256:brd-pin"}},
        },
    }
    pins = ws._frontmatter_pins("prd", levels)
    assert pins["brd"]["rev"] == 2
    assert pins["brd"]["digest"] == "sha256:brd-pin"


def test_levels_for_dir_next_track(tmp_path: Path) -> None:
    status = ws.default_unfrozen_status(1)
    status["next"] = "0.2"
    status["next_levels"] = {"prd": {"rev": "?", "digest": None, "pins": {}}}
    track_dir = tmp_path / "0.2"
    track_dir.mkdir()
    levels = ws._levels_for_dir(status, track_dir)
    assert "prd" in levels


def test_load_frozen_levels_from_session_state(tmp_path: Path) -> None:
    payload = {"frozen_levels": ["prd", "brd"]}
    (tmp_path / "session-state.json").write_text(json.dumps(payload), encoding="utf-8")
    assert ws._load_frozen_levels(tmp_path) == ["prd", "brd"]


def test_load_frozen_levels_invalid_json(tmp_path: Path) -> None:
    (tmp_path / "session-state.json").write_text("{bad", encoding="utf-8")
    assert ws._load_frozen_levels(tmp_path) is None


def test_docs_root_defaults_to_docs_under_repo(tmp_path: Path) -> None:
    assert ws.docs_root(tmp_path) == tmp_path / "docs"


def test_docs_root_override_inside_repo(tmp_path: Path) -> None:
    override = tmp_path / "custom-docs"
    assert ws.docs_root(tmp_path, override=override) == override


def test_docs_root_override_outside_repo_rejected(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(ValueError, match="outside repo root"):
        ws.docs_root(repo, override=tmp_path / "elsewhere")


def test_current_track_reads_rr_status(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    (docs / "rr").mkdir(parents=True)
    (docs / "rr" / "status.yaml").write_text("track: '0.2'\n", encoding="utf-8")
    assert ws.current_track(docs) == "0.2"


def test_current_track_defaults_without_status(tmp_path: Path) -> None:
    assert ws.current_track(tmp_path / "docs") == "0.1"


def test_default_rrr_status_summary_payload() -> None:
    assert ws.default_rrr_status(7) == {
        "claude_config_version": 7,
        "track": "0.1",
        "phase": "discovery",
        "product": "0.1.0?",
        "docs": "0.1.0?",
        "discovery_complete": False,
        "docs_shipped": False,
        "product_status": "?",
        "next": None,
        "summary": "Discovering — not started",
    }


def test_discovery_dir_for_version_first(tmp_path: Path) -> None:
    plan = tmp_path / "docs" / "rr" / "0.1" / "plan"
    discovery = tmp_path / "docs" / "rr" / "0.1" / "discovery"
    plan.mkdir(parents=True)
    discovery.mkdir(parents=True)
    (plan / "status.yaml").write_text("track: '0.1'\n", encoding="utf-8")
    assert ws.discovery_dir_for(plan) == discovery
    assert ws.phase_root(plan) == plan
    assert ws.track_for_phase(plan) == "0.1"


def test_stems_for_phase_dirs(tmp_path: Path) -> None:
    discovery = tmp_path / "discovery"
    plan = tmp_path / "plan"
    discovery.mkdir()
    plan.mkdir()
    assert ws.stems_for_dir(discovery) == ("executive-summary", "mrd", "brd")
    assert ws.stems_for_dir(plan) == ("prd",)
    assert ws.stems_for_dir(tmp_path) == (
        "executive-summary",
        "mrd",
        "brd",
        "prd",
    )


# --- area layout: _state/, aliases, summary vs area status --------------------


def _area(root: Path, name: str, track: str = "0.1") -> Path:
    path = root.resolve() / "docs" / "rr" / track / name
    path.mkdir(parents=True)
    return path


def test_state_path_prefers_state_dir_and_reads_legacy(tmp_path: Path) -> None:
    canonical = tmp_path / "_state" / "items.json"
    legacy = tmp_path / "items.json"
    assert ws.state_path(tmp_path, "items.json") == canonical
    legacy.write_text("{}", encoding="utf-8")
    assert ws.state_path(tmp_path, "items.json") == legacy
    canonical.parent.mkdir()
    canonical.write_text("{}", encoding="utf-8")
    assert ws.state_path(tmp_path, "items.json") == canonical


@pytest.mark.parametrize("name", ["business", "requirements", "plan"])
def test_summary_status_is_never_taken_for_an_area_status(
    tmp_path: Path, name: str
) -> None:
    area = _area(tmp_path, name)
    (area.parent.parent / "status.yaml").write_text("track: '0.9'\n", encoding="utf-8")
    (area.parent.parent.parent / "status.yaml").write_text("x: 1\n", encoding="utf-8")
    assert ws.phase_root(area) == area
    assert ws.find_status_path(area) is None
    assert ws.check_baselines(area, []) == []


def test_phase_root_finds_area_status_from_below(tmp_path: Path) -> None:
    area = _area(tmp_path, "requirements")
    history = area / "_state" / "raw-history"
    history.mkdir(parents=True)
    status = area / "_state" / "status.yaml"
    status.write_text("track: '0.1'\n", encoding="utf-8")
    assert ws.phase_root(area) == area
    assert ws.phase_root(area / "_state") == area
    assert ws.phase_root(history) == area
    assert ws.find_status_path(area) == status
    assert ws.track_for_phase(area) == "0.1"


@pytest.mark.parametrize(
    ("name", "area", "stems"),
    [
        ("business", "business", ("executive-summary", "mrd", "brd")),
        ("discovery", "business", ("executive-summary", "mrd", "brd")),
        ("requirements", "requirements", ("prd",)),
        ("plan", "requirements", ("prd",)),
        ("solution", None, ("executive-summary", "mrd", "brd", "prd")),
    ],
)
def test_area_names_and_legacy_aliases(
    tmp_path: Path, name: str, area: str | None, stems: tuple[str, ...]
) -> None:
    path = _area(tmp_path, name)
    assert ws.phase_name(path) == area
    assert ws.stems_for_dir(path) == stems


@pytest.mark.parametrize(
    ("name", "siblings", "expected"),
    [
        ("requirements", ["business", "discovery"], "business"),
        ("requirements", ["discovery"], "discovery"),
        ("plan", ["business", "discovery"], "discovery"),
        ("plan", ["business"], "business"),
        ("requirements", [], None),
        ("business", [], "business"),
        ("solution", ["business"], None),
    ],
)
def test_discovery_dir_for_sibling_order(
    tmp_path: Path, name: str, siblings: list[str], expected: str | None
) -> None:
    path = _area(tmp_path, name)
    for sibling in siblings:
        _area(tmp_path, sibling)
    found = ws.discovery_dir_for(path)
    assert (None if found is None else found.name) == expected


def test_tech_inbox_path_is_global_inside_a_track(tmp_path: Path) -> None:
    area = _area(tmp_path, "business")
    assert ws.tech_inbox_path(area) == area.parent.parent / "inbox" / "tech.md"
    assert ws.tech_inbox_path(tmp_path) == tmp_path / "tech.md"


def test_owner_is_filled_once_and_outside_mint_hash() -> None:
    data = ws.default_unfrozen_status(1, stems=("prd",))
    recorded = data["mint_hash"]
    args = {"stems": ("prd",), "owner": "rr-requirements"}
    assert ws.fill_status_missing(data, 1, **args) == (False, True)
    assert data["owner"] == "rr-requirements"
    assert ws.compute_mint_hash(data) == recorded
    data["owner"] = "someone"
    assert ws.fill_status_missing(data, 1, **args) == (False, False)
    assert data["owner"] == "someone"


# --- global slices ------------------------------------------------------------


_SCOPE_PINS = {"horizon": "H1", "posture": "greenfield", "metrics": []}


def _slice(root: Path, slice_id: str, **overrides: Any) -> Path:
    payload: dict[str, Any] = {
        "track": "0.1",
        "docs": "0.1.7",
        "product": "0.1.0?",
        "slice_id": slice_id,
        "why": "because",
        "capabilities": ["a"],
        "constraints": ["b"],
        "non_goals": ["c"],
        "success_signal": "visible",
        "pins": {"delta_paths": ["deltas/PRD-3.md"], **_SCOPE_PINS},
        **overrides,
    }
    path = root.resolve() / "docs" / "rr" / "slices" / slice_id / "slice.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(payload), encoding="utf-8")
    return path


def test_slice_deltas_resolve_under_the_solution_area(tmp_path: Path) -> None:
    requirements = _area(tmp_path, "requirements")
    _slice(tmp_path, "slice-001")
    missing = ws.check_execute_slice(requirements)
    assert [(i.code, i.message) for i in missing] == [
        (
            "EXECUTE_SLICE_DELTA_PATH",
            "slices/slice-001/slice.yaml delta path does not exist: deltas/PRD-3.md",
        )
    ]
    delta = requirements.parent / "solution" / "deltas" / "PRD-3.md"
    delta.parent.mkdir(parents=True)
    delta.write_text("# Delta\n", encoding="utf-8")
    assert ws.check_execute_slice(requirements) == []


def test_slices_are_checked_from_their_own_track_only(tmp_path: Path) -> None:
    first = _area(tmp_path, "requirements")
    second = _area(tmp_path, "requirements", track="0.2")
    _slice(tmp_path, "slice-002", track="0.2", why="")
    assert ws.check_execute_slice(first) == []
    assert "EXECUTE_SLICE_EMPTY" in {i.code for i in ws.check_execute_slice(second)}
    assert ws.check_execute_slice(_area(tmp_path, "business", track="0.2")) == []


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("a: [unclosed", "EXECUTE_SLICE_PARSE"),
        ("- a\n", "EXECUTE_SLICE_SHAPE"),
        ("slice_id: slice-003\n", "EXECUTE_SLICE_FIELDS"),
    ],
)
def test_slice_without_readable_track_is_reported_everywhere(
    tmp_path: Path, text: str, code: str
) -> None:
    areas = [_area(tmp_path, "requirements", track=t) for t in ("0.1", "0.2")]
    _slice(tmp_path, "slice-003").write_text(text, encoding="utf-8")
    for area in areas:
        assert [i.code for i in ws.check_execute_slice(area)] == [code]


def test_slice_id_must_match_its_directory(tmp_path: Path) -> None:
    requirements = _area(tmp_path, "requirements")
    path = _slice(tmp_path, "slice-004", pins={"delta_paths": [], **_SCOPE_PINS})
    path.parent.rename(path.parent.with_name("other"))
    issues = ws.check_execute_slice(requirements)
    assert [(i.code, i.item_id) for i in issues] == [
        ("EXECUTE_SLICE_FIELDS", "slice_id")
    ]


def test_kernel_frozen_before_the_scope_pins_only_warns(tmp_path: Path) -> None:
    requirements = _area(tmp_path, "requirements")
    _slice(tmp_path, "slice-006", pins={"delta_paths": []})
    issues = ws.check_execute_slice(requirements)
    assert [(i.severity, i.code, i.message, i.item_id) for i in issues] == [
        (
            "warning",
            "EXECUTE_SLICE_LEGACY_PINS",
            "slices/slice-006/slice.yaml was frozen before the pins "
            "horizon, posture, metrics; a new freeze adds them",
            "pins",
        )
    ]


def test_unmigrated_plan_dir_still_checks_its_execute_slice(tmp_path: Path) -> None:
    plan = _area(tmp_path, "plan")
    source = _slice(tmp_path, "slice-005")
    source.rename(plan / "execute-slice.yaml")
    assert [i.code for i in ws.check_execute_slice(plan)] == [
        "EXECUTE_SLICE_DELTA_PATH"
    ]
    (plan / "deltas").mkdir()
    (plan / "deltas" / "PRD-3.md").write_text("# D\n", encoding="utf-8")
    assert ws.check_execute_slice(plan) == []


def test_discovery_dir_for_skips_an_empty_sibling(tmp_path: Path) -> None:
    path = _area(tmp_path, "requirements")
    _area(tmp_path, "business")
    legacy = _area(tmp_path, "discovery")
    (legacy / "brd.md").write_text("# BRD\n", encoding="utf-8")
    assert ws.discovery_dir_for(path) == legacy.resolve()


def test_tech_inbox_stays_at_the_unmigrated_file(tmp_path: Path) -> None:
    area = _area(tmp_path, "requirements")
    rr = area.parent.parent
    (rr / "tech.md").write_text("# tech\n", encoding="utf-8")
    assert ws.tech_inbox_path(area) == rr / "tech.md"
    (rr / "inbox").mkdir()
    (rr / "inbox" / "tech.md").write_text("# tech\n", encoding="utf-8")
    assert ws.tech_inbox_path(area) == rr / "inbox" / "tech.md"
