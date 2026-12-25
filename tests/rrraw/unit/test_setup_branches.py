"""Unit tests for validate_planning_script.setup error and edge branches."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from validate_planning_script import setup as setup_mod
from validate_planning_script import workspace as ws
from validate_planning_script.models import Issue


def test_parse_agent_config_missing_fence() -> None:
    with pytest.raises(ValueError, match="missing injection yaml fence"):
        setup_mod.parse_agent_config("no fence here")


def test_parse_agent_config_injection_not_mapping() -> None:
    text = """\
```yaml
injection: not-a-mapping
```
"""
    with pytest.raises(ValueError, match="injection must be a mapping"):
        setup_mod.parse_agent_config(text)


def test_parse_agent_config_invalid_version() -> None:
    text = """\
```yaml
injection:
  version: zero
  load_line: "load docs/plans"
```
"""
    with pytest.raises(ValueError, match="version must be a positive int"):
        setup_mod.parse_agent_config(text)


def test_setup_plans_directory_when_path_is_file(tmp_path: Path) -> None:
    blocker = tmp_path / "plans"
    blocker.write_text("not a dir", encoding="utf-8")
    status, message = setup_mod.setup_plans_directory(blocker, tmp_path)
    assert status == "failed"
    assert "is a file" in message


def test_setup_plans_directory_exists(tmp_path: Path) -> None:
    plans = tmp_path / "docs" / "discovery"
    plans.mkdir(parents=True)
    status, message = setup_mod.setup_plans_directory(plans, tmp_path)
    assert status == "ok"
    assert message == "exists"


def test_setup_root_sot_no_files(tmp_path: Path) -> None:
    status, message = setup_mod.setup_root_sot(tmp_path, "load line")
    assert status == "ok"
    assert message == "no root SoT files"


def test_setup_agent_plan_overwrites_mismatch(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    rr = docs / "rr"
    rr.mkdir(parents=True)
    body = "# Planning pairing\n\nTemplate body.\n"
    (rr / "agent.plan.md").write_text("# stale\n", encoding="utf-8")
    status, message = setup_mod.setup_agent_plan(docs, body)
    assert status == "fixed"
    assert message == "overwrote to template"
    assert (rr / "agent.plan.md").read_text(encoding="utf-8") == body


def test_setup_status_invalid_yaml(tmp_path: Path) -> None:
    plans = tmp_path / "plans"
    plans.mkdir()
    (plans / "status.yaml").write_text("not: [valid", encoding="utf-8")
    status, message = setup_mod.setup_status(plans, 1)
    assert status == "failed"
    assert "status.yaml" in message.lower() or "mapping" in message.lower()


def test_setup_cascade_format_not_directory(tmp_path: Path) -> None:
    blocker = tmp_path / "plans"
    blocker.write_text("file", encoding="utf-8")
    status, message = setup_mod.setup_cascade_format(blocker)
    assert status == "failed"
    assert "not a directory" in message


def test_setup_cascade_format_fails_when_blockquote_remains(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    phase = tmp_path / "discovery"
    phase.mkdir()
    (phase / "brd.md").write_text(
        "---\n"
        "doc_type: brd\n"
        'track: "0.1"\n'
        'doc_rev: "?"\n'
        "pins: {}\n"
        "created: 2026-01-01T00:00:00Z\n"
        "---\n\n"
        "### BRD-1: Title\n"
        "_parent_: — | _kind_: leaf | _spec_: draft | _moscow_: Must | "
        "_rationale_: r-001\n\n"
        "> Stale body\n",
        encoding="utf-8",
    )

    def _noop_rewrite(planning_dir: Path, *, empty_ok: bool = False) -> list:
        return []

    monkeypatch.setattr(setup_mod, "rewrite_planning_dir", _noop_rewrite)
    status, message = setup_mod.setup_cascade_format(phase)
    assert status == "failed"
    assert "blockquote" in message.lower()


def test_setup_cascade_versioning_yaml_read_error(tmp_path: Path) -> None:
    plans = tmp_path / "plans"
    plans.mkdir()
    (plans / "executive-summary.md").write_text(
        "---\nversion: [unclosed\n---\n# Body\n", encoding="utf-8"
    )
    status, message = setup_mod.setup_cascade_versioning(plans)
    assert status == "failed"
    assert "executive-summary.md" in message


def test_sync_agent_injection_parse_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    docs = tmp_path / "docs"
    rr = docs / "rr"
    rr.mkdir(parents=True)
    (rr / "rrr-status.yaml").write_text("track: 0.1\n", encoding="utf-8")

    def _broken() -> tuple[int, str, str]:
        raise ValueError("broken config")

    monkeypatch.setattr(setup_mod, "parse_agent_config", _broken)
    issues = setup_mod.sync_agent_injection(docs, tmp_path, force=True)
    assert len(issues) == 1
    assert issues[0].code == "HAND_BUMP"


def test_run_setup_docs_outside_repo(tmp_path: Path, capsys: object) -> None:
    outside = tmp_path / "outside" / "docs"
    outside.mkdir(parents=True)
    repo = tmp_path / "repo"
    repo.mkdir()
    code = setup_mod.run_setup(outside, repo)
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert code == 1
    assert "outside repo root" in captured.out


_VERSION = 7
_FENCE_OK = """\
```yaml
injection:
  version: 7
  load_line: "  load docs/rr/agent.plan.md  "
```
"""


def _boom_oserror(*_args: Any, **_kwargs: Any) -> None:
    raise OSError("disk full")


def _parse_rows(out: str) -> dict[str, tuple[str, str]]:
    rows: dict[str, tuple[str, str]] = {}
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            rows[parts[0]] = (parts[1], parts[2])
    return rows


# --- parse_agent_config -------------------------------------------------


def test_parse_agent_config_fence_without_injection_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The production fence regex only matches `injection:` blocks, so widen it
    # to reach the payload-shape guard.
    monkeypatch.setattr(
        setup_mod,
        "INJECTION_FENCE_RE",
        re.compile(r"```yaml\n(.*?)\n```", re.DOTALL),
    )
    with pytest.raises(ValueError, match="must contain injection:"):
        setup_mod.parse_agent_config("```yaml\nother: 1\n```\n")


@pytest.mark.parametrize("load_line", ['""', '"   "', "5"])
def test_parse_agent_config_invalid_load_line(load_line: str) -> None:
    text = f"```yaml\ninjection:\n  version: 1\n  load_line: {load_line}\n```\n"
    with pytest.raises(ValueError, match="load_line must be a non-empty string"):
        setup_mod.parse_agent_config(text)


def test_parse_agent_config_template_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(setup_mod, "AGENT_PLAN_TEMPLATE_PATH", tmp_path / "absent.md")
    with pytest.raises(ValueError, match=r"missing agent\.plan\.md template"):
        setup_mod.parse_agent_config(_FENCE_OK)


def test_parse_agent_config_template_empty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    template = tmp_path / "agent.plan.md"
    template.write_text("  \n\n", encoding="utf-8")
    monkeypatch.setattr(setup_mod, "AGENT_PLAN_TEMPLATE_PATH", template)
    with pytest.raises(ValueError, match="template is empty"):
        setup_mod.parse_agent_config(_FENCE_OK)


def test_parse_agent_config_returns_stripped_load_line_and_template(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    template = tmp_path / "agent.plan.md"
    template.write_text("# Body\n", encoding="utf-8")
    monkeypatch.setattr(setup_mod, "AGENT_PLAN_TEMPLATE_PATH", template)
    version, load_line, body = setup_mod.parse_agent_config(_FENCE_OK)
    assert (version, load_line, body) == (
        _VERSION,
        "load docs/rr/agent.plan.md",
        "# Body\n",
    )


# --- emit_agent_plan / sync_root_sot -----------------------------------


def test_emit_agent_plan_appends_trailing_newline(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    path = setup_mod.emit_agent_plan(docs, body="no newline")
    assert path == (docs / "rr" / "agent.plan.md").resolve()
    assert path.read_text(encoding="utf-8") == "no newline\n"


def test_emit_agent_plan_accepts_rr_dir_as_docs(tmp_path: Path) -> None:
    rr = tmp_path / "docs" / "rr"
    path = setup_mod.emit_agent_plan(rr, body="body\n")
    assert path.parent == rr.resolve()
    assert not (rr / "rr").exists()


def test_sync_root_sot_adds_newline_before_load_line(tmp_path: Path) -> None:
    sot = tmp_path / "CLAUDE.md"
    sot.write_text("# Project", encoding="utf-8")
    updated = setup_mod.sync_root_sot(tmp_path, "  LOAD ME  ")
    assert updated == [sot]
    assert sot.read_text(encoding="utf-8") == "# Project\nLOAD ME\n"


def test_sync_root_sot_skips_file_already_containing_line(tmp_path: Path) -> None:
    sot = tmp_path / "AGENTS.md"
    sot.write_text("intro\nLOAD ME\n", encoding="utf-8")
    assert setup_mod.sync_root_sot(tmp_path, "LOAD ME") == []
    assert sot.read_text(encoding="utf-8") == "intro\nLOAD ME\n"


# --- sync_agent_injection ----------------------------------------------


def test_sync_agent_injection_noop_when_not_forced_and_no_state(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "CLAUDE.md").write_text("# P\n", encoding="utf-8")
    assert setup_mod.sync_agent_injection(docs, tmp_path) == []
    assert not (docs / "rr").exists()
    assert (tmp_path / "CLAUDE.md").read_text(encoding="utf-8") == "# P\n"


def test_sync_agent_injection_returns_load_issues_for_corrupt_status(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    rr = docs / "rr"
    rr.mkdir(parents=True)
    status = rr / "rrr-status.yaml"
    status.write_text("not: [valid", encoding="utf-8")
    issues = setup_mod.sync_agent_injection(docs, tmp_path)
    assert [issue.code for issue in issues] == ["HAND_BUMP"]
    assert "rrr-status.yaml" in issues[0].message
    assert status.read_text(encoding="utf-8") == "not: [valid"


def test_sync_agent_injection_bumps_stale_config_version(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    rr = docs / "rr"
    rr.mkdir(parents=True)
    status = rr / "rrr-status.yaml"
    status.write_text("claude_config_version: 0\n", encoding="utf-8")
    version = setup_mod.parse_agent_config()[0]
    assert setup_mod.sync_agent_injection(docs, tmp_path) == []
    assert yaml.safe_load(status.read_text(encoding="utf-8")) == {
        "claude_config_version": version
    }
    assert (rr / "agent.plan.md").is_file()


# --- setup_mkdir / setup_agent_plan ------------------------------------


def test_setup_mkdir_creates_missing_directory(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b"
    assert setup_mod.setup_mkdir(target, tmp_path) == ("created", "mkdir")
    assert target.is_dir()


def test_setup_mkdir_value_error_outside_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside"
    status, message = setup_mod.setup_mkdir(outside, repo)
    assert status == "failed"
    assert "outside repo root" in message
    assert not outside.exists()


def test_setup_mkdir_oserror_reports_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Path, "mkdir", _boom_oserror)
    status, message = setup_mod.setup_mkdir(tmp_path / "new", tmp_path)
    assert (status, message) == ("failed", "disk full")


def test_setup_agent_plan_create_oserror_reports_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(setup_mod, "emit_agent_plan", _boom_oserror)
    assert setup_mod.setup_agent_plan(tmp_path / "docs", "body") == (
        "failed",
        "disk full",
    )


def test_setup_agent_plan_overwrite_oserror_reports_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    docs = tmp_path / "docs"
    (docs / "rr").mkdir(parents=True)
    plan = docs / "rr" / "agent.plan.md"
    plan.write_text("# stale\n", encoding="utf-8")
    monkeypatch.setattr(setup_mod, "emit_agent_plan", _boom_oserror)
    assert setup_mod.setup_agent_plan(docs, "body") == ("failed", "disk full")
    assert plan.read_text(encoding="utf-8") == "# stale\n"


def test_setup_agent_plan_matching_body_without_newline_is_ok(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    (docs / "rr").mkdir(parents=True)
    (docs / "rr" / "agent.plan.md").write_text("body\n", encoding="utf-8")
    assert setup_mod.setup_agent_plan(docs, "body") == ("ok", "matches template")


# --- setup_rrr_status --------------------------------------------------


def test_setup_rrr_status_adopts_legacy_docs_level_file(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    legacy = docs / "rrr-status.yaml"
    legacy.write_text("track: '0.1'\n", encoding="utf-8")
    status, message = setup_mod.setup_rrr_status(docs, _VERSION)
    assert (status, message) == ("fixed", "filled missing keys")
    assert (
        yaml.safe_load(legacy.read_text(encoding="utf-8"))["claude_config_version"]
        == _VERSION
    )
    assert not (docs / "rr" / "rrr-status.yaml").exists()


def test_setup_rrr_status_invalid_yaml_fails_with_load_message(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    (docs / "rr").mkdir(parents=True)
    (docs / "rr" / "rrr-status.yaml").write_text("- a\n- b\n", encoding="utf-8")
    status, message = setup_mod.setup_rrr_status(docs, _VERSION)
    assert status == "failed"
    assert message == "rrr-status.yaml must be a mapping"


def test_setup_rrr_status_fills_missing_keys(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    (docs / "rr").mkdir(parents=True)
    path = docs / "rr" / "rrr-status.yaml"
    path.write_text("phase: plan\n", encoding="utf-8")
    assert setup_mod.setup_rrr_status(docs, _VERSION) == (
        "fixed",
        "filled missing keys",
    )
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert data["phase"] == "plan"
    assert data["claude_config_version"] == _VERSION
    assert "discovery_complete" in data


def test_setup_rrr_status_complete_is_ok(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    (docs / "rr").mkdir(parents=True)
    path = docs / "rr" / "rrr-status.yaml"
    ws.write_status_yaml(path, ws.default_rrr_status(_VERSION))
    before = path.read_text(encoding="utf-8")
    assert setup_mod.setup_rrr_status(docs, _VERSION) == ("ok", "complete")
    assert path.read_text(encoding="utf-8") == before


def test_setup_rrr_status_create_oserror_reports_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    monkeypatch.setattr(setup_mod, "write_status_yaml", _boom_oserror)
    assert setup_mod.setup_rrr_status(docs, _VERSION) == ("failed", "disk full")
    assert not (docs / "rr" / "rrr-status.yaml").exists()


# --- setup_status ------------------------------------------------------


def test_setup_status_create_oserror_reports_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    phase = tmp_path / "plan"
    phase.mkdir()
    monkeypatch.setattr(setup_mod, "write_status_yaml", _boom_oserror)
    assert setup_mod.setup_status(phase, _VERSION) == ("failed", "disk full")
    assert not (phase / "status.yaml").exists()


def test_setup_status_payload_change_recomputes_mint_hash(tmp_path: Path) -> None:
    phase = tmp_path / "discovery"
    phase.mkdir()
    data = ws.default_unfrozen_status(_VERSION, stems=ws.AREA_STEMS["business"])
    del data["next"]
    data["mint_hash"] = "sha256:stale"
    ws.write_status_yaml(phase / "status.yaml", data)
    status, _ = setup_mod.setup_status(phase, _VERSION, stems=ws.AREA_STEMS["business"])
    assert status == "fixed"
    reloaded = yaml.safe_load((phase / "status.yaml").read_text(encoding="utf-8"))
    assert reloaded["mint_hash"] == ws.compute_mint_hash(reloaded)
    assert reloaded["mint_hash"] != "sha256:stale"


def test_setup_status_meta_only_change_keeps_existing_mint_hash(
    tmp_path: Path,
) -> None:
    phase = tmp_path / "discovery"
    phase.mkdir()
    data = ws.default_unfrozen_status(_VERSION, stems=ws.AREA_STEMS["business"])
    del data["challenge"]
    data["mint_hash"] = "sha256:recorded"
    ws.write_status_yaml(phase / "status.yaml", data)
    status, _ = setup_mod.setup_status(phase, _VERSION, stems=ws.AREA_STEMS["business"])
    assert status == "fixed"
    reloaded = yaml.safe_load((phase / "status.yaml").read_text(encoding="utf-8"))
    assert reloaded["mint_hash"] == "sha256:recorded"
    assert reloaded["challenge"] == {}


# --- setup_cascade_format ---------------------------------------------


def _write_exec_summary(phase: Path) -> Path:
    phase.mkdir(parents=True, exist_ok=True)
    doc = phase / "executive-summary.md"
    doc.write_text(
        "---\n"
        "doc_type: executive-summary\n"
        'track: "0.1"\n'
        'doc_rev: "?"\n'
        "pins: {}\n"
        "created: 2026-01-01T00:00:00Z\n"
        "---\n\n"
        "# Exec summary\n",
        encoding="utf-8",
    )
    return doc


def test_setup_cascade_format_no_docs_is_ok(tmp_path: Path) -> None:
    phase = tmp_path / "discovery"
    phase.mkdir()
    assert setup_mod.setup_cascade_format(phase) == ("ok", "no cascade docs")


def test_setup_cascade_format_rewrite_errors_fail_with_joined_messages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    phase = tmp_path / "discovery"
    _write_exec_summary(phase)

    def _errors(planning_dir: Path, *, empty_ok: bool = False) -> list[Issue]:
        return [
            Issue.error("X", "first problem"),
            Issue.warn("W", "ignored warning"),
            Issue.error("Y", "second problem"),
        ]

    monkeypatch.setattr(setup_mod, "rewrite_planning_dir", _errors)
    assert setup_mod.setup_cascade_format(phase) == (
        "failed",
        "first problem; second problem",
    )


def test_setup_cascade_format_reports_fixed_when_bytes_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    phase = tmp_path / "discovery"
    doc = _write_exec_summary(phase)

    def _rewrite(planning_dir: Path, *, empty_ok: bool = False) -> list[Issue]:
        doc.write_text(doc.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        return []

    monkeypatch.setattr(setup_mod, "rewrite_planning_dir", _rewrite)
    status, message = setup_mod.setup_cascade_format(phase)
    assert status == "fixed"
    assert "canonical md" in message


def test_setup_cascade_format_unchanged_bytes_is_ok(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    phase = tmp_path / "discovery"
    _write_exec_summary(phase)
    monkeypatch.setattr(setup_mod, "rewrite_planning_dir", lambda *_a, **_k: [])
    assert setup_mod.setup_cascade_format(phase) == ("ok", "already canonical")


# --- setup_cascade_versioning / merge ---------------------------------


def test_setup_cascade_versioning_not_a_directory(tmp_path: Path) -> None:
    blocker = tmp_path / "plans"
    blocker.write_text("file", encoding="utf-8")
    status, message = setup_mod.setup_cascade_versioning(blocker)
    assert status == "failed"
    assert "not a directory" in message


def test_setup_cascade_versioning_created_inserts_frontmatter(tmp_path: Path) -> None:
    phase = tmp_path / "discovery"
    phase.mkdir()
    doc = phase / "executive-summary.md"
    doc.write_text("# Exec summary\n", encoding="utf-8")
    assert setup_mod.setup_cascade_versioning(phase) == (
        "created",
        "inserted track/doc_rev/pins/created",
    )
    fm = ws.parse_frontmatter(doc.read_text(encoding="utf-8"))
    assert fm["doc_type"] == "executive-summary"
    assert str(fm["track"]) == "0.1"


def test_merge_cascade_outcomes_joins_failed_messages() -> None:
    outcomes = [("failed", "a broke"), ("fixed", "x"), ("failed", "b broke")]
    assert setup_mod._merge_cascade_outcomes(outcomes) == ("failed", "a broke; b broke")


def test_merge_cascade_outcomes_prefers_fixed_over_created() -> None:
    outcomes = [("created", "c"), ("fixed", "f")]
    assert setup_mod._merge_cascade_outcomes(outcomes) == (
        "fixed",
        "rewrote or aligned cascade docs",
    )


def test_merge_cascade_outcomes_created() -> None:
    outcomes = [("ok", "already canonical"), ("created", "c")]
    assert setup_mod._merge_cascade_outcomes(outcomes) == (
        "created",
        "inserted track/doc_rev/pins/created",
    )


def test_merge_cascade_outcomes_no_docs_vs_canonical() -> None:
    no_docs = [("ok", "no cascade docs"), ("ok", "no cascade docs")]
    mixed = [("ok", "no cascade docs"), ("ok", "already canonical")]
    assert setup_mod._merge_cascade_outcomes(no_docs) == ("ok", "no cascade docs")
    assert setup_mod._merge_cascade_outcomes(mixed) == ("ok", "already canonical")


# --- run_setup ---------------------------------------------------------


def test_run_setup_agent_config_error_fails_five_sections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def _broken() -> tuple[int, str, str]:
        raise ValueError("config exploded")

    monkeypatch.setattr(setup_mod, "parse_agent_config", _broken)
    code = setup_mod.run_setup(tmp_path / "docs", tmp_path)
    rows = _parse_rows(capsys.readouterr().out)
    failed = {name for name, (status, _) in rows.items() if status == "failed"}
    assert code == 1
    assert failed == {
        "root SoT load line",
        "agent.plan.md",
        "summary status.yaml",
        "business status.yaml",
        "requirements status.yaml",
    }
    assert all(rows[name][1] == "config exploded" for name in failed)


def test_run_setup_any_failed_section_exits_nonzero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rr = tmp_path / "docs" / "rr"
    rr.mkdir(parents=True)
    (rr / "tasks").write_text("blocker", encoding="utf-8")
    code = setup_mod.run_setup(tmp_path / "docs", tmp_path)
    rows = _parse_rows(capsys.readouterr().out)
    assert code == 1
    assert rows["tasks directory"][0] == "failed"
    assert [n for n, (s, _) in rows.items() if s == "failed"] == ["tasks directory"]
