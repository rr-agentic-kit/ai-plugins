"""Layout migration: every older docs layout to business/requirements/solution.

Scenario tests go through ``_migrate``, which asserts the contract that matters
most on every run: no file content disappears and ``tasks/`` is untouched.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import pytest
import validate_planning_script as vp
from validate_planning_script import layout_migrate as lm
from validate_planning_script import layout_routes as routes
from validate_planning_script import layout_scan as scan
from validate_planning_script.layout_migrate import MigrationResult

SLICE = "track: '{track}'\nslice_id: {slice_id}\nwhy: x\n"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _tree(root: Path, files: dict[str, str]) -> Path:
    """Write ``files`` under ``root/docs`` and return the docs dir."""
    docs = root.resolve() / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        _write(docs / name, text)
    return docs


def _snapshot(root: Path) -> dict[str, bytes | str | None]:
    """Relative path -> bytes, symlink target, or None for a directory."""
    found: dict[str, bytes | str | None] = {}
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            found[name] = f"-> {os.readlink(path)}"
        else:
            found[name] = path.read_bytes() if path.is_file() else None
    return found


def _files(docs: Path) -> dict[str, str]:
    return {
        name: value.decode()
        for name, value in _snapshot(docs).items()
        if isinstance(value, bytes)
    }


def _contents(docs: Path) -> Counter[bytes | str]:
    """Multiset of file contents; session-state is compared without pointers."""
    found: Counter[bytes | str] = Counter()
    for name, value in _snapshot(docs).items():
        if value is None:
            continue
        if name.endswith("session-state.json") and isinstance(value, bytes):
            value = _without_pointers(value)
        found[value] += 1
    return found


def _without_pointers(raw: bytes) -> bytes:
    try:
        data = json.loads(raw)
    except ValueError:
        return raw
    if not isinstance(data, dict):
        return raw
    data.get("metadata", {}).pop("output_dir", None)
    for rows in data.get("note_sessions", {}).values():
        for row in rows:
            row.pop("sidecar", None)
    return json.dumps(data, sort_keys=True).encode()


def _migrate(docs: Path) -> MigrationResult:
    """Migrate; nothing may be lost and the result must be what was planned."""
    before = _contents(docs)
    plan = lm.plan_migration(docs)
    tasks_before = _snapshot(docs / "rr" / "tasks")
    result = lm.migrate_layout(docs)
    assert _contents(docs) == before
    assert _snapshot(docs / "rr" / "tasks") == tasks_before
    if not result.interrupted:
        assert (result.moves, result.conflicts) == (plan.moves, plan.conflicts)
    return result


def _assert_settled(docs: Path) -> None:
    """A second run reports ``already migrated`` and changes no byte."""
    after_first = _snapshot(docs)
    result = _migrate(docs)
    assert (result.status, result.message) == ("ok", "already migrated")
    assert _snapshot(docs) == after_first


def _assert_stable_conflicts(docs: Path, first: MigrationResult) -> None:
    after_first = _snapshot(docs)
    second = _migrate(docs)
    assert second.status == "failed"
    assert second.moves == ()
    assert {c.src for c in second.conflicts} == {c.src for c in first.conflicts}
    assert _snapshot(docs) == after_first


def _conflicts(docs: Path, result: MigrationResult) -> list[tuple[str, str, str]]:
    return [
        (
            c.src.relative_to(docs).as_posix(),
            c.dest.relative_to(docs).as_posix(),
            c.reason,
        )
        for c in result.conflicts
    ]


# One track in the layout rrraw 1.0.0-rc wrote.
RC_TREE = {
    "GLOSSARY.md": "# Glossary\n",
    "rr/rrr-status.yaml": "track: '0.1'\nphase: plan\n",
    "rr/agent.plan.md": "# tripwire\n",
    "rr/future.md": "# Future\n",
    "rr/tech.md": "# Tech\n",
    "rr/later.md": "# Later\n",
    "rr/tasks/registry.yaml": "next_id: 3\n",
    "rr/tasks/slice-001/0001.md": "kernel: docs/rr/0.1/plan/execute-slice.yaml\n",
    "rr/0.1/discovery/status.yaml": "track: '0.1'\nlevels: {}\n",
    "rr/0.1/discovery/session-state.json": '{"metadata": {"action": "discover"}}\n',
    "rr/0.1/discovery/items.json": '{"items": []}\n',
    "rr/0.1/discovery/decision-ledger.yaml": "rationales: {}\n",
    "rr/0.1/discovery/brd.notes.yaml": "doc_type: brd\n",
    "rr/0.1/discovery/brd.challenge.report.md": "# Challenge: brd\n",
    "rr/0.1/discovery/raw-history/2026-08-15T185203Z.yaml": "turns: [1]\n",
    "rr/0.1/discovery/executive-summary.md": "# ES\n",
    "rr/0.1/discovery/mrd.md": "# MRD\n",
    "rr/0.1/discovery/brd.md": "# BRD\n",
    "rr/0.1/discovery/business-case.yaml": "vision: v\n",
    "rr/0.1/discovery/assumptions.md": "# Assumptions\n",
    "rr/0.1/discovery/my own notes.txt": "mine\n",
    "rr/0.1/plan/status.yaml": "track: '0.1'\nlevels: {prd: {}}\n",
    "rr/0.1/plan/session-state.json": '{"metadata": {"action": "plan"}}\n',
    "rr/0.1/plan/items.json": '{"items": [2]}\n',
    "rr/0.1/plan/decision-ledger.yaml": "rationales: {r-001: {}}\n",
    "rr/0.1/plan/prd.notes.yaml": "doc_type: prd\n",
    "rr/0.1/plan/raw-history/2026-09-01T000000Z.yaml": "turns: [2]\n",
    "rr/0.1/plan/prd.md": "# PRD\n",
    "rr/0.1/plan/prd.challenge.report.md": "# Challenge: prd\n",
    "rr/0.1/plan/research-report.md": "# Research\n",
    "rr/0.1/plan/constitution.md": "# Constitution\n",
    "rr/0.1/plan/constitution.challenge.report.md": "# Challenge: constitution\n",
    "rr/0.1/plan/constitution/storage.md": "# Shard\n",
    "rr/0.1/plan/architecture.md": "# Architecture\n",
    "rr/0.1/plan/architecture.v2.md": "# Architecture v2\n",
    "rr/0.1/plan/architecture.notes.yaml": "doc_type: architecture\n",
    "rr/0.1/plan/adrs/ADR-1.md": "# ADR 1\n",
    "rr/0.1/plan/deltas/PRD-3.md": "# Delta\n",
    "rr/0.1/plan/execute-slice.yaml": SLICE.format(track="0.1", slice_id="slice-001"),
}
RC_MOVES = {
    "GLOSSARY.md": "GLOSSARY.md",
    "rr/rrr-status.yaml": "rr/status.yaml",
    "rr/agent.plan.md": "rr/agent.plan.md",
    "rr/future.md": "rr/inbox/future.md",
    "rr/tech.md": "rr/inbox/tech.md",
    "rr/later.md": "rr/inbox/later.md",
    "rr/tasks/registry.yaml": "rr/tasks/registry.yaml",
    "rr/tasks/slice-001/0001.md": "rr/tasks/slice-001/0001.md",
    "rr/0.1/discovery/status.yaml": "rr/0.1/business/_state/status.yaml",
    "rr/0.1/discovery/session-state.json": "rr/0.1/business/_state/session-state.json",
    "rr/0.1/discovery/items.json": "rr/0.1/business/_state/items.json",
    "rr/0.1/discovery/decision-ledger.yaml": (
        "rr/0.1/business/_state/decision-ledger.yaml"
    ),
    "rr/0.1/discovery/brd.notes.yaml": "rr/0.1/business/_state/brd.notes.yaml",
    "rr/0.1/discovery/brd.challenge.report.md": (
        "rr/0.1/business/_state/brd.challenge.report.md"
    ),
    "rr/0.1/discovery/raw-history/2026-08-15T185203Z.yaml": (
        "rr/0.1/business/_state/raw-history/2026-08-15T185203Z.yaml"
    ),
    "rr/0.1/discovery/executive-summary.md": "rr/0.1/business/executive-summary.md",
    "rr/0.1/discovery/mrd.md": "rr/0.1/business/mrd.md",
    "rr/0.1/discovery/brd.md": "rr/0.1/business/brd.md",
    "rr/0.1/discovery/business-case.yaml": "rr/0.1/business/business-case.yaml",
    "rr/0.1/discovery/assumptions.md": "rr/0.1/business/assumptions.md",
    "rr/0.1/discovery/my own notes.txt": "rr/0.1/business/my own notes.txt",
    "rr/0.1/plan/status.yaml": "rr/0.1/requirements/_state/status.yaml",
    "rr/0.1/plan/session-state.json": "rr/0.1/requirements/_state/session-state.json",
    "rr/0.1/plan/items.json": "rr/0.1/requirements/_state/items.json",
    "rr/0.1/plan/decision-ledger.yaml": (
        "rr/0.1/requirements/_state/decision-ledger.yaml"
    ),
    "rr/0.1/plan/prd.notes.yaml": "rr/0.1/requirements/_state/prd.notes.yaml",
    "rr/0.1/plan/raw-history/2026-09-01T000000Z.yaml": (
        "rr/0.1/requirements/_state/raw-history/2026-09-01T000000Z.yaml"
    ),
    "rr/0.1/plan/prd.md": "rr/0.1/requirements/prd.md",
    "rr/0.1/plan/prd.challenge.report.md": (
        "rr/0.1/requirements/_state/prd.challenge.report.md"
    ),
    "rr/0.1/plan/research-report.md": "rr/0.1/requirements/research-report.md",
    "rr/0.1/plan/constitution.md": "rr/0.1/solution/constitution.md",
    "rr/0.1/plan/constitution.challenge.report.md": (
        "rr/0.1/solution/_state/constitution.challenge.report.md"
    ),
    "rr/0.1/plan/constitution/storage.md": "rr/0.1/solution/constitution/storage.md",
    "rr/0.1/plan/architecture.md": "rr/0.1/solution/architecture.md",
    "rr/0.1/plan/architecture.v2.md": "rr/0.1/solution/architecture.v2.md",
    "rr/0.1/plan/architecture.notes.yaml": (
        "rr/0.1/solution/_state/architecture.notes.yaml"
    ),
    "rr/0.1/plan/adrs/ADR-1.md": "rr/0.1/solution/adrs/ADR-1.md",
    "rr/0.1/plan/deltas/PRD-3.md": "rr/0.1/solution/deltas/PRD-3.md",
    "rr/0.1/plan/execute-slice.yaml": "rr/slices/slice-001/slice.yaml",
}


# --- the happy path -----------------------------------------------------------


def test_track_phase_layout_moves_to_area_layout(tmp_path: Path) -> None:
    docs = _tree(tmp_path, RC_TREE)

    result = _migrate(docs)

    assert result.status == "fixed"
    assert result.conflicts == ()
    assert _files(docs) == {RC_MOVES[name]: text for name, text in RC_TREE.items()}
    assert not (docs / "rr" / "0.1" / "discovery").exists()
    assert not (docs / "rr" / "0.1" / "plan").exists()


def test_second_run_reports_already_migrated(tmp_path: Path) -> None:
    docs = _tree(tmp_path, RC_TREE)
    _migrate(docs)
    _assert_settled(docs)


def test_message_names_every_move(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/prd.md": "# PRD\n"})
    result = _migrate(docs)
    rr = docs / "rr" / "0.1"
    assert result.message == (
        f"moved {rr / 'plan' / 'prd.md'} → {rr / 'requirements' / 'prd.md'}"
    )


def test_tasks_stay_untouched_and_never_appear_in_the_plan(tmp_path: Path) -> None:
    docs = _tree(tmp_path, RC_TREE)
    tasks = docs / "rr" / "tasks"
    _write(tasks / "slice-001" / "plan" / "prd.md", "looks legacy, is not\n")
    before = _snapshot(tasks)

    plan = lm.plan_migration(docs)
    _migrate(docs)

    assert _snapshot(tasks) == before
    assert not any(move.src.is_relative_to(tasks) for move in plan.moves)


@pytest.mark.parametrize("legacy", ["plans", "planning"])
def test_flat_layout_goes_straight_to_areas(tmp_path: Path, legacy: str) -> None:
    docs = _tree(
        tmp_path,
        {
            f"{legacy}/executive-summary.md": "# ES\n",
            f"{legacy}/prd.md": "# PRD\n",
            f"{legacy}/architecture.md": "# Arch\n",
            f"{legacy}/deltas/PRD-1.md": "# Delta\n",
            f"{legacy}/status.yaml": "track: '0.3'\nlevels: {}\n",
            f"{legacy}/future.md": "# Future\n",
            f"{legacy}/0.4/mrd.md": "# MRD next\n",
            f"{legacy}/0.4/prd.md": "# PRD next\n",
        },
    )

    assert _migrate(docs).status == "fixed"

    assert _files(docs) == {
        "rr/0.3/business/executive-summary.md": "# ES\n",
        "rr/0.3/requirements/prd.md": "# PRD\n",
        "rr/0.3/solution/architecture.md": "# Arch\n",
        "rr/0.3/solution/deltas/PRD-1.md": "# Delta\n",
        "rr/0.3/business/_state/status.yaml": "track: '0.3'\nlevels: {}\n",
        "rr/inbox/future.md": "# Future\n",
        "rr/0.4/business/mrd.md": "# MRD next\n",
        "rr/0.4/requirements/prd.md": "# PRD next\n",
    }
    assert not (docs / legacy).exists()


@pytest.mark.parametrize("legacy", ["plans", "planning"])
def test_flat_dir_files_of_other_tools_never_move(tmp_path: Path, legacy: str) -> None:
    foreign = {
        f"{legacy}/2026-12-23-refactor-login.md": "# someone's plan\n",
        f"{legacy}/prd.txt": "not a cascade doc\n",
        f"{legacy}/drafts/prd.md": "# nested draft\n",
        f"{legacy}/adrs/0001-use-postgres.md": "# someone's ADR\n",
        f"{legacy}/constitution/a.md": "# someone's notes\n",
    }
    docs = _tree(tmp_path, {**foreign, f"{legacy}/prd.md": "# PRD\n"})

    result = _migrate(docs)

    assert result.status == "fixed"
    assert _files(docs) == {**foreign, "rr/0.1/requirements/prd.md": "# PRD\n"}
    _assert_settled(docs)


def test_common_names_in_an_unmarked_flat_dir_stay(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """``architecture.md`` proves nothing: any project may keep one there."""
    files = {
        "plans/architecture.md": "# theirs\n",
        "plans/deltas/a.md": "# theirs\n",
        "plans/later.md": "# theirs\n",
        "plans/meeting.notes.yaml": "theirs: 1\n",
        "plans/1.0/roadmap.md": "# theirs\n",
        "discovery/brd.md": "# BRD\n",
    }
    docs = _tree(tmp_path, files)
    assert _cli(tmp_path, "--migrate-layout", "--dry-run") == 0
    out = capsys.readouterr().out
    assert out.count("\tnot an rrraw file\n") == 5
    assert _cli(tmp_path, "--setup") == 0
    after = _files(docs)
    assert {name for name in files if name in after} == set(files) - {
        "discovery/brd.md"
    }
    assert "rr/0.1/business/brd.md" in after


@pytest.mark.parametrize("legacy", ["plans", "planning"])
def test_common_names_in_a_marked_flat_dir_move(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, legacy: str
) -> None:
    files = {
        f"{legacy}/prd.md": "# PRD\n",
        f"{legacy}/research-report.md": "# R\n",
        f"{legacy}/0.2/architecture.md": "# A\n",
        "rr/rrr-status.yaml": "track: '0.1'\n",
    }
    for call in range(1, 5):
        docs = _tree(tmp_path / str(call), files)
        with monkeypatch.context() as patch:
            _fail_rename_at(patch, call)
            assert _migrate(docs).interrupted
        assert _migrate(docs).status == "fixed"
        assert _files(docs) == {
            "rr/status.yaml": "track: '0.1'\n",
            "rr/0.1/requirements/prd.md": "# PRD\n",
            "rr/0.1/requirements/research-report.md": "# R\n",
            "rr/0.2/solution/architecture.md": "# A\n",
        }


@pytest.mark.parametrize(
    "extra",
    [
        {"rr/0.1/solution/architecture.md": "# newer\n"},
        {"rr/0.4/business/brd.md": "# 4\n", "rr/0.5/business/brd.md": "# 5\n"},
    ],
)
def test_stuck_common_name_stays_reported(
    tmp_path: Path, extra: dict[str, str]
) -> None:
    """Its marker waits with it, or run two would call it another tool's file."""
    docs = _tree(
        tmp_path,
        {
            "plans/prd.md": "# PRD\n",
            "plans/business-case.yaml": "a: 1\n",
            "plans/architecture.md": "# old\n",
            **extra,
        },
    )
    result = _migrate(docs)
    assert {"plans/architecture.md", "plans/prd.md"} <= {
        src for src, _, _ in _conflicts(docs, result)
    }
    _assert_stable_conflicts(docs, result)
    (docs / "plans/architecture.md").unlink()
    if "rr/0.4/business/brd.md" not in extra:
        assert _migrate(docs).status == "fixed"
        assert (docs / "rr/0.1/requirements/prd.md").is_file()
        _assert_settled(docs)


def test_same_inbox_file_in_two_places_is_never_settled_by_a_rerun(
    tmp_path: Path,
) -> None:
    docs = _tree(
        tmp_path,
        {"plans/prd.md": "p\n", "plans/later.md": "a\n", "later.md": "b\n"},
    )
    _assert_stable_conflicts(docs, _migrate(docs))


def test_stuck_os_litter_does_not_hold_the_marker(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "plans/prd.md": "# PRD\n",
            "plans/deltas/f.md": "# F\n",
            "plans/deltas/.DS_Store": "x\n",
            "plan/constitution.md": "# C\n",
            "plan/deltas/.DS_Store": "y\n",
        },
    )
    assert _migrate(docs).status == "fixed"
    assert (docs / "rr/0.1/requirements/prd.md").is_file()


def test_version_dir_with_only_os_litter_is_no_track(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"plans/1.0/.DS_Store": "x\n"})
    assert _cli(tmp_path, "--setup") == 0
    assert vp.current_track(docs) == "0.1"


def test_setup_mints_no_status_beside_a_held_one(tmp_path: Path) -> None:
    """The minted file would count as evidence for another owner of the held one."""
    docs = _tree(
        tmp_path,
        {
            "plans/status.yaml": "track: '0.1'\n",
            "plans/later.md": "old\n",
            "rr/inbox/later.md": "new\n",
        },
    )
    for _ in range(2):
        assert _cli(tmp_path, "--setup") == 1
        assert not list(docs.glob("rr/0.1/*/_state/status.yaml"))
    (docs / "plans/later.md").unlink()
    assert _cli(tmp_path, "--setup") == 0
    assert not (docs / "plans").exists()


def test_setup_archives_frd_in_a_custom_docs_dir_without_git(tmp_path: Path) -> None:
    docs = tmp_path / "documentation"
    area = docs / "rr/0.1/requirements"
    _write(area / "frd.md", "spec\n")
    _write(area / "prd.md", "# PRD\n")
    assert _cli(tmp_path, "--setup", "--docs-root", str(docs)) == 0
    assert "spec" in (docs / "rr/inbox/tech.md").read_text(encoding="utf-8")


def test_sync_agent_config_finds_the_project_without_git(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"rr/status.yaml": "track: '0.1'\n"})
    area = docs / "rr/0.1/requirements"
    area.mkdir(parents=True)
    vp.main([str(area), "--sync-agent-config"])
    assert (docs / "rr/agent.plan.md").is_file()


def test_old_tripwire_does_not_mark_a_flat_dir(tmp_path: Path) -> None:
    files = {"plans/agent.plan.md": "old\n", "plans/architecture.md": "# theirs\n"}
    docs = _tree(tmp_path, {**files, "rr/agent.plan.md": "new\n"})
    assert _cli(tmp_path, "--setup") == 0
    assert files.items() <= _files(docs).items()


@pytest.mark.parametrize("foreign", [".DS_Store", "roadmap.md"])
def test_flat_fork_with_foreign_files_survives_an_interruption(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, foreign: str
) -> None:
    files = {
        "plans/0.2/brd.md": "# next\n",
        f"plans/0.2/{foreign}": "x\n",
        "plans/prd.md": "# PRD\n",
        "rr/0.1/business/brd.md": "# BRD\n",
    }
    for call in (1, 2):
        docs = _tree(tmp_path / str(call), files)
        with monkeypatch.context() as patch:
            _fail_rename_at(patch, call)
            assert _migrate(docs).interrupted
        assert _migrate(docs).status == "fixed"
        assert (docs / "rr/0.1/requirements/prd.md").is_file()
        assert (docs / "rr/0.2/business/brd.md").is_file()


def test_generated_tripwire_copy_is_left_and_does_not_block(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = _tree(tmp_path, {"agent.plan.md": "old\n", "rr/agent.plan.md": "newer\n"})
    assert _cli(tmp_path, "--migrate-layout", "--dry-run") == 0
    assert "generated file, docs/rr/ already has one" in capsys.readouterr().out
    assert _cli(tmp_path, "--setup") == 0
    assert _files(docs)["agent.plan.md"] == "old\n"


def test_symlinked_state_file_in_a_flat_dir_is_a_conflict(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"plans/items.json": "{}\n"})
    target = _write(tmp_path / "shared.yaml", "track: '0.1'\n")
    (docs / "plans/status.yaml").symlink_to(target)
    result = _migrate(docs)
    assert "plans/status.yaml" in {src for src, _, _ in _conflicts(docs, result)}


def test_area_status_leaves_after_the_docs_it_gives_a_track(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {
        "plan/status.yaml": "track: '0.2'\n",
        "plan/prd.md": "# PRD\n",
        "rr/0.1/business/brd.md": "# BRD\n",
    }
    for call in (1, 2):
        docs = _tree(tmp_path / str(call), files)
        with monkeypatch.context() as patch:
            _fail_rename_at(patch, call)
            assert _migrate(docs).interrupted
        assert _migrate(docs).status == "fixed"
        assert (docs / "rr/0.2/requirements/prd.md").is_file()


ALIAS_BOMB = "a: &a [x, x, x, x, x, x, x, x, x, x]\n" + "".join(
    f"{name}: &{name} [{', '.join([f'*{prev}'] * 10)}]\n"
    for prev, name in zip("abcdefghi", "bcdefghij", strict=True)
)


@pytest.mark.parametrize("key", ["track", "slice_id"])
def test_yaml_alias_bomb_is_never_expanded(tmp_path: Path, key: str) -> None:
    fields = {"track": "'0.1'", "slice_id": "s-1", key: "*j"}
    text = ALIAS_BOMB + "".join(f"{k}: {v}\n" for k, v in fields.items())
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/plan/execute-slice.yaml": text,
            "rr/0.1/requirements/prd.md": "# PRD\n",
            "rr/slices/s-1/slice.yaml": text,
            "rr/status.yaml": ALIAS_BOMB + "track: *j\n",
        },
    )
    [conflict] = _conflicts(docs, _migrate(docs))
    assert len(conflict[2]) < 300
    issues = vp.check_execute_slice(docs / "rr/0.1/requirements")
    assert issues
    assert vp.current_track(docs) == "0.1"


@pytest.mark.parametrize("pin", ["posture", "horizon", "metrics"])
@pytest.mark.parametrize(
    "value", ["*j", "0x" + "f" * 5000], ids=["alias bomb", "long integer"]
)
def test_odd_slice_pins_give_a_short_message(
    tmp_path: Path, pin: str, value: str
) -> None:
    pins = {"posture": "greenfield", "horizon": "H1", "metrics": "[]", pin: value}
    text = f"{ALIAS_BOMB}track: '0.1'\nslice_id: s-1\npins:\n  delta_paths: []\n"
    text += "".join(f"  {key}: {item}\n" for key, item in pins.items())
    docs = _tree(
        tmp_path,
        {"rr/0.1/requirements/prd.md": "# PRD\n", "rr/slices/s-1/slice.yaml": text},
    )
    issues = vp.check_execute_slice(docs / "rr/0.1/requirements")
    assert [i.item_id for i in issues if i.code == "EXECUTE_SLICE_PINS"] == [
        f"pins.{pin}"
    ]
    assert all(len(i.message) < 300 for i in issues)


@pytest.mark.parametrize("key", ["track", "slice_id"])
def test_unprintable_integer_does_not_crash(tmp_path: Path, key: str) -> None:
    fields = {"track": "'0.1'", "slice_id": "s-1", key: "0x" + "f" * 5000}
    text = "".join(f"{name}: {value}\n" for name, value in fields.items())
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/plan/execute-slice.yaml": text,
            "rr/0.1/requirements/prd.md": "# PRD\n",
            "rr/slices/s-1/slice.yaml": text,
        },
    )
    assert "EXECUTE_SLICE_FIELDS" in {
        i.code for i in vp.check_execute_slice(docs / "rr/0.1/requirements")
    }
    [conflict] = _conflicts(docs, _migrate(docs))
    assert len(conflict[2]) < 300


def test_absurdly_nested_files_do_not_crash(tmp_path: Path) -> None:
    deep = "[" * 100_000
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/plan/execute-slice.yaml": deep,
            "rr/0.1/plan/session-state.json": deep,
        },
    )
    result = lm.migrate_layout(docs)
    assert [src for src, _, _ in _conflicts(docs, result)] == [
        "rr/0.1/plan/execute-slice.yaml"
    ]
    assert (docs / "rr/0.1/requirements/_state/session-state.json").is_file()


@pytest.mark.parametrize(
    ("link", "is_dir"),
    [
        ("rr/inbox/tech.md", False),
        ("rr/inbox", True),
        ("rr/0.1/business", True),
        ("rr/0.1/business/_state", True),
        ("rr/0.1/business/_state/status.yaml", False),
        ("rr/agent.plan.md", False),
        ("rr/status.yaml", False),
    ],
)
@pytest.mark.parametrize("dangling", [True, False])
def test_setup_never_writes_through_a_link_that_leaves_the_repo(
    tmp_path: Path, link: str, is_dir: bool, dangling: bool
) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    docs = _tree(
        repo,
        {
            "rr/0.1/requirements/frd.md": "payload\n",
            "rr/0.1/requirements/prd.md": "# PRD\n",
            **(
                {} if link == "rr/0.1/business" else {"rr/0.1/business/brd.md": "# B\n"}
            ),
        },
    )
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "target"
    if not dangling:
        if is_dir:
            _write(target / "status.yaml", "track: '0.1'\n")
        else:
            _write(target, "track: '0.1'\n")
    (docs / link).parent.mkdir(parents=True, exist_ok=True)
    (docs / link).symlink_to(target, target_is_directory=is_dir)
    before = _snapshot(outside)

    assert _cli(repo, "--setup") == 1

    assert _snapshot(outside) == before
    if link.startswith("rr/inbox"):
        assert (docs / "rr/0.1/requirements/frd.md").read_text() == "payload\n"


def test_setup_reports_every_section_when_a_state_link_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = _tree(tmp_path / "repo", {"rr/0.1/business/brd.md": "# BRD\n"})
    _write(tmp_path / "outside/status.yaml", "levels: {exec-summary: {}}\n")
    (docs / "rr/0.1/business/_state").symlink_to(tmp_path / "outside")
    assert _cli(tmp_path / "repo", "--setup") == 1
    assert "cascade format\tfailed\t" in capsys.readouterr().out


def test_links_inside_the_project_still_work_without_git(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"rr/0.1/requirements/prd.md": "# PRD\n"})
    shared = _write(tmp_path / "shared/status.yaml", "track: '0.1'\n")
    (docs / "rr/status.yaml").symlink_to(shared)
    assert _cli(tmp_path, "--setup") == 0
    assert "claude_config_version" in shared.read_text(encoding="utf-8")


def test_sync_agent_config_refuses_a_summary_outside_the_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    docs = _tree(repo, {"rr/0.1/business/brd.md": "# BRD\n"})
    outside = _write(tmp_path / "outside.yaml", "a: 1  # mine\n")
    (docs / "rr/status.yaml").symlink_to(outside)
    issues = vp.sync_agent_injection(docs, repo, force=True)
    assert [issue.code for issue in issues] == ["PATH_OUTSIDE_ROOT"]
    assert outside.read_text(encoding="utf-8") == "a: 1  # mine\n"


def test_flat_dir_without_rrraw_files_is_not_a_legacy_layout(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"plans/roadmap.md": "# mine\n"})
    before = _snapshot(docs)

    result = _migrate(docs)

    assert (result.status, result.message) == ("ok", "nothing to migrate")
    assert _snapshot(docs) == before


def test_cli_dry_run_lists_files_it_leaves_behind(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = _tree(tmp_path, {"plans/roadmap.md": "# mine\n", "plans/prd.md": "p\n"})

    code = vp.main(["--migrate-layout", "--dry-run", "--repo-root", str(docs.parent)])

    out = capsys.readouterr().out
    assert code == 0
    assert f"left\t{docs / 'plans' / 'roadmap.md'}\tnot an rrraw file" in out
    assert f"would move\t{docs / 'plans' / 'roadmap.md'}" not in out


def test_phase_first_layout_goes_straight_to_areas(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "rrr-status.yaml": "track: '0.1'\nnext: '0.2'\n",
            "later.md": "# Later\n",
            "discovery/brd.md": "# BRD\n",
            "discovery/status.yaml": "track: '0.1'\n",
            "discovery/0.2/executive-summary.md": "# ES next\n",
            "plan/prd.md": "# PRD\n",
            "plan/constitution.md": "# Law\n",
        },
    )

    assert _migrate(docs).status == "fixed"

    assert _files(docs) == {
        "rr/status.yaml": "track: '0.1'\nnext: '0.2'\n",
        "rr/inbox/later.md": "# Later\n",
        "rr/0.1/business/brd.md": "# BRD\n",
        "rr/0.1/business/_state/status.yaml": "track: '0.1'\n",
        "rr/0.2/business/executive-summary.md": "# ES next\n",
        "rr/0.1/requirements/prd.md": "# PRD\n",
        "rr/0.1/solution/constitution.md": "# Law\n",
    }
    _assert_settled(docs)


def test_several_tracks_migrate_into_their_own_dirs(tmp_path: Path) -> None:
    tracks = ("0.1", "0.2", "0.10")
    files = {"rr/rrr-status.yaml": "track: '0.10'\n"}
    for track in tracks:
        files[f"rr/{track}/discovery/brd.md"] = f"# BRD {track}\n"
        files[f"rr/{track}/plan/prd.md"] = f"# PRD {track}\n"
        files[f"rr/{track}/plan/execute-slice.yaml"] = SLICE.format(
            track=track, slice_id=f"s-{track}"
        )
    docs = _tree(tmp_path, files)

    assert _migrate(docs).status == "fixed"

    after = _files(docs)
    for track in tracks:
        assert after[f"rr/{track}/business/brd.md"] == f"# BRD {track}\n"
        assert after[f"rr/{track}/requirements/prd.md"] == f"# PRD {track}\n"
        assert f"slice_id: s-{track}\n" in after[f"rr/slices/s-{track}/slice.yaml"]
    assert len(after) == len(files)


def test_partially_migrated_tree_is_completed(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "rr/status.yaml": "track: '0.1'\n",
            "rr/0.1/business/brd.md": "# BRD\n",
            "rr/0.1/discovery/mrd.md": "# MRD\n",
            "rr/0.1/discovery/raw-history/b.yaml": "b\n",
            "rr/0.1/business/_state/raw-history/a.yaml": "a\n",
        },
    )

    assert _migrate(docs).status == "fixed"

    assert _files(docs) == {
        "rr/status.yaml": "track: '0.1'\n",
        "rr/0.1/business/brd.md": "# BRD\n",
        "rr/0.1/business/mrd.md": "# MRD\n",
        "rr/0.1/business/_state/raw-history/a.yaml": "a\n",
        "rr/0.1/business/_state/raw-history/b.yaml": "b\n",
    }
    _assert_settled(docs)


# --- nothing to do ------------------------------------------------------------


@pytest.mark.parametrize(
    "files",
    [{}, {"README.md": "# Docs\n"}, {"rr/tasks/registry.yaml": "next_id: 1\n"}],
)
def test_no_layout_reports_nothing_to_migrate(
    tmp_path: Path, files: dict[str, str]
) -> None:
    docs = _tree(tmp_path, files)
    before = _snapshot(docs)
    result = _migrate(docs)
    assert (result.status, result.message) == ("ok", "nothing to migrate")
    assert _snapshot(docs) == before


def test_missing_docs_dir_is_not_created(tmp_path: Path) -> None:
    result = lm.migrate_layout(tmp_path / "docs")
    assert (result.status, result.message) == ("ok", "nothing to migrate")
    assert not (tmp_path / "docs").exists()


@pytest.mark.parametrize(
    "name",
    [
        "rr/status.yaml",
        "rr/0.1/business/brd.md",
        "rr/0.1/solution/constitution.md",
        "rr/slices/s-1/slice.yaml",
        "rr/inbox/later.md",
    ],
)
def test_new_layout_alone_is_already_migrated(tmp_path: Path, name: str) -> None:
    _assert_settled(_tree(tmp_path, {name: "x\n"}))


def test_empty_legacy_dirs_are_removed_once(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"rr/status.yaml": "track: '0.1'\n"})
    (docs / "rr" / "0.1" / "plan" / "deltas").mkdir(parents=True)
    result = _migrate(docs)
    assert result.status == "fixed"
    assert result.message == f"removed empty {docs / 'rr' / '0.1' / 'plan'}"
    assert not (docs / "rr" / "0.1" / "plan").exists()
    _assert_settled(docs)


# --- conflicts: never overwrite, never lose -----------------------------------


def test_existing_destination_is_never_overwritten(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/plan/prd.md": "# old PRD\n",
            "rr/0.1/plan/research-report.md": "# Research\n",
            "rr/0.1/requirements/prd.md": "# curated PRD\n",
        },
    )

    result = _migrate(docs)

    assert result.status == "failed"
    assert _conflicts(docs, result) == [
        ("rr/0.1/plan/prd.md", "rr/0.1/requirements/prd.md", "destination exists")
    ]
    assert _files(docs) == {
        "rr/0.1/plan/prd.md": "# old PRD\n",
        "rr/0.1/requirements/prd.md": "# curated PRD\n",
        "rr/0.1/requirements/research-report.md": "# Research\n",
    }
    assert str(docs / "rr/0.1/plan/prd.md") in result.message
    assert str(docs / "rr/0.1/requirements/prd.md") in result.message
    _assert_stable_conflicts(docs, result)


def test_two_sources_for_one_destination_both_stay(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "rr/rrr-status.yaml": "track: '0.1'\n",
            "plans/prd.md": "# flat\n",
            "plan/prd.md": "# phase first\n",
            "rr/0.1/plan/prd.md": "# track first\n",
        },
    )

    result = _migrate(docs)

    dest = "rr/0.1/requirements/prd.md"
    reason = "more than one source maps to this destination"
    assert _conflicts(docs, result) == [
        ("plan/prd.md", dest, reason),
        ("plans/prd.md", dest, reason),
        ("rr/0.1/plan/prd.md", dest, reason),
    ]
    assert not (docs / dest).exists()
    _assert_stable_conflicts(docs, result)


def test_loose_inbox_copies_conflict_instead_of_picking_one(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "future.md": "# stray\n",
            "rr/future.md": "# curated\n",
            "rr/status.yaml": "track: '0.1'\n",
        },
    )
    result = _migrate(docs)
    assert {src for src, _, _ in _conflicts(docs, result)} == {
        "future.md",
        "rr/future.md",
    }
    _assert_stable_conflicts(docs, result)


@pytest.mark.parametrize("dangling", [True, False])
def test_symlink_at_destination_counts_as_occupied(
    tmp_path: Path, dangling: bool
) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/prd.md": "# PRD\n"})
    outside = tmp_path / "elsewhere.md"
    if not dangling:
        outside.write_text("outside\n", encoding="utf-8")
    link = docs / "rr" / "0.1" / "requirements" / "prd.md"
    link.parent.mkdir(parents=True)
    link.symlink_to(outside)

    result = _migrate(docs)

    assert result.status == "failed"
    assert link.is_symlink()
    assert outside.exists() is not dangling
    assert (docs / "rr/0.1/plan/prd.md").read_text(encoding="utf-8") == "# PRD\n"
    _assert_stable_conflicts(docs, result)


def test_symlinked_source_file_is_reported_and_left(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/prd.md": "# PRD\n"})
    target = _write(tmp_path / "shared.md", "shared\n")
    link = docs / "rr" / "0.1" / "plan" / "constitution.md"
    link.symlink_to(target)

    result = _migrate(docs)

    assert _conflicts(docs, result) == [
        (
            "rr/0.1/plan/constitution.md",
            "rr/0.1/solution/constitution.md",
            "source is a symlink (not followed)",
        )
    ]
    assert link.is_symlink()
    assert target.read_text(encoding="utf-8") == "shared\n"
    assert (docs / "rr/0.1/requirements/prd.md").is_file()
    _assert_stable_conflicts(docs, result)


@pytest.mark.parametrize(
    "name", ["rr/0.1/plan/execute-slice.yaml", "rr/rrr-status.yaml", "rr/future.md"]
)
def test_symlinked_slice_summary_or_inbox_is_left(tmp_path: Path, name: str) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/prd.md": "# PRD\n"})
    target = _write(tmp_path / "shared", "track: '0.1'\nslice_id: s-1\n")
    (docs / name).symlink_to(target)
    result = _migrate(docs)
    assert [src for src, _, _ in _conflicts(docs, result)] == [name]
    assert (docs / name).is_symlink()
    _assert_stable_conflicts(docs, result)


@pytest.mark.parametrize(
    "link", ["plan", "plan/0.2", "plans", "rr/0.1/plan", "rr/0.1", "rr"]
)
def test_symlinked_source_dir_is_not_followed(tmp_path: Path, link: str) -> None:
    docs = _tree(tmp_path, {})
    outside = tmp_path / "outside"
    inner = {"rr": "0.1/plan/prd.md", "rr/0.1": "plan/prd.md"}.get(link, "prd.md")
    _write(outside / inner, "# PRD\n")
    (docs / link).parent.mkdir(parents=True, exist_ok=True)
    (docs / link).symlink_to(outside, target_is_directory=True)

    result = _migrate(docs)

    assert result.status == "failed"
    assert [src for src, _, _ in _conflicts(docs, result)] == [link]
    assert (outside / inner).read_text(encoding="utf-8") == "# PRD\n"
    assert (docs / link).is_symlink()
    _assert_stable_conflicts(docs, result)


def test_migrated_project_behind_a_symlinked_rr_is_fine(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {})
    outside = tmp_path / "outside"
    _write(outside / "status.yaml", "track: '0.1'\n")
    (docs / "rr").symlink_to(outside, target_is_directory=True)
    result = _migrate(docs)
    assert (result.status, result.message) == ("ok", "already migrated")


def test_destination_dir_leading_outside_docs_is_refused(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/prd.md": "# PRD\n"})
    outside = tmp_path / "outside"
    outside.mkdir()
    (docs / "rr" / "0.1" / "requirements").symlink_to(outside)
    result = _migrate(docs)
    assert result.status == "failed"
    assert list(outside.iterdir()) == []
    assert (docs / "rr/0.1/plan/prd.md").is_file()


def test_destination_dir_that_is_a_file_is_a_conflict(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path, {"rr/0.1/plan/prd.md": "# PRD\n", "rr/0.1/requirements": "a file\n"}
    )
    result = _migrate(docs)
    assert "is not a directory" in result.conflicts[0].reason
    _assert_stable_conflicts(docs, result)


def test_file_and_directory_wanting_one_name_both_stay(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "rr/rrr-status.yaml": "track: '0.1'\n",
            "plans/brd.md": "# BRD\n",
            "rr/0.1/business/brd.md": "# BRD now\n",
            "plans/deltas": "a file named deltas\n",
            "plan/deltas/PRD-1.md": "# Delta\n",
        },
    )
    result = _migrate(docs)
    assert {src for src, _, _ in _conflicts(docs, result)} == {
        "plans/brd.md",
        "plans/deltas",
        "plan/deltas/PRD-1.md",
    }
    _assert_stable_conflicts(docs, result)


@pytest.mark.parametrize(
    ("files", "stays"),
    [
        (["plan/prd.md", "plan/prd.yaml"], "plan/prd.yaml"),
        (["plan/prd.md", "requirements/prd.yaml"], "plan/prd.md"),
        (["plan/prd.yaml", "requirements/prd.md"], "plan/prd.yaml"),
        (
            ["discovery/executive-summary.yaml", "discovery/exec-summary.md"],
            "discovery/executive-summary.yaml",
        ),
        (
            ["discovery/executive-summary.md", "discovery/exec-summary.md"],
            "discovery/exec-summary.md",
        ),
    ],
)
def test_second_copy_of_one_doc_stays_behind(
    tmp_path: Path, files: list[str], stays: str
) -> None:
    """``--rewrite`` folds these names into one file, so only one may move in."""
    docs = _tree(tmp_path, {f"rr/0.1/{name}": f"title: {name}\n" for name in files})
    result = lm.migrate_layout(docs)
    assert [src for src, _, _ in _conflicts(docs, result)] == [f"rr/0.1/{stays}"]
    assert (docs / "rr/0.1" / stays).read_text(encoding="utf-8") == (
        f"title: {stays}\n"
    )
    assert len(_files(docs)) == 2


def test_os_litter_never_becomes_a_conflict(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/plan/prd.md": "# PRD\n",
            "rr/0.1/plan/.DS_Store": "old\n",
            "rr/0.1/requirements/.DS_Store": "new\n",
            "rr/0.1/discovery/.DS_Store": "disc\n",
        },
    )
    result = _migrate(docs)
    assert result.status == "fixed"
    after = _files(docs)
    assert after["rr/0.1/plan/.DS_Store"] == "old\n"
    assert after["rr/0.1/requirements/.DS_Store"] == "new\n"
    assert after["rr/0.1/business/.DS_Store"] == "disc\n"
    _assert_settled(docs)


# --- slices -------------------------------------------------------------------


def test_same_slice_id_in_two_tracks_stays_in_both(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            f"rr/{track}/plan/execute-slice.yaml": SLICE.format(
                track=track, slice_id="slice-001"
            )
            for track in ("0.1", "0.2")
        },
    )
    result = _migrate(docs)
    assert [src for src, _, _ in _conflicts(docs, result)] == [
        "rr/0.1/plan/execute-slice.yaml",
        "rr/0.2/plan/execute-slice.yaml",
    ]
    assert not (docs / "rr" / "slices").exists()
    _assert_stable_conflicts(docs, result)


def test_slice_id_already_taken_is_a_conflict(tmp_path: Path) -> None:
    taken = SLICE.format(track="0.1", slice_id="slice-001")
    docs = _tree(
        tmp_path,
        {
            "rr/slices/slice-001/slice.yaml": taken,
            "rr/0.2/plan/execute-slice.yaml": SLICE.format(
                track="0.2", slice_id="slice-001"
            ),
        },
    )
    result = _migrate(docs)
    assert [reason for _, _, reason in _conflicts(docs, result)] == [
        "destination exists"
    ]
    assert _files(docs)["rr/slices/slice-001/slice.yaml"] == taken


@pytest.mark.parametrize(
    "content",
    [
        "track: '0.1'\n",
        "track: '0.1'\nslice_id:\n",
        "track: '0.1'\nslice_id: ''\n",
        "track: '0.1'\nslice_id: ../x\n",
        "track: '0.1'\nslice_id: /tmp/x\n",
        "track: '0.1'\nslice_id: a/b\n",
        "track: '0.1'\nslice_id: 'a\\b'\n",
        "track: '0.1'\nslice_id: .hidden\n",
        "track: '0.1'\nslice_id: a..b\n",
        "track: '0.1'\nslice_id: 'x '\n",
        "track: '0.1'\nslice_id: 7\n",
        "track: '0.1'\nslice_id: [a]\n",
        f"track: '0.1'\nslice_id: {'x' * 300}\n",
        "- a\n- list\n",
        "slice_id: [unclosed\n",
        "slice_id: s-1\nwhen: 2026-13-45\n",
        "track: '0.2'\nslice_id: s-1\n",
        "slice_id: s-1\n",
    ],
)
def test_unusable_slice_file_is_left_in_place(tmp_path: Path, content: str) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/execute-slice.yaml": content})
    outer = _snapshot(tmp_path)
    result = _migrate(docs)
    assert result.status == "failed"
    assert [src for src, _, _ in _conflicts(docs, result)] == [
        "rr/0.1/plan/execute-slice.yaml"
    ]
    assert _snapshot(tmp_path) == outer


# --- session-state pointers ---------------------------------------------------


def _session(output_dir: str, sidecar: str) -> str:
    return json.dumps(
        {
            "metadata": {
                "output_dir": output_dir,
                "raw_history_path": "raw-history/a.yaml",
                "note": "see docs/rr/0.1/discovery/ and ../plan/prd.notes.yaml",
            },
            "note_sessions": {"prd": [{"id": "n-001", "sidecar": sidecar}]},
            "decisions": [{"text": "naïve → kept"}],
        }
    )


@pytest.mark.parametrize(
    ("output_dir", "expected"),
    [
        ("docs/rr/0.1/discovery", "docs/rr/0.1/business"),
        ("docs/rr/0.1/discovery/", "docs/rr/0.1/business/"),
        ("/other/clone/docs/rr/0.1/plan/", "/other/clone/docs/rr/0.1/requirements/"),
        ("{PROJECT_ROOT}/docs/discovery", "{PROJECT_ROOT}/docs/rr/0.1/business"),
        ("docs/plans", "docs/rr/0.1/business"),
        ("docs/rr/0.1/business/", "docs/rr/0.1/business/"),
        ("docs/.", "docs/."),
        ("out/elsewhere", "out/elsewhere"),
    ],
)
def test_session_output_dir_follows_the_move(
    tmp_path: Path, output_dir: str, expected: str
) -> None:
    docs = _tree(
        tmp_path,
        {"rr/0.1/discovery/session-state.json": _session(output_dir, "x.yaml")},
    )
    _migrate(docs)
    moved = docs / "rr/0.1/business/_state/session-state.json"
    data = json.loads(moved.read_text(encoding="utf-8"))
    assert data["metadata"]["output_dir"] == expected


def test_session_pointers_resolve_and_other_content_is_unchanged(
    tmp_path: Path,
) -> None:
    raw = _session("docs/rr/0.1/discovery", "../plan/prd.notes.yaml")
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/discovery/session-state.json": raw,
            "rr/0.1/discovery/raw-history/a.yaml": "turns: []\n",
            "rr/0.1/plan/prd.notes.yaml": "doc_type: prd\n",
        },
    )
    _migrate(docs)
    state = docs / "rr/0.1/business/_state"
    data = json.loads((state / "session-state.json").read_text(encoding="utf-8"))
    sidecar = data["note_sessions"]["prd"][0]["sidecar"]
    assert sidecar == "../../requirements/_state/prd.notes.yaml"
    assert (state / sidecar).resolve().is_file()
    assert (state / data["metadata"]["raw_history_path"]).is_file()
    expected = json.loads(raw)
    expected["metadata"]["output_dir"] = "docs/rr/0.1/business"
    expected["note_sessions"]["prd"][0]["sidecar"] = sidecar
    assert data == expected


def test_session_pointer_is_right_once_a_note_conflict_is_settled(
    tmp_path: Path,
) -> None:
    """The session moves first and only once, so it names the note's new place."""
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/discovery/session-state.json": _session(
                "docs/rr/0.1/discovery", "../plan/prd.notes.yaml"
            ),
            "rr/0.1/plan/prd.notes.yaml": "notes\n",
            "plan/prd.notes.yaml": "older notes\n",
        },
    )
    assert _migrate(docs).status == "failed"
    (docs / "plan/prd.notes.yaml").unlink()
    assert _migrate(docs).status == "fixed"
    state = docs / "rr/0.1/business/_state"
    data = json.loads((state / "session-state.json").read_text(encoding="utf-8"))
    sidecar = state / data["note_sessions"]["prd"][0]["sidecar"]
    assert sidecar.resolve().read_text(encoding="utf-8") == "notes\n"


@pytest.mark.parametrize(
    "sidecar", ["../requirements/_state/prd.notes.yaml", "../../../notes/x.yaml"]
)
def test_session_pointer_to_a_file_that_does_not_move(
    tmp_path: Path, sidecar: str
) -> None:
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/discovery/session-state.json": _session("elsewhere", sidecar),
            "rr/0.1/requirements/_state/prd.notes.yaml": "notes\n",
            "notes/x.yaml": "notes\n",
        },
    )
    before = (docs / "rr/0.1/discovery" / sidecar).resolve()
    assert _migrate(docs).status == "fixed"
    state = docs / "rr/0.1/business/_state"
    data = json.loads((state / "session-state.json").read_text(encoding="utf-8"))
    after = state / data["note_sessions"]["prd"][0]["sidecar"]
    assert after.resolve() == before


@pytest.mark.parametrize(
    "raw",
    [
        "{not json",
        "[1, 2]",
        '{"metadata": null, "note_sessions": []}',
        '{"metadata": {"output_dir": 3}, "note_sessions": {"prd": [{"sidecar": 1}]}}',
        '{"metadata": {"output_dir": "docs/rr/0.1/plan"}, "a": 1, "a": 2}',
        '{"metadata":{"output_dir":"elsewhere"}}',
    ],
)
def test_session_without_known_pointers_moves_byte_identical(
    tmp_path: Path, raw: str
) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/session-state.json": raw})
    assert lm.migrate_layout(docs).status == "fixed"
    assert _files(docs) == {"rr/0.1/requirements/_state/session-state.json": raw}


# --- interrupted runs ---------------------------------------------------------


def _fail_rename_at(monkeypatch: pytest.MonkeyPatch, call: int) -> None:
    real = os.rename
    calls = 0

    def rename(src: object, dest: object) -> None:
        nonlocal calls
        calls += 1
        if calls == call:
            raise OSError(28, "No space left on device")
        real(src, dest)  # type: ignore[arg-type]

    monkeypatch.setattr(lm.os, "rename", rename)


FLAT_TREE = {
    "plans/brd.md": "# BRD\n",
    "plans/prd.md": "# PRD\n",
    "plans/constitution.md": "# Law\n",
    "plans/status.yaml": "track: '0.7'\n",
    "plans/items.json": '{"items": []}\n',
    "plans/session-state.json": _session("docs/plans", "prd.notes.yaml"),
    "plans/prd.notes.yaml": "doc_type: prd\n",
    "plans/notes.txt": "mine\n",
}
FLAT_PLAN_ONLY = {
    name: text for name, text in FLAT_TREE.items() if name != "plans/brd.md"
}


@pytest.mark.parametrize("files", [RC_TREE, FLAT_TREE, FLAT_PLAN_ONLY])
def test_any_interruption_loses_nothing_and_a_rerun_finishes(
    tmp_path: Path, files: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    reference = _tree(tmp_path / "reference", files)
    total = len(_migrate(reference).moves)
    want = _files(reference)

    for call in range(1, total + 1):
        docs = _tree(tmp_path / f"run-{call}", files)
        with monkeypatch.context() as patch:
            _fail_rename_at(patch, call)
            broken = _migrate(docs)
        assert broken.status == "failed"
        assert broken.interrupted
        assert "No space left" in broken.message
        assert len(broken.moves) == call - 1

        assert _migrate(docs).status == "fixed"
        assert _files(docs) == want
        _assert_settled(docs)


def test_session_state_is_restored_when_repointing_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw = _session("docs/rr/0.1/plan", "x.yaml")
    docs = _tree(tmp_path, {"rr/0.1/plan/session-state.json": raw})

    def broken(_src: object, _dest: object) -> None:
        raise OSError("disk error")

    with monkeypatch.context() as patch:
        patch.setattr(lm.os, "replace", broken)
        assert lm.migrate_layout(docs).interrupted
    assert _files(docs) == {"rr/0.1/plan/session-state.json": raw}
    assert lm.migrate_layout(docs).status == "fixed"


def test_unreadable_tree_moves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    docs = _tree(tmp_path, {**RC_TREE, "rr/0.1/plan/deltas/a.md": "# A\n"})
    before = _snapshot(docs)
    real = Path.iterdir

    def iterdir(path: Path) -> Iterator[Path]:
        if path.name == "deltas":
            raise PermissionError("denied")
        return real(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "iterdir", iterdir)
        result = lm.migrate_layout(docs)
        assert _cli(tmp_path, "--migrate-layout", "--dry-run") == 1
    assert (result.status, result.interrupted) == ("failed", True)
    assert "denied" in result.message
    assert _snapshot(docs) == before


def test_destination_appearing_after_planning_is_not_overwritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/prd.md": "# PRD\n"})
    plan = lm.plan_migration(docs)
    _write(docs / "rr/0.1/requirements/prd.md", "# raced\n")
    monkeypatch.setattr(lm, "plan_migration", lambda _docs: plan)
    result = lm.migrate_layout(docs)
    assert _files(docs) == {
        "rr/0.1/plan/prd.md": "# PRD\n",
        "rr/0.1/requirements/prd.md": "# raced\n",
    }
    assert [c.reason for c in result.conflicts] == ["destination exists"]


@pytest.mark.parametrize(
    "content",
    [
        "title: P\nvision: not a key --rewrite knows\nitems: {}\n",
        "a: [unclosed\n",
        "# comment\nitems:\n  PRD-1: text\n",
    ],
)
def test_old_format_doc_moves_byte_for_byte(tmp_path: Path, content: str) -> None:
    """Converting a yaml doc can drop keys, so a move must not do it."""
    docs = _tree(tmp_path, {"rr/0.1/plan/prd.yaml": content})
    assert _migrate(docs).status == "fixed"
    assert _files(docs) == {"rr/0.1/requirements/prd.yaml": content}
    _assert_settled(docs)


# --- session sidecars ---------------------------------------------------------


@pytest.mark.parametrize(
    ("sidecar", "expected"),
    [
        ("prd.notes.yaml", "prd.notes.yaml"),
        (
            "docs/rr/0.1/plan/prd.notes.yaml",
            "docs/rr/0.1/requirements/_state/prd.notes.yaml",
        ),
        (
            "docs/rr/0.2/plan/prd.notes.yaml",
            "docs/rr/0.2/requirements/_state/prd.notes.yaml",
        ),
        ("../../../../../elsewhere/x.yaml", "../../../../../elsewhere/x.yaml"),
        ("docs/../plan/x.yaml", "docs/../plan/x.yaml"),
    ],
)
def test_session_sidecar_forms(tmp_path: Path, sidecar: str, expected: str) -> None:
    raw = _session("docs/rr/0.1/plan", sidecar)
    docs = _tree(tmp_path, {"rr/0.1/plan/session-state.json": raw})
    assert _migrate(docs).status == "fixed"
    data = json.loads(_files(docs)["rr/0.1/requirements/_state/session-state.json"])
    assert data["note_sessions"]["prd"][0]["sidecar"] == expected


# --- dry run ------------------------------------------------------------------


@pytest.mark.parametrize("files", [RC_TREE, FLAT_TREE])
def test_plan_writes_nothing_and_matches_the_executed_moves(
    tmp_path: Path, files: dict[str, str]
) -> None:
    docs = _tree(tmp_path, files)
    before = _snapshot(tmp_path)

    plan = lm.plan_migration(docs)

    assert _snapshot(tmp_path) == before
    assert plan.moves
    assert _migrate(docs).moves == plan.moves


def _cli(root: Path, *flags: str) -> int:
    return vp.main([*flags, "--repo-root", str(root)])


@pytest.mark.parametrize("flag", ["--migrate-layout", "--setup"])
def test_cli_dry_run_lists_moves_and_leaves_the_tree(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], flag: str
) -> None:
    root = tmp_path.resolve()
    docs = _tree(root, {"rr/0.1/plan/prd.md": "# PRD\n"})
    before = _snapshot(root)

    assert _cli(root, flag, "--dry-run") == 0

    rr = docs / "rr" / "0.1"
    assert capsys.readouterr().out.splitlines() == [
        f"would move\t{rr / 'plan' / 'prd.md'}\t{rr / 'requirements' / 'prd.md'}",
        "layout migrate\tok\tdry run: 1 move(s), 0 conflict(s), nothing written",
    ]
    assert _snapshot(root) == before


def test_cli_dry_run_on_a_project_without_docs_creates_nothing(
    tmp_path: Path,
) -> None:
    assert _cli(tmp_path, "--setup", "--dry-run") == 0
    assert list(tmp_path.iterdir()) == []


def test_cli_dry_run_reports_empty_legacy_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path.resolve()
    docs = _tree(root, {})
    (docs / "discovery").mkdir()
    assert _cli(root, "--migrate-layout", "--dry-run") == 0
    assert f"would remove\t{docs / 'discovery'}\t" in capsys.readouterr().out
    assert (docs / "discovery").is_dir()


# --- CLI exit codes and --setup -----------------------------------------------


def test_cli_migrate_layout_mints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = _tree(tmp_path, {"rr/0.1/plan/prd.md": "# PRD\n"})
    assert _cli(tmp_path, "--migrate-layout") == 0
    assert capsys.readouterr().out.startswith("layout migrate\tfixed\tmoved ")
    assert _files(docs) == {"rr/0.1/requirements/prd.md": "# PRD\n"}
    assert _cli(tmp_path, "--migrate-layout") == 0
    assert capsys.readouterr().out == "layout migrate\tok\talready migrated\n"


@pytest.mark.parametrize("flags", [["--migrate-layout"], ["--setup"]])
@pytest.mark.parametrize("dry_run", [True, False])
def test_cli_conflict_is_listed_and_exits_1(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    flags: list[str],
    dry_run: bool,
) -> None:
    docs = _tree(
        tmp_path,
        {"rr/0.1/plan/prd.md": "# old\n", "rr/0.1/requirements/prd.md": "# new\n"},
    )
    assert _cli(tmp_path, *flags, *(["--dry-run"] if dry_run else [])) == 1
    assert (docs / "rr/0.1/plan/prd.md").read_text(encoding="utf-8") == "# old\n"
    rr = docs.resolve() / "rr/0.1"
    old, new = rr / "plan/prd.md", rr / "requirements/prd.md"
    lines = capsys.readouterr().out.splitlines()
    if dry_run:
        assert lines == [
            f"conflict\t{old}\t{new}\tdestination exists",
            "layout migrate\tfailed\tdry run: 0 move(s), 1 conflict(s), "
            "nothing written",
        ]
    else:
        assert (
            f"layout migrate\tfailed\tconflict {old} → {new}: destination exists"
        ) in lines


@pytest.mark.parametrize(
    "flags",
    [["--dry-run"], ["--setup", "--migrate-layout"], ["--rewrite", "--dry-run"]],
)
def test_cli_rejects_flag_combinations(tmp_path: Path, flags: list[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        vp.main([str(tmp_path), *flags])
    assert excinfo.value.code == 2


def test_cli_docs_outside_the_repo_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = _write(tmp_path / "other" / "plan" / "prd.md", "# PRD\n")
    argv = ["--migrate-layout", "--repo-root", str(repo)]
    assert vp.main([*argv, "--docs-root", str(outside.parent.parent)]) == 1
    assert capsys.readouterr().out.startswith("docs root\tfailed\t")
    assert outside.is_file()


def test_setup_stops_before_minting_when_the_migration_is_interrupted(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    docs = _tree(tmp_path, FLAT_TREE)
    with monkeypatch.context() as patch:
        _fail_rename_at(patch, 1)
        assert _cli(tmp_path, "--setup") == 1
    rows = [line.split("\t")[0] for line in capsys.readouterr().out.splitlines()]
    assert rows == ["docs root", "rr directory", "layout migrate"]
    assert _files(docs) == FLAT_TREE

    assert _cli(tmp_path, "--setup") == 0
    status, _ = vp.load_status(docs / "rr/0.7/business/_state/status.yaml")
    assert status is not None
    assert status["track"] == "0.7"
    assert vp.current_track(docs) == "0.7"


def test_setup_does_not_mint_over_a_conflicting_status(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A default here would later pass for the user's real status file."""
    docs = _tree(
        tmp_path,
        {
            "rr/status.yaml": "track: '0.1'\n",
            "plan/status.yaml": "track: '0.1'\nproduct: 0.1.3\n",
            "rr/0.1/plan/status.yaml": "track: '0.1'\nproduct: 0.1.4\n",
        },
    )
    assert _cli(tmp_path, "--setup") == 1
    out = capsys.readouterr().out
    assert "requirements status.yaml\tfailed\tnot minted" in out
    assert "business status.yaml\tcreated\t" in out
    assert not (docs / "rr/0.1/requirements/_state/status.yaml").exists()


def test_setup_keeps_the_legacy_track_when_no_summary_exists(tmp_path: Path) -> None:
    """The minted summary must not send leftovers to another track next time."""
    docs = _tree(
        tmp_path,
        {
            "discovery/status.yaml": "track: '0.7'\n",
            "discovery/brd.md": "# old BRD\n",
            "rr/0.7/business/brd.md": "# BRD\n",
        },
    )
    assert _cli(tmp_path, "--setup") == 1
    assert vp.current_track(docs) == "0.7"
    assert _cli(tmp_path, "--setup") == 1
    assert (docs / "discovery/brd.md").read_text(encoding="utf-8") == "# old BRD\n"
    assert not (docs / "rr" / "0.1").exists()


# --- which track, which owner -------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("track: [unclosed\n", None),
        ("- track\n- '0.1'\n", None),
        ("track: '   '\n", None),
        ("track:\n", None),
        ("phase: discovery\n", None),
        ("track: ../../etc\n", None),
        ("track: '0.1'\nwhen: 2026-13-45\n", None),
        ("track: ' 0.3 '\n", "0.3"),
        ("track: 0.4\n", "0.4"),
    ],
)
def test_track_from_status_file_values(
    tmp_path: Path, raw: str, expected: str | None
) -> None:
    path = _write(tmp_path / "status.yaml", raw)
    assert scan.track_from_status_file(path) == expected


def test_track_from_status_file_missing_file_is_none(tmp_path: Path) -> None:
    assert scan.track_from_status_file(tmp_path / "absent.yaml") is None


@pytest.mark.parametrize(
    ("files", "expected"),
    [
        ({}, "0.1"),
        (
            {"rr/status.yaml": "track: '0.5'\n", "rrr-status.yaml": "track: '0.6'"},
            "0.5",
        ),
        ({"rrr-status.yaml": "track: ''\n", "plan/status.yaml": "track: '0.7'"}, "0.7"),
        ({"plans/rrr-status.yaml": "track: '0.8'\n"}, "0.8"),
        ({"rr/0.4/business/brd.md": "x"}, "0.4"),
        ({"rr/0.4/business/brd.md": "x", "rr/0.5/business/brd.md": "x"}, None),
        ({"rr/0.4/business/brd.md": "x", "plan/0.5/prd.md": "x"}, "0.4"),
        ({"plan/0.5/prd.md": "x"}, None),
        ({"rr/0.5/business/brd.md": "x", "plan/0.5/prd.md": "x"}, None),
        ({"plan/status.yaml": "track: '0.5'", "plan/0.5/prd.md": "x"}, None),
        ({"rr/status.yaml": "track: '0.5'", "plan/0.5/prd.md": "x"}, "0.5"),
    ],
)
def test_resolve_migrate_track(
    tmp_path: Path, files: dict[str, str], expected: str | None
) -> None:
    assert scan.resolve_migrate_track(_tree(tmp_path, files)) == expected


def test_current_doc_is_never_filed_under_the_track_of_a_fork(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path, {"plan/prd.md": "# now\n", "plan/0.2/research-report.md": "# R\n"}
    )
    first = _migrate(docs)
    assert first.moves == ()
    _assert_stable_conflicts(docs, first)


@pytest.mark.parametrize(
    "files",
    [
        {"plans/prd.notes.yaml": "a: 1\n", "plans/later.md": "# L\n"},
        {"plans/items.json": "{}\n", "rr/0.2/discovery/constitution.md": "# C\n"},
        {
            "rr/0.1/discovery/brd.md": "# 1\n",
            "rr/0.2/discovery/brd.md": "# 2\n",
            "plans/0.2/_state/status.yaml": "levels: {}\n",
        },
        {
            "rrr-status.yaml": "track: '0.1'\n",
            "plans/items.json": "{}\n",
            "rr/0.1/discovery/brd.md": "# 1\n",
            "rr/0.2/plan/execute-slice.yaml": SLICE.format(track="0.2", slice_id="s-1"),
        },
    ],
)
def test_state_files_beside_other_tracks_move_at_once(
    tmp_path: Path, files: dict[str, str]
) -> None:
    docs = _tree(tmp_path, files)
    result = _migrate(docs)
    assert result.status == "fixed"
    assert len(result.moves) == len(files)
    _assert_settled(docs)


def test_foreign_version_dir_does_not_unsettle_the_track(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path, {"plans/1.0/architecture.md": "# theirs\n", "plan/prd.md": "p\n"}
    )
    assert _migrate(docs).status == "fixed"
    assert _files(docs) == {
        "plans/1.0/architecture.md": "# theirs\n",
        "rr/0.1/requirements/prd.md": "p\n",
    }


def test_setup_renames_legacy_notes_with_their_doc(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "rr/0.1/discovery/exec-summary.md": "# ES\n",
            "rr/0.1/discovery/exec-summary.notes.yaml": "a: 1\n",
        },
    )
    _cli(tmp_path, "--setup")
    area = docs / "rr/0.1/business"
    assert (area / "executive-summary.md").is_file()
    assert (area / "_state/executive-summary.notes.yaml").is_file()


def test_setup_reports_a_summary_track_it_cannot_use(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    files = {"rr/status.yaml": "track: 0.4.0\n", "rr/0.4/plan/prd.md": "# PRD\n"}
    docs = _tree(tmp_path, files)
    assert _cli(tmp_path, "--setup") == 1
    assert "must look like 0.1" in capsys.readouterr().out
    assert _files(docs)["rr/status.yaml"] == "track: 0.4.0\n"


def test_unclear_track_leaves_trackless_files_in_place(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path,
        {
            "plan/prd.md": "# PRD\n",
            "rr/0.1/business/brd.md": "# 1\n",
            "rr/0.2/plan/research-report.md": "# R\n",
        },
    )
    result = _migrate(docs)
    assert [src for src, _, _ in _conflicts(docs, result)] == ["plan/prd.md"]
    assert "set `track`" in result.message
    assert (docs / "rr/0.2/requirements/research-report.md").is_file()
    assert result.blocks(docs / "rr" / "status.yaml")
    _assert_stable_conflicts(docs, result)

    _write(docs / "rr" / "status.yaml", "track: '0.2'\n")
    assert _migrate(docs).status == "fixed"
    assert (docs / "rr/0.2/requirements/prd.md").is_file()


def test_fork_dir_never_becomes_the_current_track(tmp_path: Path) -> None:
    """``plan/0.2/`` is a later track; its move must not claim the files beside it."""
    docs = _tree(
        tmp_path, {"plan/prd.md": "# current\n", "plan/0.2/prd.md": "# next\n"}
    )
    result = _migrate(docs)
    assert [src for src, _, _ in _conflicts(docs, result)] == [
        "plan/prd.md",
        "plan/0.2/prd.md",
    ]
    _assert_stable_conflicts(docs, result)

    _write(docs / "rr" / "status.yaml", "track: '0.1'\n")
    assert _migrate(docs).status == "fixed"
    after = _files(docs)
    assert after["rr/0.1/requirements/prd.md"] == "# current\n"
    assert after["rr/0.2/requirements/prd.md"] == "# next\n"


@pytest.mark.parametrize(
    "files",
    [
        # The first run creates rr/0.2, so the track is no longer obvious.
        {
            "plan/research-report.md": "flat\n",
            "plan/0.2/prd.md": "next\n",
            "rr/0.1/plan/research-report.md": "track\n",
        },
        # The status file that names the track contradicts the fork next to it.
        {
            "plan/status.yaml": "track: '0.2'\n",
            "plan/mrd.yaml": "flat\n",
            "plan/0.2/mrd.yaml": "next\n",
            "rr/0.1/plan/items.json": "{}\n",
        },
        # Two status files name different tracks.
        {
            "plan/status.yaml": "track: '0.2'\n",
            "discovery/status.yaml": "track: '0.1'\n",
            "plan/prd.md": "# PRD\n",
            "rr/0.1/requirements/_state/status.yaml": "track: '0.1'\n",
        },
        # A summary inside a fork does not speak for the project.
        {
            "discovery/notes.txt": "flat\n",
            "plans/0.2/rrr-status.yaml": "track: '0.2'\n",
            "rr/0.1/business/notes.txt": "track\n",
        },
        # The slice that shows who owns the state files moves away.
        {
            "plans/_state/x": "x\n",
            "plans/execute-slice.yaml": SLICE.format(track="0.1", slice_id="s-1"),
            "rr/0.1/discovery/brd.md": "# BRD\n",
        },
    ],
)
def test_first_run_does_not_change_what_the_second_one_decides(
    tmp_path: Path, files: dict[str, str]
) -> None:
    docs = _tree(tmp_path, files)
    result = _migrate(docs)
    assert result.status == "failed"
    _assert_stable_conflicts(docs, result)


def test_run_stopped_at_a_fork_keeps_the_current_track(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fork proves 0.5 is the later track, so its dir has to leave last."""
    docs = _tree(
        tmp_path,
        {
            "plan/prd.md": "# current\n",
            "plan/0.5/prd.md": "# next\n",
            "rr/0.4/business/brd.md": "# BRD\n",
        },
    )
    with monkeypatch.context() as patch:
        _fail_rename_at(patch, 2)
        assert _migrate(docs).interrupted
    assert _migrate(docs).status == "fixed"
    assert _files(docs) == {
        "rr/0.4/business/brd.md": "# BRD\n",
        "rr/0.4/requirements/prd.md": "# current\n",
        "rr/0.5/requirements/prd.md": "# next\n",
    }


@pytest.mark.parametrize(
    "files",
    [
        {"plan/0.5/prd.md": "# next\n"},
        {"plan/0.5/prd.md": "# next\n", "rr/0.5/business/brd.md": "# B\n"},
        {"rr/0.4/business/brd.md": "# 4\n", "rr/0.5/business/brd.md": "# 5\n"},
    ],
)
def test_setup_never_settles_an_unclear_track(
    tmp_path: Path, files: dict[str, str]
) -> None:
    """Directories or a summary for a guessed track would decide the next run."""
    docs = _tree(tmp_path, {"plan/prd.md": "# current\n", **files})
    before = _files(docs)
    for _ in range(2):
        assert _cli(tmp_path, "--setup") == 1
        after = _files(docs)
        assert {name: after[name] for name in before} == before
        assert not (docs / "rr/status.yaml").exists()
        assert not (docs / "rr/0.1").exists()


def test_setup_does_not_guess_a_track_into_an_existing_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = _tree(
        tmp_path,
        {
            "plan/prd.md": "# current\n",
            "rr/0.4/business/brd.md": "# 4\n",
            "rr/0.5/business/brd.md": "# 5\n",
            "rr/status.yaml": "phase: plan\n",
        },
    )
    before = _files(docs)
    for _ in range(2):
        assert _cli(tmp_path, "--setup") == 1
        assert "summary status.yaml\tfailed\ttrack is unclear" in (
            capsys.readouterr().out
        )
        after = _files(docs)
        assert {name: after[name] for name in before} == before


def test_setup_uses_the_track_its_own_migration_settled(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"plan/0.2/prd.md": "# PRD\n"})
    assert _cli(tmp_path, "--setup") == 0
    assert vp.current_track(docs) == "0.2"
    assert _cli(tmp_path, "--setup") == 0


def test_setup_writes_the_resolved_track_into_a_summary_without_one(
    tmp_path: Path,
) -> None:
    docs = _tree(
        tmp_path,
        {"rr/0.4/plan/prd.md": "# PRD\n", "rr/status.yaml": "phase: plan\n"},
    )
    assert _cli(tmp_path, "--setup") == 0
    assert vp.current_track(docs) == "0.4"
    assert not (docs / "rr/0.1").exists()


def test_setup_finishes_once_the_user_sets_the_track(tmp_path: Path) -> None:
    docs = _tree(
        tmp_path, {"plan/prd.md": "# current\n", "plan/0.5/prd.md": "# next\n"}
    )
    assert _cli(tmp_path, "--setup") == 1
    _write(docs / "rr/status.yaml", "track: '0.4'\n")
    assert _cli(tmp_path, "--setup") == 0
    assert "# current" in _files(docs)["rr/0.4/requirements/prd.md"]
    assert "# next" in _files(docs)["rr/0.5/requirements/prd.md"]


def test_os_litter_beside_a_fork_does_not_hold_it_back(tmp_path: Path) -> None:
    docs = _tree(tmp_path, {"plan/.DS_Store": "x\n", "plan/0.2/prd.md": "# PRD\n"})
    assert _migrate(docs).status == "fixed"
    assert not (docs / "plan").exists()
    _assert_settled(docs)


@pytest.mark.parametrize(
    ("extra", "area"),
    [
        ({"plans/brd.md": "b\n", "plans/prd.md": "p\n"}, "business"),
        ({"plans/brd.md": "b\n"}, "business"),
        ({"plans/prd.md": "p\n"}, "requirements"),
        ({"plans/deltas/a.md": "d\n"}, "requirements"),
        ({}, "business"),
        ({"rr/0.1/requirements/prd.md": "p\n"}, "requirements"),
        ({"rr/0.1/business/brd.md": "b\n"}, "business"),
        ({"rr/0.1/requirements/_state/x": "x\n"}, "requirements"),
    ],
)
def test_flat_state_files_follow_the_docs_they_belong_to(
    tmp_path: Path, extra: dict[str, str], area: str
) -> None:
    shared = {
        "plans/status.yaml": "track: '0.1'\n",
        "plans/items.json": "{}\n",
        "plans/decision-ledger.yaml": "a: 1\n",
        "plans/raw-history/h.yaml": "h\n",
    }
    docs = _tree(tmp_path, {**shared, **extra})
    assert _migrate(docs).status == "fixed"
    after = _files(docs)
    for name, text in shared.items():
        moved = name.removeprefix("plans/")
        assert after[f"rr/0.1/{area}/_state/{moved}"] == text


@pytest.mark.parametrize(
    "extra",
    [
        {"plans/prd.md": "p\n", "rr/0.1/business/brd.md": "b\n"},
        {"rr/0.1/business/brd.md": "b\n", "rr/0.1/requirements/prd.md": "p\n"},
        {"rr/0.1/business/_state/x": "x\n", "rr/0.1/requirements/_state/x": "y\n"},
    ],
)
def test_flat_state_file_with_unclear_owner_stays(
    tmp_path: Path, extra: dict[str, str]
) -> None:
    docs = _tree(tmp_path, {"plans/items.json": "{}\n", **extra})
    result = _migrate(docs)
    assert ("plans/items.json", "rr/0.1") in {
        (src, dest) for src, dest, _ in _conflicts(docs, result)
    }
    _assert_stable_conflicts(docs, result)


@pytest.mark.parametrize("docs_file", ["plans/brd.md", "plans/prd.md"])
def test_conflicting_flat_state_keeps_its_owner_on_rerun(
    tmp_path: Path, docs_file: str
) -> None:
    """The docs that decide the owner are gone on run two; nothing may drift."""
    docs = _tree(
        tmp_path,
        {
            docs_file: "doc\n",
            "plans/items.json": "old\n",
            "rr/0.1/business/_state/items.json": "b\n",
            "rr/0.1/requirements/_state/items.json": "r\n",
        },
    )
    first = _migrate(docs)
    _assert_stable_conflicts(docs, first)
    assert _conflicts(docs, _migrate(docs)) == _conflicts(docs, first)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("prd.md", "requirements/prd.md"),
        ("prd.yaml", "requirements/prd.yaml"),
        ("mrd.md", "business/mrd.md"),
        ("brd.yaml", "business/brd.yaml"),
        ("exec-summary.md", "business/exec-summary.md"),
        ("business-case.yaml", "business/business-case.yaml"),
        ("random-notes.txt", "business/random-notes.txt"),
        ("misc/a.md", "business/misc/a.md"),
        ("prd.notes.yaml", "requirements/_state/prd.notes.yaml"),
        ("mrd.notes.yaml", "business/_state/mrd.notes.yaml"),
        ("prd.challenge.report.md", "requirements/_state/prd.challenge.report.md"),
        ("odd.challenge.report.md", "business/_state/odd.challenge.report.md"),
        (
            "architecture.challenge.report.md",
            "solution/_state/architecture.challenge.report.md",
        ),
        ("constitution.notes.yaml", "solution/_state/constitution.notes.yaml"),
        ("constitution.md", "solution/constitution.md"),
        ("architecture.v2.md", "solution/architecture.v2.md"),
        ("deltas/a.md", "solution/deltas/a.md"),
        ("_state/prd.notes.yaml", "requirements/_state/prd.notes.yaml"),
        ("items.json", None),
        ("raw-history/a.yaml", None),
        ("_state/anything", None),
    ],
)
def test_route_flat(name: str, expected: str | None) -> None:
    got = routes.route_flat(tuple(name.split("/")))
    assert (None if got is None else "/".join(got)) == expected


@pytest.mark.parametrize(
    ("area", "name", "expected"),
    [
        ("requirements", "_state/status.yaml", "requirements/_state/status.yaml"),
        ("requirements", "_state/custom.txt", "requirements/_state/custom.txt"),
        ("requirements", "tech.md", "requirements/tech.md"),
        ("requirements", "architecture.png", "requirements/architecture.png"),
        ("business", "deltas/a.md", "business/deltas/a.md"),
        ("business", "execute-slice.yaml", "business/execute-slice.yaml"),
        ("business", "raw-history/x/y.yaml", "business/_state/raw-history/x/y.yaml"),
    ],
)
def test_route_area(area: str, name: str, expected: str) -> None:
    assert "/".join(routes.route_area(tuple(name.split("/")), area)) == expected


# --- workspace helpers for the new layout -------------------------------------


def test_find_rrr_status_prefers_the_newest_location(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    oldest = _write(docs / "rrr-status.yaml", "track: '0.1'\n")
    assert vp.find_rrr_status_path(docs) == oldest
    older = _write(docs / "rr" / "rrr-status.yaml", "track: '0.2'\n")
    assert vp.find_rrr_status_path(docs) == older
    current = _write(docs / "rr" / "status.yaml", "track: '0.3'\n")
    assert vp.find_rrr_status_path(docs) == current
    assert vp.current_track(docs) == "0.3"
