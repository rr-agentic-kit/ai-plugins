"""Edge-case tests for audit_static core (cli, detect, links, models, report)."""

from __future__ import annotations

from pathlib import Path

import pytest
from audit_static.cli import _resolve_relative_path
from audit_static.detect import _detect_skill_type, detect_type
from audit_static.links import link_scheme, resolve_link
from audit_static.models import MAX_READ_BYTES, AuditContext
from audit_static.report import check, format_markdown, severity_summary

# --- cli._resolve_relative_path -------------------------------------------------


def _make_skill(root: Path, name: str) -> Path:
    path = root / "skills" / name / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\nname: x\n---\n", encoding="utf-8")
    return path


def test_resolve_relative_path_strips_single_leading_slash(tmp_path: Path) -> None:
    assert _resolve_relative_path(tmp_path, "/skills/a/SKILL.md") == "skills/a/SKILL.md"


def test_resolve_relative_path_strips_multiple_leading_slashes(
    tmp_path: Path,
) -> None:
    assert _resolve_relative_path(tmp_path, "///refs/x.md") == "refs/x.md"


def test_resolve_relative_path_bare_slash_uses_default_skill(tmp_path: Path) -> None:
    _make_skill(tmp_path, "only")
    assert _resolve_relative_path(tmp_path, "/") == "skills/only/SKILL.md"


def test_resolve_relative_path_empty_uses_default_skill(tmp_path: Path) -> None:
    _make_skill(tmp_path, "only")
    assert _resolve_relative_path(tmp_path, "") == "skills/only/SKILL.md"


def test_resolve_relative_path_bare_slash_without_skills_exits(
    tmp_path: Path,
) -> None:
    with pytest.raises(SystemExit) as exc:
        _resolve_relative_path(tmp_path, "/")
    assert "no skills/*/SKILL.md under" in str(exc.value)


def test_resolve_relative_path_bare_slash_ambiguous_lists_all(
    tmp_path: Path,
) -> None:
    _make_skill(tmp_path, "b")
    _make_skill(tmp_path, "a")
    with pytest.raises(SystemExit) as exc:
        _resolve_relative_path(tmp_path, "/")
    msg = str(exc.value)
    assert "ambiguous (2 skills)" in msg
    # sorted order: a before b
    assert msg.endswith("skills/a/SKILL.md, skills/b/SKILL.md")


# --- detect._detect_skill_type --------------------------------------------------


@pytest.mark.parametrize(
    ("rel", "expected"),
    [
        ("skills/s/refs/executors/role.md", "inline-executor"),
        ("skills/s/references/executors/role.md", "inline-executor"),
        ("skills/s/refs/executors/nested/role.md", "inline-executor"),
        ("skills/s/refs/other/role.md", "ref-file"),
        ("skills/s/refs/executors.md", "ref-file"),
        ("skills/s/refs/executors/role.txt", "unknown"),
        ("skills/s/README.md", "skill-readme"),
        ("skills/s/SKILL.md", "skill"),
    ],
)
def test_detect_type_inline_executor_and_neighbours(rel: str, expected: str) -> None:
    assert detect_type(Path(rel)) == expected


def test_detect_skill_type_inline_executor_requires_five_parts() -> None:
    # 4 parts: executors dir position is parts[3] but the file name is parts[3] too
    parts = ("skills", "s", "refs", "executors")
    assert _detect_skill_type(parts, "executors") is None
    assert (
        _detect_skill_type(("skills", "s", "refs", "executors", "r.md"), "r.md")
        == "inline-executor"
    )


# --- links.link_scheme ----------------------------------------------------------


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("https://example.com/x", "https"),
        ("HTTP://Example.com", "http"),
        ("  https://x  ", "https"),
        ("mailto:a@b.c", "mailto"),
        ("relative/file.md", None),
        ("file.md#a:b", None),
        # non-alpha prefix before ':' is not a scheme
        ("1a:foo", None),
        ("a-b:foo", None),
        ("a1:foo", None),
        # leading colon (index 0) is not a scheme
        (":foo", None),
        # '://' with no scheme resolves to None
        ("://host/x", None),
        # '://' with invalid scheme start resolves to None
        ("1http://x", None),
    ],
)
def test_link_scheme(target: str, expected: str | None) -> None:
    assert link_scheme(target) == expected


@pytest.mark.xfail(
    strict=True,
    reason=(
        "defect: Windows drive path 'C:\\x' is treated as scheme 'c' so it is "
        "skipped by link resolution instead of being flagged as non-relative"
    ),
)
def test_link_scheme_windows_drive_is_not_url() -> None:
    assert link_scheme("C:\\x") is None


def test_link_scheme_windows_drive_current_behaviour_pinned() -> None:
    assert link_scheme("C:\\x") == "c"


# --- links.resolve_link ---------------------------------------------------------


def test_resolve_link_relative_with_fragment_to_existing_file(
    tmp_path: Path,
) -> None:
    source = tmp_path / "skills" / "s" / "SKILL.md"
    source.parent.mkdir(parents=True)
    source.write_text("x", encoding="utf-8")
    (source.parent / "other.md").write_text("y", encoding="utf-8")
    assert resolve_link(tmp_path, source, "other.md#section") is True


def test_resolve_link_relative_with_fragment_to_missing_file(tmp_path: Path) -> None:
    source = tmp_path / "SKILL.md"
    source.write_text("x", encoding="utf-8")
    assert resolve_link(tmp_path, source, "missing.md#section") is False


def test_resolve_link_parent_escape_is_unresolvable(tmp_path: Path) -> None:
    plugin = tmp_path / "plugin"
    plugin.mkdir()
    (tmp_path / "outside.md").write_text("x", encoding="utf-8")
    source = plugin / "SKILL.md"
    source.write_text("x", encoding="utf-8")
    # target exists on disk but sits outside the plugin root
    assert resolve_link(plugin, source, "../outside.md") is False


def test_resolve_link_parent_segment_staying_inside_plugin(tmp_path: Path) -> None:
    (tmp_path / "top.md").write_text("x", encoding="utf-8")
    source = tmp_path / "skills" / "s" / "SKILL.md"
    source.parent.mkdir(parents=True)
    source.write_text("x", encoding="utf-8")
    assert resolve_link(tmp_path, source, "../../top.md") is True


@pytest.mark.parametrize("target", ["", "   ", "#anchor", "https://x/y", "mailto:a@b"])
def test_resolve_link_trivially_resolves(tmp_path: Path, target: str) -> None:
    source = tmp_path / "SKILL.md"
    source.write_text("x", encoding="utf-8")
    assert resolve_link(tmp_path, source, target) is True


def test_resolve_link_non_file_source_resolves_from_plugin_root(
    tmp_path: Path,
) -> None:
    (tmp_path / "rootfile.md").write_text("x", encoding="utf-8")
    missing_source = tmp_path / "nope" / "SKILL.md"
    assert resolve_link(tmp_path, missing_source, "rootfile.md") is True
    assert resolve_link(tmp_path, missing_source, "absent.md") is False


# --- models.AuditContext.load ---------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    raises=UnicodeDecodeError,
    reason=(
        "defect: AuditContext.load reads with read_text(encoding='utf-8') and "
        "lets UnicodeDecodeError escape instead of returning a critical check"
    ),
)
def test_load_non_utf8_target_returns_failed_check(tmp_path: Path) -> None:
    target = tmp_path / "skills" / "s" / "SKILL.md"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"---\nname: s\n---\n\xff\xfe\x00bad\n")
    loaded = AuditContext.load(tmp_path, "skills/s/SKILL.md")
    assert isinstance(loaded, list)
    assert loaded[0]["result"] == "FAIL"


def test_load_non_utf8_target_current_behaviour_raises(tmp_path: Path) -> None:
    (tmp_path / "bad.md").write_bytes(b"\xff\xfe\x00")
    with pytest.raises(UnicodeDecodeError):
        AuditContext.load(tmp_path, "bad.md")


def test_load_directory_target_reports_file_not_found(tmp_path: Path) -> None:
    (tmp_path / "skills").mkdir()
    loaded = AuditContext.load(tmp_path, "skills")
    assert isinstance(loaded, list)
    assert loaded == [
        {
            "id": "static.file.exists",
            "severity": "critical",
            "result": "FAIL",
            "evidence": "file not found: skills",
        }
    ]


def test_load_escape_reports_within_plugin_failure(tmp_path: Path) -> None:
    plugin = tmp_path / "plugin"
    plugin.mkdir()
    (tmp_path / "outside.md").write_text("x", encoding="utf-8")
    loaded = AuditContext.load(plugin, "../outside.md")
    assert isinstance(loaded, list)
    assert len(loaded) == 1
    assert loaded[0]["id"] == "static.paths.within-plugin"
    assert loaded[0]["result"] == "FAIL"


def test_load_size_cap_boundary(tmp_path: Path) -> None:
    at_cap = tmp_path / "at.md"
    at_cap.write_bytes(b"a" * MAX_READ_BYTES)
    over_cap = tmp_path / "over.md"
    over_cap.write_bytes(b"a" * (MAX_READ_BYTES + 1))

    assert isinstance(AuditContext.load(tmp_path, "at.md"), AuditContext)
    loaded = AuditContext.load(tmp_path, "over.md")
    assert isinstance(loaded, list)
    assert loaded[0]["id"] == "static.file.size"
    assert loaded[0]["evidence"] == (
        f"file exceeds size cap ({MAX_READ_BYTES + 1} bytes > "
        f"{MAX_READ_BYTES} bytes): over.md"
    )


def test_load_has_fm_reflects_leading_delimiter(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("---\nk: v\n---\nbody\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("no fm\n", encoding="utf-8")
    a = AuditContext.load(tmp_path, "a.md")
    b = AuditContext.load(tmp_path, "b.md")
    assert isinstance(a, AuditContext)
    assert isinstance(b, AuditContext)
    assert a.has_fm is True
    assert a.fm == {"k": "v"}
    assert b.has_fm is False
    assert b.fm is None
    assert b.fm_err == "missing opening --- delimiter"


# --- report ---------------------------------------------------------------------


def test_check_builds_pass_and_fail_rows() -> None:
    assert check("a.b", "major", True, "ok") == {
        "id": "a.b",
        "severity": "major",
        "result": "PASS",
        "evidence": "ok",
    }
    assert check("a.b", "major", False, "bad")["result"] == "FAIL"


def test_severity_summary_counts_pass_and_total() -> None:
    results = [
        check("1", "critical", True, ""),
        check("2", "critical", False, ""),
        check("3", "minor", True, ""),
    ]
    assert severity_summary(results) == {
        "critical": {"pass": 1, "total": 2},
        "minor": {"pass": 1, "total": 1},
    }


def test_format_markdown_exact_layout_and_zero_defaults() -> None:
    results = [
        check("static.x.one", "critical", True, "fine"),
        check("static.x.two", "critical", False, "broken"),
    ]
    out = format_markdown(results, "skills/s/SKILL.md", "skill")
    assert out.endswith("\n")
    assert out.splitlines() == [
        "# Static checks: skill — skills/s/SKILL.md",
        "",
        "## Severity summary",
        "- Critical: 1/2",
        "- Major: 0/0",
        "- Minor: 0/0",
        "",
        "## Static checks",
        "",
        "| id | Severity | PASS/FAIL | Evidence |",
        "|----|----------|-----------|----------|",
        "| static.x.one | critical | PASS | fine |",
        "| static.x.two | critical | FAIL | broken |",
    ]


def test_format_markdown_severity_order_is_fixed() -> None:
    results = [
        check("m", "minor", False, "e"),
        check("j", "major", True, "e"),
        check("c", "critical", True, "e"),
    ]
    lines = format_markdown(results, "p.md", "unknown").splitlines()
    assert lines[0] == "# Static checks: unknown — p.md"
    assert lines[3:6] == ["- Critical: 1/1", "- Major: 1/1", "- Minor: 0/1"]
    # row order follows the input order, not severity order
    assert lines[-3:] == [
        "| m | minor | FAIL | e |",
        "| j | major | PASS | e |",
        "| c | critical | PASS | e |",
    ]


def test_format_markdown_empty_results_has_header_and_no_rows() -> None:
    lines = format_markdown([], "p.md", "skill").splitlines()
    assert lines[3:6] == ["- Critical: 0/0", "- Major: 0/0", "- Minor: 0/0"]
    assert lines[-1] == "|----|----------|-----------|----------|"
