"""Security/resource-cap tests for auto_learn_script.store (session scratch)."""

from __future__ import annotations

import builtins
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from auto_learn_script import store
from auto_learn_script.constants import (
    EVENTS_NAME,
    ORPHAN_TTL_DAYS,
    SCRATCH_REL,
    STATE_NAME,
)


def _all_files(root: Path) -> set[Path]:
    return {p for p in root.rglob("*") if p.is_file() or p.is_symlink()}


def _make_session(tmp_path: Path) -> Path:
    session = tmp_path / "session"
    session.mkdir()
    return session


def _open_failing_on(monkeypatch: pytest.MonkeyPatch, flag: str) -> None:
    """Make store's open() raise OSError for modes containing `flag`."""
    real_open = builtins.open

    def fake_open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if flag in mode:
            raise PermissionError("denied")
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(store, "open", fake_open, raising=False)


# --- session_dir -----------------------------------------------------------


def test_session_dir_hostile_id_stays_under_scratch_root(tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    (tmp_path / "etc").mkdir()

    path = store.session_dir(ws, "../../etc")

    assert path.parent == ws / SCRATCH_REL
    assert path.name == "______etc"
    assert path.resolve().is_relative_to((ws / SCRATCH_REL).resolve())


def test_session_dir_sanitizes_non_alnum_but_keeps_dash_underscore(
    tmp_path: Path,
) -> None:
    assert store.session_dir(tmp_path, "a b!c/d-e_f").name == "a_b_c_d-e_f"


def test_session_dir_empty_id_becomes_unknown(tmp_path: Path) -> None:
    assert store.session_dir(tmp_path, "").name == "unknown"


def test_session_dir_caps_name_at_128_chars(tmp_path: Path) -> None:
    name = store.session_dir(tmp_path, "a" * 300).name

    assert name == "a" * 128


def test_hostile_session_id_writes_nothing_outside_scratch_root(
    tmp_path: Path,
) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    decoy = tmp_path / "etc"
    decoy.mkdir()

    session = store.ensure_session(ws, "../../../etc")
    assert session is not None
    assert store.save_state(session, {"k": 1}) is True
    assert store.append_event(session, {"e": 1}) is True

    scratch = (ws / SCRATCH_REL).resolve()
    assert list(decoy.iterdir()) == []
    written = _all_files(tmp_path)
    assert written
    assert all(f.resolve().is_relative_to(scratch) for f in written)


# --- _session_file ---------------------------------------------------------


@pytest.mark.parametrize(
    "name",
    ["evil.txt", "../events.jsonl", "sub/events.jsonl", "", "state.json.bak"],
    ids=["other-name", "parent-traversal", "subdir", "empty", "suffix"],
)
def test_session_file_rejects_names_outside_allowlist(
    tmp_path: Path, name: str
) -> None:
    session = _make_session(tmp_path)

    assert store._session_file(session, name) is None


@pytest.mark.parametrize("name", [EVENTS_NAME, STATE_NAME])
def test_session_file_returns_resolved_path_for_allowed_names(
    tmp_path: Path, name: str
) -> None:
    session = _make_session(tmp_path)

    result = store._session_file(session, name)

    assert result == Path(os.path.realpath(session)) / name


def test_session_file_returns_none_when_realpath_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _make_session(tmp_path)

    def boom(_path: object) -> str:
        raise OSError("realpath failed")

    monkeypatch.setattr(store.os.path, "realpath", boom)

    assert store._session_file(session, EVENTS_NAME) is None


def test_session_file_rejects_symlink_escaping_session_root(tmp_path: Path) -> None:
    session = _make_session(tmp_path)
    outside = tmp_path / "outside.jsonl"
    outside.write_text("orig\n", encoding="utf-8")
    (session / EVENTS_NAME).symlink_to(outside)

    assert store._session_file(session, EVENTS_NAME) is None


def test_session_file_rejects_symlink_into_nested_subdir(tmp_path: Path) -> None:
    session = _make_session(tmp_path)
    nested = session / "sub"
    nested.mkdir()
    (nested / "real.jsonl").write_text("orig\n", encoding="utf-8")
    (session / EVENTS_NAME).symlink_to(nested / "real.jsonl")

    # Inside the root by prefix, but parent != root.
    assert store._session_file(session, EVENTS_NAME) is None


def test_symlinked_files_are_never_written_or_read(tmp_path: Path) -> None:
    session = _make_session(tmp_path)
    outside_events = tmp_path / "outside_events.jsonl"
    outside_state = tmp_path / "outside_state.json"
    outside_events.write_text('{"leak": true}\n', encoding="utf-8")
    outside_state.write_text("orig", encoding="utf-8")
    (session / EVENTS_NAME).symlink_to(outside_events)
    (session / STATE_NAME).symlink_to(outside_state)

    assert store.append_event(session, {"a": 1}) is False
    assert store.save_state(session, {"a": 1}) is False
    assert store.load_events(session) == []

    assert outside_events.read_text(encoding="utf-8") == '{"leak": true}\n'
    assert outside_state.read_text(encoding="utf-8") == "orig"


# --- ensure_session --------------------------------------------------------


def test_ensure_session_creates_directory(tmp_path: Path) -> None:
    path = store.ensure_session(tmp_path, "abc")

    assert path == tmp_path / SCRATCH_REL / "abc"
    assert path.is_dir()


def test_ensure_session_returns_none_when_mkdir_fails(tmp_path: Path) -> None:
    blocker = tmp_path / "ws-file"
    blocker.write_text("not a dir", encoding="utf-8")

    assert store.ensure_session(blocker, "abc") is None


def test_ensure_session_rejects_symlink_escape(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    scratch = tmp_path / "ws" / SCRATCH_REL
    scratch.mkdir(parents=True)
    (scratch / "abc").symlink_to(outside, target_is_directory=True)

    assert store.ensure_session(tmp_path / "ws", "abc") is None


def test_ensure_session_returns_none_when_realpath_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(_p: object) -> str:
        raise OSError("realpath")

    monkeypatch.setattr(store.os.path, "realpath", boom)

    assert store.ensure_session(tmp_path, "abc") is None


# --- save_state / append_event failure paths ------------------------------


def test_save_state_and_append_event_false_when_session_file_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _make_session(tmp_path)
    monkeypatch.setattr(store, "_session_file", lambda *_a, **_k: None)

    assert store.save_state(session, {"a": 1}) is False
    assert store.append_event(session, {"a": 1}) is False
    assert _all_files(tmp_path) == set()


def test_save_state_false_on_write_oserror(tmp_path: Path) -> None:
    session = _make_session(tmp_path)
    (session / STATE_NAME).mkdir()  # open(..., "w") on a directory fails

    assert store.save_state(session, {"a": 1}) is False


def test_append_event_false_on_write_oserror(tmp_path: Path) -> None:
    session = _make_session(tmp_path)
    (session / EVENTS_NAME).mkdir()

    assert store.append_event(session, {"a": 1}) is False


def test_save_state_and_append_event_false_when_session_missing(
    tmp_path: Path,
) -> None:
    missing = tmp_path / "does-not-exist"

    assert store.save_state(missing, {"a": 1}) is False
    assert store.append_event(missing, {"a": 1}) is False
    assert not missing.exists()


def test_save_state_and_append_event_round_trip(tmp_path: Path) -> None:
    session = _make_session(tmp_path)

    assert store.save_state(session, {"bound_skill": "x"}) is True
    assert store.append_event(session, {"n": 1}) is True
    assert store.append_event(session, {"n": 2}) is True

    assert store.load_state(session)["bound_skill"] == "x"
    assert store.load_events(session) == [{"n": 1}, {"n": 2}]


# --- _trim_events ----------------------------------------------------------


def test_trim_events_drops_oldest_lines_over_byte_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _make_session(tmp_path)
    budget = 120
    monkeypatch.setattr(store, "MAX_EVENTS_BYTES", budget)

    for i in range(20):
        assert store.append_event(session, {"n": i, "pad": "x" * 10}) is True

    events_file = session / EVENTS_NAME
    assert events_file.stat().st_size <= budget
    rows = store.load_events(session)
    nums = [r["n"] for r in rows]
    assert nums[-1] == 19  # newest retained
    assert 0 not in nums  # oldest dropped
    assert nums == list(range(nums[0], 20))  # contiguous newest suffix


def test_trim_events_enforces_line_count_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _make_session(tmp_path)
    monkeypatch.setattr(store, "MAX_EVENTS", 3)

    for i in range(7):
        store.append_event(session, {"n": i})

    assert [r["n"] for r in store.load_events(session)] == [4, 5, 6]


def test_trim_events_noop_when_under_both_caps(tmp_path: Path) -> None:
    session = _make_session(tmp_path)
    store.append_event(session, {"n": 1})
    before = (session / EVENTS_NAME).read_bytes()

    assert store._trim_events(session) is True
    assert (session / EVENTS_NAME).read_bytes() == before


def test_trim_events_single_oversized_event_empties_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _make_session(tmp_path)
    monkeypatch.setattr(store, "MAX_EVENTS_BYTES", 5)

    assert store.append_event(session, {"big": "y" * 50}) is True

    assert (session / EVENTS_NAME).read_text(encoding="utf-8") == ""


def test_trim_events_false_when_session_file_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(store, "_session_file", lambda *_a, **_k: None)

    assert store._trim_events(_make_session(tmp_path)) is False


def test_trim_events_false_on_read_oserror(tmp_path: Path) -> None:
    session = _make_session(tmp_path)
    (session / EVENTS_NAME).mkdir()  # open(..., "r") on a directory fails

    assert store._trim_events(session) is False


def test_trim_events_false_on_write_oserror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _make_session(tmp_path)
    events_file = session / EVENTS_NAME
    original = "".join(json.dumps({"n": i}) + "\n" for i in range(5))
    events_file.write_text(original, encoding="utf-8")
    monkeypatch.setattr(store, "MAX_EVENTS", 2)
    _open_failing_on(monkeypatch, "w")

    assert store._trim_events(session) is False
    assert events_file.read_text(encoding="utf-8") == original


# --- load_events -----------------------------------------------------------


def test_load_events_skips_corrupt_blank_and_non_dict_rows(tmp_path: Path) -> None:
    session = _make_session(tmp_path)
    (session / EVENTS_NAME).write_text(
        '{"ok": 1}\nnot json\n\n   \n[1, 2]\n"string"\n3\nnull\n{"ok": 2}\n',
        encoding="utf-8",
    )

    assert store.load_events(session) == [{"ok": 1}, {"ok": 2}]


def test_load_events_missing_file_returns_empty(tmp_path: Path) -> None:
    assert store.load_events(_make_session(tmp_path)) == []


def test_load_events_read_oserror_returns_empty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _make_session(tmp_path)
    (session / EVENTS_NAME).write_text('{"ok": 1}\n', encoding="utf-8")
    _open_failing_on(monkeypatch, "r")

    assert store.load_events(session) == []


# --- purge_orphans ---------------------------------------------------------

_NOW = 2_000_000_000.0
_TTL_S = ORPHAN_TTL_DAYS * 86400


def _scratch(ws: Path) -> Path:
    root = ws / SCRATCH_REL
    root.mkdir(parents=True)
    return root


def _aged_dir(root: Path, name: str, age_s: float) -> Path:
    d = root / name
    d.mkdir()
    os.utime(d, (_NOW - age_s, _NOW - age_s))
    return d


@pytest.fixture
def frozen_time(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(store, "time", SimpleNamespace(time=lambda: _NOW))


def test_purge_orphans_missing_root_returns_zero(tmp_path: Path) -> None:
    assert store.purge_orphans(tmp_path) == 0


def test_purge_orphans_ttl_boundary(tmp_path: Path, frozen_time: None) -> None:
    root = _scratch(tmp_path)
    just_inside = _aged_dir(root, "inside", _TTL_S - 10)
    exactly_at = _aged_dir(root, "at-cutoff", _TTL_S)
    just_outside = _aged_dir(root, "outside", _TTL_S + 10)

    removed = store.purge_orphans(tmp_path)

    assert removed == 1
    assert just_inside.exists()
    assert exactly_at.exists()  # mtime < cutoff is strict
    assert not just_outside.exists()


def test_purge_orphans_respects_custom_ttl(tmp_path: Path, frozen_time: None) -> None:
    root = _scratch(tmp_path)
    old = _aged_dir(root, "old", 2 * 86400 + 10)
    fresh = _aged_dir(root, "fresh", 86400)

    assert store.purge_orphans(tmp_path, ttl_days=2) == 1
    assert not old.exists()
    assert fresh.exists()


def test_purge_orphans_skips_non_directory_children(
    tmp_path: Path, frozen_time: None
) -> None:
    root = _scratch(tmp_path)
    stray = root / "stray.txt"
    stray.write_text("x", encoding="utf-8")
    os.utime(stray, (_NOW - _TTL_S * 3, _NOW - _TTL_S * 3))

    assert store.purge_orphans(tmp_path) == 0
    assert stray.exists()


def test_purge_orphans_iterdir_oserror_returns_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _scratch(tmp_path)
    old = _aged_dir(root, "old", _TTL_S * 3)

    def boom(self: Path) -> Any:
        raise OSError("iterdir failed")

    monkeypatch.setattr(Path, "iterdir", boom)

    assert store.purge_orphans(tmp_path) == 0
    assert old.exists()


def test_purge_orphans_stat_oserror_skips_child_and_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, frozen_time: None
) -> None:
    root = _scratch(tmp_path)
    old = _aged_dir(root, "old", _TTL_S + 10)

    class BrokenChild:
        def is_dir(self) -> bool:
            return True

        def stat(self) -> Any:
            raise OSError("stat failed")

    monkeypatch.setattr(Path, "iterdir", lambda self: iter([BrokenChild(), old]))

    assert store.purge_orphans(tmp_path) == 1
    assert not old.exists()
