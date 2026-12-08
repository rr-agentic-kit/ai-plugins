"""Unit tests for static.skills.no-ref-skill-basename."""

from __future__ import annotations

from pathlib import Path

import pytest
from audit_static.models import AuditContext
from audit_static.runners.skill_refs import run_skill_refs

from conftest import result_by_id

SKILL = "skills/s/SKILL.md"


def _ctx(root: Path, rel: str, text: str) -> AuditContext:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    loaded = AuditContext.load(root, rel)
    assert isinstance(loaded, AuditContext), loaded
    return loaded


def _skill_doc() -> str:
    return (
        "---\nname: s\ndescription: d\n---\n\n"
        "# T\n\n## Purpose\n\np\n\n## When to use\n\nw\n\n## Procedure\n\nx\n"
    )


def test_no_ref_skill_basename_passes_with_skill_design(tmp_path: Path) -> None:
    _ctx(tmp_path, SKILL, _skill_doc())
    ref = tmp_path / "skills/s/refs/design/skill-design.md"
    ref.parent.mkdir(parents=True, exist_ok=True)
    ref.write_text("# Skill design\n", encoding="utf-8")
    ctx = AuditContext.load(tmp_path, SKILL)
    assert isinstance(ctx, AuditContext)
    row = result_by_id(run_skill_refs(ctx), "static.skills.no-ref-skill-basename")
    assert row["result"] == "PASS"


def test_no_ref_skill_basename_fails_on_refs_skill_md(tmp_path: Path) -> None:
    _ctx(tmp_path, SKILL, _skill_doc())
    ref = tmp_path / "skills/s/refs/design/skill.md"
    ref.parent.mkdir(parents=True, exist_ok=True)
    ref.write_text("# Skill design\n", encoding="utf-8")
    ctx = AuditContext.load(tmp_path, SKILL)
    assert isinstance(ctx, AuditContext)
    row = result_by_id(run_skill_refs(ctx), "static.skills.no-ref-skill-basename")
    assert row["result"] == "FAIL"
    assert "refs/design/skill.md" in row["evidence"]


@pytest.mark.parametrize("basename", ["SKILL.md", "Skill.md"])
def test_no_ref_skill_basename_case_fold(tmp_path: Path, basename: str) -> None:
    _ctx(tmp_path, SKILL, _skill_doc())
    ref = tmp_path / "skills/s/refs" / basename
    ref.parent.mkdir(parents=True, exist_ok=True)
    ref.write_text("# nested\n", encoding="utf-8")
    ctx = AuditContext.load(tmp_path, SKILL)
    assert isinstance(ctx, AuditContext)
    row = result_by_id(run_skill_refs(ctx), "static.skills.no-ref-skill-basename")
    assert row["result"] == "FAIL"


def test_no_ref_skill_basename_skipped_for_non_skill(tmp_path: Path) -> None:
    path = tmp_path / "commands/c.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\nname: c\ndescription: d\n---\n\n# T\n", encoding="utf-8")
    ctx = AuditContext.load(tmp_path, "commands/c.md")
    assert isinstance(ctx, AuditContext)
    assert run_skill_refs(ctx) == []
