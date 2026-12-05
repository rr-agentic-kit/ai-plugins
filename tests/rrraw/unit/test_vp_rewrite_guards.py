"""Path-injection guards and fallback branches in validate_planning_script.rewrite."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import validate_planning_script.workspace as workspace_mod
from validate_planning_script import rewrite
from validate_planning_script.constants import DOC_STEMS, EM_DASH
from validate_planning_script.models import Issue, Item


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    return repo


def _plan_dir(repo: Path) -> Path:
    plan = repo / "docs" / "plan"
    plan.mkdir(parents=True)
    return plan


def _item(**overrides) -> Item:
    fields = {
        "id": "BRD-1",
        "title": "t",
        "prefix": "BRD",
        "doc": "brd",
        "parent": None,
        "kind": "",
        "spec": "",
    }
    fields.update(overrides)
    return Item(**fields)


# --- _planning_basename ---------------------------------------------------


@pytest.mark.parametrize("stem", DOC_STEMS)
@pytest.mark.parametrize("suffix", [".md", ".yaml"])
def test_planning_basename_accepts_allowlisted_pairs(stem: str, suffix: str):
    assert rewrite._planning_basename(stem, suffix=suffix) == f"{stem}{suffix}"


def test_planning_basename_defaults_to_md():
    assert rewrite._planning_basename("mrd") == "mrd.md"


@pytest.mark.parametrize(
    "stem",
    ["../x", "/etc/passwd", "mrd/../brd", "nope", "", "MRD", "mrd.md"],
)
def test_planning_basename_rejects_invalid_stem(stem: str):
    with pytest.raises(ValueError) as excinfo:
        rewrite._planning_basename(stem)
    assert str(excinfo.value) == f"invalid planning doc stem: {stem!r}"


@pytest.mark.parametrize("suffix", [".txt", ".MD", ".yml", "", "/../x.md", ".md "])
def test_planning_basename_rejects_invalid_suffix(suffix: str):
    with pytest.raises(ValueError) as excinfo:
        rewrite._planning_basename("mrd", suffix=suffix)
    assert str(excinfo.value) == f"invalid planning doc suffix: {suffix!r}"


# --- _write_under_dir / _unlink_under_dir ---------------------------------


@pytest.mark.parametrize(
    "filename",
    ["evil.md", "../mrd.md", "sub/mrd.md", "/abs/mrd.md", "mrd.txt", "mrd.md/", ""],
)
def test_write_under_dir_rejects_non_allowlisted_filename(
    tmp_path: Path, filename: str
):
    repo = _repo(tmp_path)
    plan = _plan_dir(repo)
    with pytest.raises(ValueError) as excinfo:
        rewrite._write_under_dir(plan, filename, "payload")
    assert str(excinfo.value) == (
        f"refusing non-allowlisted planning path: {filename!r}"
    )
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*")) == [
        "repo",
        "repo/.git",
        "repo/docs",
        "repo/docs/plan",
    ]


@pytest.mark.parametrize(
    "filename",
    ["evil.md", "../mrd.md", "sub/mrd.md", "/abs/mrd.md", "mrd.txt", "mrd.md/", ""],
)
def test_unlink_under_dir_rejects_non_allowlisted_filename(
    tmp_path: Path, filename: str
):
    repo = _repo(tmp_path)
    plan = _plan_dir(repo)
    keep = plan / "mrd.md"
    keep.write_text("keep", encoding="utf-8")
    with pytest.raises(ValueError) as excinfo:
        rewrite._unlink_under_dir(plan, filename)
    assert str(excinfo.value) == (
        f"refusing non-allowlisted planning path: {filename!r}"
    )
    assert keep.read_text(encoding="utf-8") == "keep"


def test_write_under_dir_writes_allowlisted_file(tmp_path: Path):
    plan = _plan_dir(_repo(tmp_path))
    rewrite._write_under_dir(plan, "mrd.md", "hello\n")
    assert (plan / "mrd.md").read_text(encoding="utf-8") == "hello\n"


def test_unlink_under_dir_removes_file_and_tolerates_missing(tmp_path: Path):
    plan = _plan_dir(_repo(tmp_path))
    target = plan / "prd.yaml"
    target.write_text("x", encoding="utf-8")
    rewrite._unlink_under_dir(plan, "prd.yaml")
    assert target.exists() is False
    rewrite._unlink_under_dir(plan, "prd.yaml")
    assert target.exists() is False


def test_write_under_dir_refuses_symlink_escaping_repo(tmp_path: Path):
    repo = _repo(tmp_path)
    plan = _plan_dir(repo)
    victim = tmp_path / "outside" / "victim.md"
    victim.parent.mkdir()
    victim.write_text("original", encoding="utf-8")
    (plan / "mrd.md").symlink_to(victim)
    expected = f"{victim.resolve()} is outside repo root {repo.resolve()}"
    with pytest.raises(ValueError, match=re.escape(expected)):
        rewrite._write_under_dir(plan, "mrd.md", "pwned")
    assert victim.read_text(encoding="utf-8") == "original"


def test_unlink_under_dir_refuses_symlink_escaping_repo(tmp_path: Path):
    repo = _repo(tmp_path)
    plan = _plan_dir(repo)
    victim = tmp_path / "outside" / "victim.md"
    victim.parent.mkdir()
    victim.write_text("original", encoding="utf-8")
    link = plan / "mrd.md"
    link.symlink_to(victim)
    expected = f"{victim.resolve()} is outside repo root {repo.resolve()}"
    with pytest.raises(ValueError, match=re.escape(expected)):
        rewrite._unlink_under_dir(plan, "mrd.md")
    assert victim.read_text(encoding="utf-8") == "original"
    assert link.is_symlink() is True


# --- format_body ----------------------------------------------------------


@pytest.mark.parametrize("body", ["", " ", "   ", "\n", "\n\n", "\n  \n", " \t \n\n"])
def test_format_body_blank_returns_empty(body: str):
    assert rewrite.format_body(body) == ""


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("\n\nline1\nline2\n\n", "line1\nline2"),
        ("  indented\n", "  indented"),
    ],
)
def test_format_body_strips_only_surrounding_newlines(body: str, expected: str):
    assert rewrite.format_body(body) == expected


# --- _meta_for_emit -------------------------------------------------------


def test_meta_for_emit_defaults_parent_to_em_dash():
    assert rewrite._meta_for_emit(_item()) == {"parent": EM_DASH}


def test_meta_for_emit_uses_item_parent_when_meta_lacks_it():
    assert rewrite._meta_for_emit(_item(parent="MRD-2")) == {"parent": "MRD-2"}


def test_meta_for_emit_fills_kind_and_spec_in_canonical_order():
    item = _item(parent="MRD-2", kind="requirement", spec="detail")
    meta = rewrite._meta_for_emit(item)
    assert list(meta.items()) == [
        ("parent", "MRD-2"),
        ("kind", "requirement"),
        ("spec", "detail"),
    ]


def test_meta_for_emit_keeps_explicit_meta_over_item_fields():
    item = _item(
        parent="MRD-2",
        kind="requirement",
        spec="detail",
        raw_meta={"parent": "MRD-9", "kind": "raw-kind", "spec": "raw-spec"},
    )
    assert rewrite._meta_for_emit(item) == {
        "parent": "MRD-9",
        "kind": "raw-kind",
        "spec": "raw-spec",
    }


@pytest.mark.parametrize(
    "sentinel", [EM_DASH, "-", chr(0x2013), chr(0x2212), "null", "", "  "]
)
def test_meta_for_emit_drops_null_rationale(sentinel: str):
    item = _item(raw_meta={"rationale": sentinel})
    assert rewrite._meta_for_emit(item) == {"parent": EM_DASH}


def test_meta_for_emit_keeps_real_rationale_and_drops_unknown_keys():
    item = _item(raw_meta={"rationale": "r-001", "bogus": "x"})
    assert rewrite._meta_for_emit(item) == {"parent": EM_DASH, "rationale": "r-001"}


# --- rewrite_markdown -----------------------------------------------------


def test_rewrite_markdown_empty_input_returns_empty_output():
    assert rewrite.rewrite_markdown("", "mrd.md") == ("", [])


def test_rewrite_markdown_newline_only_input_collapses_to_single_newline():
    assert rewrite.rewrite_markdown("\n", "mrd.md") == ("\n", [])


# --- rewrite_planning_dir -------------------------------------------------


def test_rewrite_planning_dir_path_outside_root(tmp_path: Path, monkeypatch):
    repo = _repo(tmp_path)
    plan = _plan_dir(repo)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setattr(workspace_mod, "find_repo_root", lambda _start: elsewhere)
    issues = rewrite.rewrite_planning_dir(plan)
    assert issues == [
        Issue.error("PATH_OUTSIDE_ROOT", f"{plan} is outside repo root {elsewhere}")
    ]


def test_rewrite_planning_dir_without_docs_reports_no_docs(tmp_path: Path):
    plan = _plan_dir(_repo(tmp_path))
    assert rewrite.rewrite_planning_dir(plan) == [
        Issue.error("NO_DOCS", f"no planning files in {plan.resolve()}")
    ]


def test_rewrite_planning_dir_empty_ok_suppresses_no_docs(tmp_path: Path):
    plan = _plan_dir(_repo(tmp_path))
    assert rewrite.rewrite_planning_dir(plan, empty_ok=True) == []
