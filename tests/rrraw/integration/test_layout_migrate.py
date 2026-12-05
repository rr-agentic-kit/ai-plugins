"""Layout migrate: phase-first, track subdirs, legacy docs/plans/."""

from __future__ import annotations

from pathlib import Path

import pytest
import validate_planning_script as vp
from validate_planning_script import layout_migrate as lm
from validate_planning_script.layout_migrate import migrate_docs_layout


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_migrate_already_ok(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    rr = docs / "rr"
    rr.mkdir(parents=True)
    (rr / "rrr-status.yaml").write_text(
        "track: '0.1'\nphase: discovery\n", encoding="utf-8"
    )
    status, message = migrate_docs_layout(docs)
    assert status == "ok"
    assert "migrated" in message


def _phase_first_docs(docs: Path) -> None:
    _write(docs / "discovery" / "brd.md", "# BRD\n")
    _write(docs / "plan" / "prd.md", "# PRD\n")
    _write(docs / "rrr-status.yaml", "track: '0.1'\nphase: discovery\nsummary: x\n")


def _snapshot(root: Path) -> dict[str, str | None]:
    """Relative path -> file text (None for directories)."""
    return {
        str(p.relative_to(root)): p.read_text(encoding="utf-8") if p.is_file() else None
        for p in sorted(root.rglob("*"))
    }


def test_migrate_phase_first_moves_phase_files(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    _write(docs / "discovery" / "brd.md", "# BRD\n")
    _write(docs / "plan" / "prd.md", "# PRD\n")
    _write(docs / "rrr-status.yaml", "track: '0.2'\n")

    status, message = migrate_docs_layout(docs)

    rr = docs / "rr"
    assert status == "fixed"
    assert message == "; ".join(
        [
            f"moved {docs / 'discovery' / 'brd.md'} \u2192 {rr / '0.2' / 'discovery' / 'brd.md'}",
            f"moved {docs / 'plan' / 'prd.md'} \u2192 {rr / '0.2' / 'plan' / 'prd.md'}",
            f"moved {docs / 'rrr-status.yaml'} \u2192 {rr / 'rrr-status.yaml'}",
        ]
    )
    assert (rr / "0.2" / "discovery" / "brd.md").read_text(encoding="utf-8") == (
        "# BRD\n"
    )
    assert (rr / "0.2" / "plan" / "prd.md").read_text(encoding="utf-8") == "# PRD\n"
    assert not (docs / "discovery").exists()
    assert not (docs / "plan").exists()


@pytest.mark.parametrize("with_phase_dir", [True, False])
def test_migrate_parking_files_move_into_rr(
    tmp_path: Path, with_phase_dir: bool
) -> None:
    docs = tmp_path / "docs"
    _write(docs / "rrr-status.yaml", "track: '0.1'\nphase: discovery\nsummary: x\n")
    _write(docs / "future.md", "# Future\n")
    if with_phase_dir:
        (docs / "discovery").mkdir()

    status, message = migrate_docs_layout(docs)

    rr = docs / "rr"
    assert status == "fixed"
    assert message == "; ".join(
        [
            f"moved {docs / 'rrr-status.yaml'} \u2192 {rr / 'rrr-status.yaml'}",
            f"moved {docs / 'future.md'} \u2192 {rr / 'future.md'}",
        ]
    )
    assert (rr / "rrr-status.yaml").read_text(encoding="utf-8") == (
        "track: '0.1'\nphase: discovery\nsummary: x\n"
    )
    assert (rr / "future.md").read_text(encoding="utf-8") == "# Future\n"
    assert not (docs / "rrr-status.yaml").exists()
    assert not (docs / "future.md").exists()


def test_migrate_phase_first_second_call_is_idempotent(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    _phase_first_docs(docs)
    _write(docs / "future.md", "# Future\n")
    assert migrate_docs_layout(docs)[0] == "fixed"
    after_first = _snapshot(docs)

    status, message = migrate_docs_layout(docs)

    assert (status, message) == ("ok", "already migrated")
    assert _snapshot(docs) == after_first


def test_migrate_parking_leftovers_only_reports_fixed(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    _write(docs / "rr" / "rrr-status.yaml", "track: '0.1'\n")
    _write(docs / "future.md", "# Future\n")

    status, message = migrate_docs_layout(docs)

    assert status == "fixed"
    assert message == (f"moved {docs / 'future.md'} \u2192 {docs / 'rr' / 'future.md'}")
    assert (docs / "rr" / "future.md").read_text(encoding="utf-8") == "# Future\n"
    assert not (docs / "future.md").exists()
    assert (docs / "rr" / "rrr-status.yaml").read_text(encoding="utf-8") == (
        "track: '0.1'\n"
    )


def test_migrate_parking_collision_preserves_both_files(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    _write(docs / "rr" / "rrr-status.yaml", "track: '0.1'\n")
    _write(docs / "rr" / "future.md", "# curated future\n")
    _write(docs / "future.md", "# stray future\n")

    status, message = migrate_docs_layout(docs)

    assert (status, message) == ("ok", "already migrated")
    assert (docs / "rr" / "future.md").read_text(encoding="utf-8") == (
        "# curated future\n"
    )
    assert (docs / "future.md").read_text(encoding="utf-8") == "# stray future\n"


def test_migrate_targets_without_moves_report_ok(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    (docs / "discovery").mkdir(parents=True)

    status, message = migrate_docs_layout(docs)

    assert (status, message) == ("ok", "already migrated")
    assert not (docs / "discovery").exists()
    assert _snapshot(docs) == {
        "rr": None,
        "rr/0.1": None,
        "rr/0.1/discovery": None,
    }


def test_migrate_empty_docs_dir_reports_nothing_to_migrate(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()

    assert migrate_docs_layout(docs) == ("ok", "nothing to migrate")


def test_migrate_phase_first_track_subdirs(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    discovery = docs / "discovery"
    nxt = discovery / "0.2"
    nxt.mkdir(parents=True)
    (nxt / "executive-summary.md").write_text("# ES next\n", encoding="utf-8")
    (discovery / "brd.md").write_text("# BRD\n", encoding="utf-8")
    (docs / "rrr-status.yaml").write_text(
        "track: '0.1'\nnext: '0.2'\n", encoding="utf-8"
    )
    status, _ = migrate_docs_layout(docs)
    assert status == "fixed"
    assert (docs / "rr" / "0.2" / "discovery" / "executive-summary.md").is_file()
    assert (docs / "rr" / "0.1" / "discovery" / "brd.md").is_file()
    assert not (docs / "discovery").exists()


def test_migrate_legacy_plans(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    plans = docs / "plans"
    plans.mkdir(parents=True)
    (plans / "executive-summary.md").write_text("# ES\n", encoding="utf-8")
    (plans / "prd.md").write_text("# PRD\n", encoding="utf-8")
    (plans / "architecture.md").write_text("# Arch\n", encoding="utf-8")
    (plans / "deltas").mkdir()
    (plans / "deltas" / "PRD-1.md").write_text("# Delta\n", encoding="utf-8")
    (plans / "status.yaml").write_text("track: '0.1'\nlevels: {}\n", encoding="utf-8")
    status, _ = migrate_docs_layout(docs)
    assert status == "fixed"
    disc = docs / "rr" / "0.1" / "discovery"
    plan = docs / "rr" / "0.1" / "plan"
    assert (disc / "executive-summary.md").is_file()
    assert (plan / "prd.md").is_file()
    assert (plan / "architecture.md").is_file()
    assert (plan / "deltas" / "PRD-1.md").is_file()
    assert (disc / "status.yaml").is_file()
    assert not plans.exists()


def test_find_rrr_status_prefers_rr(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    legacy = docs / "rrr-status.yaml"
    legacy.write_text("track: '0.1'\n", encoding="utf-8")
    assert vp.find_rrr_status_path(docs) == legacy
    rr = docs / "rr"
    rr.mkdir()
    modern = rr / "rrr-status.yaml"
    modern.write_text("track: '0.2'\n", encoding="utf-8")
    assert vp.find_rrr_status_path(docs) == modern
    assert vp.current_track(docs) == "0.2"


def test_track_phase_helpers(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    assert vp.rr_root(docs) == docs / "rr"
    assert vp.tasks_dir(docs) == docs / "rr" / "tasks"
    assert vp.rrr_status_path(docs) == docs / "rr" / "rrr-status.yaml"
    assert (
        vp.track_phase_dir(docs, "0.1", "discovery")
        == docs / "rr" / "0.1" / "discovery"
    )


# --- _track_from_status_file / resolve_migrate_track -------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("track: [unclosed\n", None),
        ("- track\n- '0.1'\n", None),
        ("track: '   '\n", None),
        ("track:\n", None),
        ("phase: discovery\n", None),
        ("track: ' 0.3 '\n", "0.3"),
        ("track: 0.4\n", "0.4"),
    ],
)
def test_track_from_status_file_values(
    tmp_path: Path, raw: str, expected: str | None
) -> None:
    path = _write(tmp_path / "status.yaml", raw)
    assert lm._track_from_status_file(path) == expected


def test_track_from_status_file_missing_file_is_none(tmp_path: Path) -> None:
    assert lm._track_from_status_file(tmp_path / "absent.yaml") is None


def test_resolve_migrate_track_skips_blank_track_and_falls_back(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    _write(docs / "rrr-status.yaml", "track: ''\n")
    _write(docs / "discovery" / "status.yaml", "track: '0.7'\n")
    assert lm.resolve_migrate_track(docs) == "0.7"


def test_resolve_migrate_track_defaults_to_first_track(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    assert lm.resolve_migrate_track(docs) == "0.1"


# --- _is_migrated -------------------------------------------------------------


def test_is_migrated_false_without_rr_dir(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    assert lm._is_migrated(docs) is False


def test_is_migrated_true_for_versioned_phase_dir_without_rrr_status(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    (docs / "rr" / "0.1" / "discovery").mkdir(parents=True)
    assert not (docs / "rr" / "rrr-status.yaml").exists()
    assert lm._is_migrated(docs) is True


def test_is_migrated_false_when_rr_has_no_status_and_no_valid_phase_dir(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    (docs / "rr" / "0.1").mkdir(parents=True)  # track dir, no phase dir
    (docs / "rr" / "notes" / "discovery").mkdir(parents=True)  # not a track name
    _write(docs / "rr" / "0.2", "file named like a track")
    assert lm._is_migrated(docs) is False


# --- _move_path ---------------------------------------------------------------


def test_move_path_missing_source_is_noop(tmp_path: Path) -> None:
    moves: list[str] = []
    dest = tmp_path / "out" / "deep" / "file.md"
    lm._move_path(tmp_path / "absent.md", dest, moves)
    assert moves == []
    assert not (tmp_path / "out").exists()


def test_move_path_moves_file_and_records_it(tmp_path: Path) -> None:
    moves: list[str] = []
    src = _write(tmp_path / "src.md", "payload\n")
    dest = tmp_path / "out" / "dest.md"
    lm._move_path(src, dest, moves)
    assert moves == [f"moved {src} → {dest}"]
    assert dest.read_text(encoding="utf-8") == "payload\n"
    assert not src.exists()


def test_move_path_merges_directories_recursively(tmp_path: Path) -> None:
    moves: list[str] = []
    src = tmp_path / "src"
    dest = tmp_path / "dest"
    _write(src / "a.md", "A\n")
    _write(src / "sub" / "b.md", "B\n")
    _write(dest / "existing.md", "E\n")
    _write(dest / "sub" / "c.md", "C\n")

    lm._move_path(src, dest, moves)

    assert _snapshot(dest) == {
        "a.md": "A\n",
        "existing.md": "E\n",
        "sub": None,
        "sub/b.md": "B\n",
        "sub/c.md": "C\n",
    }
    assert sorted(moves) == sorted(
        [
            f"moved {src / 'a.md'} → {dest / 'a.md'}",
            f"moved {src / 'sub' / 'b.md'} → {dest / 'sub' / 'b.md'}",
        ]
    )
    assert not src.exists()


def test_move_path_file_collision_does_not_clobber_user_content(
    tmp_path: Path,
) -> None:
    moves: list[str] = []
    src = _write(tmp_path / "src" / "note.md", "incoming\n")
    dest = _write(tmp_path / "dest" / "note.md", "user content\n")

    lm._move_path(src, dest, moves)

    assert moves == []
    assert dest.read_text(encoding="utf-8") == "user content\n"
    assert src.read_text(encoding="utf-8") == "incoming\n"


def test_move_path_merge_keeps_colliding_file_and_source_dir(tmp_path: Path) -> None:
    moves: list[str] = []
    src = tmp_path / "src"
    dest = tmp_path / "dest"
    _write(src / "keep.md", "incoming keep\n")
    _write(src / "new.md", "incoming new\n")
    _write(dest / "keep.md", "user keep\n")

    lm._move_path(src, dest, moves)

    assert (dest / "keep.md").read_text(encoding="utf-8") == "user keep\n"
    assert (dest / "new.md").read_text(encoding="utf-8") == "incoming new\n"
    assert (src / "keep.md").read_text(encoding="utf-8") == "incoming keep\n"
    assert not (src / "new.md").exists()
    assert moves == [f"moved {src / 'new.md'} → {dest / 'new.md'}"]


@pytest.mark.parametrize("src_is_dir", [True, False])
def test_move_path_type_mismatch_leaves_both_untouched(
    tmp_path: Path, src_is_dir: bool
) -> None:
    moves: list[str] = []
    if src_is_dir:
        src = _write(tmp_path / "src" / "inner.md", "inner\n").parent
        dest = _write(tmp_path / "dest", "dest is a file\n")
    else:
        src = _write(tmp_path / "src.md", "src is a file\n")
        dest = _write(tmp_path / "dest" / "inner.md", "inner\n").parent
    before = _snapshot(tmp_path)

    lm._move_path(src, dest, moves)

    assert moves == []
    assert _snapshot(tmp_path) == before


# --- destination routing helpers ---------------------------------------------


def _dests(docs: Path) -> tuple[Path, Path]:
    return (
        lm.track_phase_dir(docs, "0.1", "discovery"),
        lm.track_phase_dir(docs, "0.1", "plan"),
    )


@pytest.mark.parametrize(
    ("stem", "extras", "expected"),
    [
        ("prd", frozenset(), "plan"),
        ("brd", frozenset(), "discovery"),
        ("mrd", frozenset(), "discovery"),
        ("exec-summary", frozenset(), "discovery"),
        ("whatever", frozenset(), "discovery"),
        ("architecture", frozenset(), "discovery"),
        ("architecture", frozenset({"architecture"}), "plan"),
    ],
)
def test_plan_or_discovery_dest(
    tmp_path: Path, stem: str, extras: frozenset[str], expected: str
) -> None:
    discovery, plan = _dests(tmp_path / "docs")
    got = lm._plan_or_discovery_dest(stem, discovery, plan, plan_extras=extras)
    assert got == {"plan": plan, "discovery": discovery}[expected]


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("prd.challenge.report.md", "plan"),
        ("architecture.challenge.report.md", "plan"),
        ("constitution.challenge.report.md", "plan"),
        ("mrd.challenge.report.md", "discovery"),
        ("exec-summary.challenge.report.md", "discovery"),
        ("odd.challenge.report.md", "discovery"),
        ("prd.notes.yaml", "plan"),
        ("brd.notes.yaml", "discovery"),
        ("prd.md", None),
        ("report.challenge.md", None),
    ],
)
def test_dest_for_named_sidecar(
    tmp_path: Path, name: str, expected: str | None
) -> None:
    discovery, plan = _dests(tmp_path / "docs")
    got = lm._dest_for_named_sidecar(name, discovery, plan)
    want = (
        None if expected is None else {"plan": plan, "discovery": discovery}[expected]
    )
    assert got == (None if want is None else want / name)


@pytest.mark.parametrize(
    ("has_discovery", "has_plan", "expected"),
    [
        (True, False, "discovery"),
        (True, True, "discovery"),
        (False, False, "discovery"),
        (False, True, "plan"),
    ],
)
@pytest.mark.parametrize(
    "name",
    [
        "items.json",
        "session-state.json",
        "decision-ledger.yaml",
        "business-case.yaml",
        "status.yaml",
        "raw-history",
    ],
)
def test_dest_for_shared_flat_routes_by_which_docs_exist(
    tmp_path: Path, name: str, has_discovery: bool, has_plan: bool, expected: str
) -> None:
    discovery, plan = _dests(tmp_path / "docs")
    got = lm._dest_for_shared_flat(
        name,
        discovery_dest=discovery,
        plan_dest=plan,
        has_discovery_doc=has_discovery,
        has_plan_doc=has_plan,
    )
    assert got == {"plan": plan, "discovery": discovery}[expected] / name


def test_dest_for_shared_flat_unknown_name_is_none(tmp_path: Path) -> None:
    discovery, plan = _dests(tmp_path / "docs")
    assert (
        lm._dest_for_shared_flat(
            "other.json",
            discovery_dest=discovery,
            plan_dest=plan,
            has_discovery_doc=True,
            has_plan_doc=True,
        )
        is None
    )


def _legacy_child_dest(docs: Path, child: Path, *, has_d: bool, has_p: bool) -> Path:
    discovery, plan = _dests(docs)
    return lm._dest_for_legacy_flat_child(
        child,
        docs=docs,
        discovery_dest=discovery,
        plan_dest=plan,
        has_discovery_doc=has_d,
        has_plan_doc=has_p,
    )


@pytest.mark.parametrize("name", ["rrr-status.yaml", "agent.plan.md", "future.md"])
def test_legacy_flat_child_parking_name_goes_to_rr_root(
    tmp_path: Path, name: str
) -> None:
    docs = tmp_path / "docs"
    child = _write(docs / "plans" / name, "x\n")
    got = _legacy_child_dest(docs, child, has_d=True, has_p=True)
    assert got == docs / "rr" / name


def test_legacy_flat_child_track_dir_goes_to_versioned_discovery(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    child = docs / "plans" / "0.2"
    child.mkdir(parents=True)
    got = _legacy_child_dest(docs, child, has_d=False, has_p=False)
    assert got == docs / "rr" / "0.2" / "discovery"


@pytest.mark.parametrize(
    "name", ["architecture.md", "constitution.md", "architecture.v2.md"]
)
def test_legacy_flat_child_standing_plan_docs_go_to_plan(
    tmp_path: Path, name: str
) -> None:
    docs = tmp_path / "docs"
    child = _write(docs / "plans" / name, "x\n")
    _, plan = _dests(docs)
    assert _legacy_child_dest(docs, child, has_d=True, has_p=False) == plan / name


def test_legacy_flat_child_deltas_dir_goes_to_plan(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    child = docs / "plans" / "deltas"
    child.mkdir(parents=True)
    _, plan = _dests(docs)
    assert _legacy_child_dest(docs, child, has_d=True, has_p=False) == plan / "deltas"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("prd.challenge.report.md", "plan"),
        ("mrd.notes.yaml", "discovery"),
        ("prd.md", "plan"),
        ("prd.yaml", "plan"),
        ("mrd.md", "discovery"),
        ("brd.yaml", "discovery"),
        ("executive-summary.md", "discovery"),
        ("exec-summary.md", "discovery"),
        ("random-notes.txt", "discovery"),
    ],
)
def test_legacy_flat_child_sidecar_stem_and_default_routing(
    tmp_path: Path, name: str, expected: str
) -> None:
    docs = tmp_path / "docs"
    child = _write(docs / "plans" / name, "x\n")
    discovery, plan = _dests(docs)
    want = {"plan": plan, "discovery": discovery}[expected]
    assert _legacy_child_dest(docs, child, has_d=False, has_p=False) == want / name


def test_legacy_flat_child_shared_file_follows_doc_flags(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    child = _write(docs / "plans" / "items.json", "{}\n")
    discovery, plan = _dests(docs)
    assert _legacy_child_dest(docs, child, has_d=False, has_p=True) == (
        plan / "items.json"
    )
    assert _legacy_child_dest(docs, child, has_d=True, has_p=True) == (
        discovery / "items.json"
    )


def test_legacy_flat_child_unknown_directory_defaults_to_discovery(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    child = docs / "plans" / "misc"
    child.mkdir(parents=True)
    discovery, _ = _dests(docs)
    assert _legacy_child_dest(docs, child, has_d=False, has_p=True) == (
        discovery / "misc"
    )


# --- _migrate_legacy_flat / _migrate_flat_or_parking ---------------------------


def test_migrate_legacy_flat_nested_track_dir_is_recorded_as_target(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    flat = docs / "plans"
    _write(flat / "0.2" / "executive-summary.md", "# ES next\n")
    _write(flat / "executive-summary.md", "# ES\n")
    _write(flat / "prd.md", "# PRD\n")
    moves: list[str] = []

    targets = lm._migrate_legacy_flat(docs, flat, "0.1", moves)

    rr = docs / "rr"
    assert targets == [
        rr / "0.2" / "discovery",
        rr / "0.1" / "discovery",
        rr / "0.1" / "plan",
    ]
    assert (rr / "0.2" / "discovery" / "executive-summary.md").read_text(
        encoding="utf-8"
    ) == "# ES next\n"
    assert (rr / "0.1" / "discovery" / "executive-summary.md").read_text(
        encoding="utf-8"
    ) == "# ES\n"
    assert (rr / "0.1" / "plan" / "prd.md").read_text(encoding="utf-8") == "# PRD\n"
    assert len(moves) == 3
    assert not flat.exists()


def test_migrate_legacy_flat_omits_empty_plan_dir_for_discovery_only_input(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    flat = docs / "plans"
    _write(flat / "executive-summary.md", "# ES\n")

    targets = lm._migrate_legacy_flat(docs, flat, "0.1", [])

    assert targets == [docs / "rr" / "0.1" / "discovery"]


def test_migrate_flat_or_parking_already_migrated_early_exit(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    _write(docs / "rr" / "rrr-status.yaml", "track: '0.1'\n")
    moves: list[str] = []

    assert lm._migrate_flat_or_parking(docs, "0.1", moves) == (
        [],
        ("ok", "already migrated"),
    )
    assert moves == []


def test_migrate_flat_or_parking_nothing_to_migrate_early_exit(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    (docs / "rr").mkdir(parents=True)
    moves: list[str] = []

    assert lm._migrate_flat_or_parking(docs, "0.1", moves) == (
        [],
        ("ok", "nothing to migrate"),
    )
    assert moves == []


def test_migrate_flat_or_parking_parking_moves_continue_without_early_exit(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    _write(docs / "future.md", "# Future\n")
    moves: list[str] = []

    assert lm._migrate_flat_or_parking(docs, "0.1", moves) == ([], None)
    assert moves == [f"moved {docs / 'future.md'} → {docs / 'rr' / 'future.md'}"]
    assert (docs / "rr" / "future.md").read_text(encoding="utf-8") == "# Future\n"


def test_migrate_flat_or_parking_flat_dir_returns_targets_and_moves_parking(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    _write(docs / "plans" / "mrd.md", "# MRD\n")
    _write(docs / "future.md", "# Future\n")
    moves: list[str] = []

    targets, early = lm._migrate_flat_or_parking(docs, "0.1", moves)

    assert early is None
    assert targets == [docs / "rr" / "0.1" / "discovery"]
    assert (docs / "rr" / "future.md").read_text(encoding="utf-8") == "# Future\n"
    assert (docs / "rr" / "0.1" / "discovery" / "mrd.md").read_text(
        encoding="utf-8"
    ) == "# MRD\n"
