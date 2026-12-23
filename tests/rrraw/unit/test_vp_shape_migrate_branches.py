"""Branch tests for validate_planning_script.shape_migrate helpers."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from validate_planning_script import shape_migrate as sm

_FRONT = "---\ndoc_type: executive-summary\n---\n"
_ITEM_META = "_parent_: x | _kind_: y | _spec_: z"
_STEM = ("exec-summary", "executive-summary")

# Old-shape ES: Should item, Must item, no Constraints section (fallback path).
_OLD_ES_NO_CONSTRAINTS = (
    f"{_FRONT}\n"
    "# ES\n\n"
    "## Ranked\n\n"
    f"### ES-1: Core\n{_ITEM_META} | _moscow_: Should\n\nbody one\n\n"
    f"### ES-2: Keep\n{_ITEM_META} | _moscow_: Must\n\n> quoted\n\n"
    "## Non-goals\n\ntext\n"
)


# --- _emit_plain_body / functional-deliverables detectors -------------------


@pytest.mark.parametrize("body", ["", "\n\n", "  \n \n"])
def test_emit_plain_body_blank_is_empty_string(body: str) -> None:
    assert sm._emit_plain_body(body) == ""


def test_emit_plain_body_strips_quote_prefix_only_on_quoted_lines() -> None:
    assert sm._emit_plain_body("> one\n>two\nplain\n") == "one\ntwo\nplain"


@pytest.mark.parametrize(
    "text",
    [
        "# T\n\n## Functional deliverables\n",
        "# T\n\n##   Functional   DELIVERABLES  \n",
        "### functional deliverables\n",
    ],
)
def test_section_has_functional_deliverables_heading_present(text: str) -> None:
    assert sm._section_has_functional_deliverables(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "",
        "# T\n\n## Other\n",
        "Prose that mentions functional deliverables inline.\n",
        "## Functional deliverables extra\n",
    ],
)
def test_section_has_functional_deliverables_heading_absent(text: str) -> None:
    assert sm._section_has_functional_deliverables(text) is False


def test_is_old_es_shape_false_when_functional_deliverables_present() -> None:
    text = (
        f"## Functional deliverables\n\n### ES-1: A\n{_ITEM_META} | _moscow_: Should\n"
    )
    assert sm._is_old_es_shape(text) is False


def test_is_old_es_shape_true_when_should_without_functional_section() -> None:
    text = f"## Ranked\n\n### ES-1: A\n{_ITEM_META} | _moscow_: Should\n"
    assert sm._is_old_es_shape(text) is True


def test_migrate_exec_summary_shape_is_idempotent() -> None:
    migrated, issues = sm.migrate_exec_summary_shape(_OLD_ES_NO_CONSTRAINTS, "es.md")
    assert [i.code for i in issues] == ["MIGRATE_ES_SHAPE"]
    assert migrated != _OLD_ES_NO_CONSTRAINTS

    again, again_issues = sm.migrate_exec_summary_shape(migrated, "es.md")
    assert again == migrated
    assert again_issues == []


# --- meta-line parsing and cursor helpers -----------------------------------


def test_parse_meta_line_non_meta_returns_empty_dict() -> None:
    assert sm._parse_meta_line("just some prose") == {}


def test_parse_meta_line_inline_pairs() -> None:
    assert sm._parse_meta_line("_parent_: ES-1 | _kind_: need") == {
        "parent": "ES-1",
        "kind": "need",
    }


@pytest.mark.parametrize(
    ("lines", "start", "expected"),
    [
        (["", "  ", "x", ""], 0, 2),
        (["x", ""], 0, 0),
        (["", ""], 0, 2),
        (["a", "", "b"], 1, 2),
        ([], 0, 0),
    ],
)
def test_skip_blank_lines(lines: list[str], start: int, expected: int) -> None:
    assert sm._skip_blank_lines(lines, start) == expected


def test_consume_list_meta_maps_known_and_lowercases_unknown_keys() -> None:
    block = sm._DocBlock(kind="item", lines=["### ES-1: A"])
    lines = ["- **Parent:** ES-0", "- **MoSCoW:** Must", "- **Custom:** v", "body"]
    index = sm._consume_list_meta(lines, 0, block)
    assert index == 3
    assert block.meta == {"parent": "ES-0", "moscow": "Must", "custom": "v"}
    assert block.lines == [
        "### ES-1: A",
        "- **Parent:** ES-0",
        "- **MoSCoW:** Must",
        "- **Custom:** v",
    ]


def test_consume_item_meta_list_meta_branch() -> None:
    block = sm._DocBlock(kind="item", lines=["### ES-1: A"])
    lines = ["- **Kind:** need", "- **Spec:** s", "", "body"]
    assert sm._consume_item_meta(lines, 0, block) == 2
    assert block.meta == {"kind": "need", "spec": "s"}


def test_consume_item_meta_inline_branch() -> None:
    block = sm._DocBlock(kind="item", lines=["### ES-1: A"])
    lines = ["_parent_: x | _kind_: y", "body"]
    assert sm._consume_item_meta(lines, 0, block) == 1
    assert block.meta == {"parent": "x", "kind": "y"}
    assert block.lines == ["### ES-1: A", "_parent_: x | _kind_: y"]


def test_consume_item_meta_at_eof_is_noop() -> None:
    block = sm._DocBlock(kind="item", lines=["### ES-1: A"])
    assert sm._consume_item_meta(["only"], 1, block) == 1
    assert block.meta == {}
    assert block.lines == ["### ES-1: A"]


def test_consume_item_meta_no_metadata_leaves_cursor() -> None:
    block = sm._DocBlock(kind="item", lines=["### ES-1: A"])
    assert sm._consume_item_meta(["Plain body line", "more"], 0, block) == 0
    assert block.meta == {}
    assert block.lines == ["### ES-1: A"]


# --- _split_doc_blocks / _rebuild_document with frontmatter -----------------


def test_split_doc_blocks_extracts_frontmatter_and_blocks() -> None:
    frontmatter, blocks = sm._split_doc_blocks(_OLD_ES_NO_CONSTRAINTS)
    assert frontmatter == _FRONT
    assert [(b.kind, b.item_id, b.section) for b in blocks] == [
        ("title", None, None),
        ("prose", None, "Ranked"),
        ("item", "ES-1", "Ranked"),
        ("item", "ES-2", "Ranked"),
        ("prose", None, "Non-goals"),
        ("text", None, None),
    ]
    assert blocks[2].meta == {
        "parent": "x",
        "kind": "y",
        "spec": "z",
        "moscow": "Should",
    }
    assert blocks[2].body == "body one"
    assert blocks[3].body == "> quoted"


def test_split_doc_blocks_without_frontmatter_returns_empty_frontmatter() -> None:
    frontmatter, blocks = sm._split_doc_blocks("# ES\n\n## Ranked\n")
    assert frontmatter == ""
    assert [b.lines for b in blocks] == [["# ES"], ["## Ranked"]]


def test_rebuild_document_re_emits_frontmatter_and_strips_quote_prefix() -> None:
    frontmatter, blocks = sm._split_doc_blocks(_OLD_ES_NO_CONSTRAINTS)
    assert sm._rebuild_document(frontmatter, blocks) == (
        f"{_FRONT}"
        "# ES\n\n"
        "## Ranked\n\n"
        f"### ES-1: Core\n{_ITEM_META} | _moscow_: Should\n\nbody one\n\n"
        f"### ES-2: Keep\n{_ITEM_META} | _moscow_: Must\n\nquoted\n\n"
        "## Non-goals\n\ntext\n"
    )


def test_rebuild_document_without_frontmatter_has_no_leading_fence() -> None:
    _, blocks = sm._split_doc_blocks("# ES\n\n## Ranked\n")
    assert sm._rebuild_document("", blocks) == "# ES\n\n## Ranked\n"


# --- _append_functional_section_if_needed -----------------------------------


def _prose(title: str) -> sm._DocBlock:
    return sm._DocBlock(kind="prose", lines=[f"## {title}"], section=title)


def _functional_item() -> sm._DocBlock:
    return sm._DocBlock(kind="item", lines=["### ES-1: Core"], item_id="ES-1")


def test_append_functional_section_noop_without_items() -> None:
    rebuilt = [_prose("Ranked"), _prose("Non-goals")]
    sm._append_functional_section_if_needed(rebuilt, [])
    assert [b.lines for b in rebuilt] == [["## Ranked"], ["## Non-goals"]]


@pytest.mark.parametrize("anchor", ["Constraints", "Non-goals", "Horizons"])
def test_append_functional_section_inserts_before_anchor_section(anchor: str) -> None:
    rebuilt = [_prose("Ranked"), _prose(anchor), _prose("Appendix")]
    sm._append_functional_section_if_needed(rebuilt, [_functional_item()])
    assert [b.lines for b in rebuilt] == [
        ["## Ranked"],
        ["## Functional deliverables"],
        ["### ES-1: Core"],
        [f"## {anchor}"],
        ["## Appendix"],
    ]


def test_append_functional_section_inserts_before_first_anchor_only() -> None:
    rebuilt = [_prose("Horizons"), _prose("Non-goals")]
    sm._append_functional_section_if_needed(rebuilt, [_functional_item()])
    assert [b.lines for b in rebuilt] == [
        ["## Functional deliverables"],
        ["### ES-1: Core"],
        ["## Horizons"],
        ["## Non-goals"],
    ]


def test_append_functional_section_appends_at_end_without_anchor() -> None:
    rebuilt = [_prose("Ranked"), _prose("Appendix")]
    sm._append_functional_section_if_needed(rebuilt, [_functional_item()])
    assert [b.lines for b in rebuilt] == [
        ["## Ranked"],
        ["## Appendix"],
        ["## Functional deliverables"],
        ["### ES-1: Core"],
    ]


def test_migrate_exec_summary_shape_fallback_inserts_before_non_goals() -> None:
    migrated, issues = sm.migrate_exec_summary_shape(_OLD_ES_NO_CONSTRAINTS, "es.md")
    assert migrated == (
        f"{_FRONT}"
        "# ES\n\n"
        "## Ranked\n\n"
        f"### ES-2: Keep\n{_ITEM_META}\n\nquoted\n\n"
        "## Functional deliverables\n\n"
        f"### ES-1: Core\n{_ITEM_META} | _moscow_: Should\n\nbody one\n\n"
        "## Non-goals\n\ntext\n"
    )
    assert [i.code for i in issues] == ["MIGRATE_ES_SHAPE"]


# --- _finding_doc_stem / _write_split_challenge_reports ---------------------


@pytest.mark.parametrize(
    ("fields", "heading_doc", "expected"),
    [
        ({}, "brd", "brd"),
        ({}, "exec-summary", "executive-summary"),
        ({}, None, None),
        ({}, "unknown-doc", None),
        ({"doc": "mrd.md"}, "brd", "mrd"),
        ({"target_doc": "prd"}, None, "prd"),
        ({"doc_ref": "brd extra words"}, None, "brd"),
        ({"doc": "nonsense"}, "mrd", "mrd"),
    ],
)
def test_finding_doc_stem(
    fields: dict[str, str], heading_doc: str | None, expected: str | None
) -> None:
    assert sm._finding_doc_stem(fields, heading_doc) == expected


def test_split_challenge_report_routes_finding_by_heading_doc(tmp_path: Path) -> None:
    (tmp_path / "challenge-report.md").write_text(
        "# Challenge\n\n## bs-1 — mrd (high)\n\n- **finding:** Weak claim\n",
        encoding="utf-8",
    )
    issues = sm.split_challenge_report(tmp_path)
    assert [i.code for i in issues] == ["MIGRATE_CHALLENGE_REPORT"]
    assert not (tmp_path / "challenge-report.md").exists()
    assert (tmp_path / "_state" / "mrd.challenge.report.md").read_text(
        encoding="utf-8"
    ) == (
        "---\ndoc: mrd\n---\n\n"
        "# Challenge: mrd\n\n"
        "## bs-1 (high)\n\n"
        "Weak claim\n\n\n"
        "- **finding:** Weak claim\n"
    )
    assert not (tmp_path / "_state" / "prd.challenge.report.md").exists()


def test_split_challenge_report_never_overwrites_a_per_doc_report(
    tmp_path: Path,
) -> None:
    monolith = tmp_path / "challenge-report.md"
    monolith.write_text(
        "# Challenge\n\n## bs-1 — mrd (high)\n\n- **finding:** Old\n", encoding="utf-8"
    )
    existing = tmp_path / "_state" / "mrd.challenge.report.md"
    existing.parent.mkdir()
    existing.write_text("newer report\n", encoding="utf-8")
    issues = sm.split_challenge_report(tmp_path)
    assert [i.code for i in issues] == ["MIGRATE_CHALLENGE_COLLISION"]
    assert monolith.is_file()
    assert existing.read_text(encoding="utf-8") == "newer report\n"


def test_write_split_challenge_reports_no_findings_keeps_source(
    tmp_path: Path,
) -> None:
    report = tmp_path / "challenge-report.md"
    report.write_text("# Challenge\n\nnothing to split\n", encoding="utf-8")
    grouped: dict[str, list[tuple[str, list[str], dict[str, str]]]] = {
        "executive-summary": [],
        "mrd": [],
        "brd": [],
        "prd": [],
    }
    assert sm._write_split_challenge_reports(tmp_path, grouped, {}, report) == []
    assert report.read_text(encoding="utf-8") == "# Challenge\n\nnothing to split\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["challenge-report.md"]


def test_write_split_challenge_reports_ignores_non_doc_stems(tmp_path: Path) -> None:
    report = tmp_path / "challenge-report.md"
    report.write_text("# Challenge\n", encoding="utf-8")
    grouped = {"not-a-doc": [("bs-1", ["body"], {"severity": "high"})]}
    assert sm._write_split_challenge_reports(tmp_path, grouped, {}, report) == []
    assert sorted(p.name for p in tmp_path.iterdir()) == ["challenge-report.md"]


def test_split_challenge_report_without_findings_keeps_source(tmp_path: Path) -> None:
    report = tmp_path / "challenge-report.md"
    report.write_text("# Challenge\n\nno findings here\n", encoding="utf-8")
    assert sm.split_challenge_report(tmp_path) == []
    assert report.read_text(encoding="utf-8") == "# Challenge\n\nno findings here\n"


# --- archive_frd_to_tech ----------------------------------------------------


def test_archive_frd_yaml_only_creates_tech_with_fenced_block(tmp_path: Path) -> None:
    (tmp_path / "frd.yaml").write_text("title: FRD\nitems: []\n", encoding="utf-8")
    issues = sm.archive_frd_to_tech(tmp_path)
    assert [i.code for i in issues] == ["FRD_ARCHIVED"]
    assert not (tmp_path / "frd.yaml").exists()
    assert (tmp_path / "tech.md").read_text(encoding="utf-8") == (
        "# tech\n\n## Archived from frd.md\n\n```yaml\ntitle: FRD\nitems: []\n```\n"
    )


def test_archive_frd_yaml_appends_to_existing_tech(tmp_path: Path) -> None:
    (tmp_path / "tech.md").write_text("# Tech\n\nkeep me\n\n\n", encoding="utf-8")
    (tmp_path / "frd.yaml").write_text("title: FRD\n", encoding="utf-8")
    issues = sm.archive_frd_to_tech(tmp_path)
    assert [i.code for i in issues] == ["FRD_ARCHIVED"]
    assert (tmp_path / "tech.md").read_text(encoding="utf-8") == (
        "# Tech\n\nkeep me\n\n"
        "## Archived from frd.md\n\n"
        "```yaml\ntitle: FRD\n```\n"
    )
    assert not (tmp_path / "frd.yaml").exists()


def test_archive_frd_md_and_yaml_are_joined_in_order(tmp_path: Path) -> None:
    (tmp_path / "frd.md").write_text("# FRD\n\nprose\n", encoding="utf-8")
    (tmp_path / "frd.yaml").write_text("k: v\n", encoding="utf-8")
    sm.archive_frd_to_tech(tmp_path)
    assert (tmp_path / "tech.md").read_text(encoding="utf-8") == (
        "# tech\n\n## Archived from frd.md\n\n# FRD\n\nprose\n\n```yaml\nk: v\n```\n"
    )
    assert not (tmp_path / "frd.md").exists()
    assert not (tmp_path / "frd.yaml").exists()


def test_archive_frd_in_a_track_area_goes_to_the_inbox(tmp_path: Path) -> None:
    area = tmp_path / "docs" / "rr" / "0.1" / "requirements"
    area.mkdir(parents=True)
    (area / "frd.md").write_text("spec\n", encoding="utf-8")
    sm.archive_frd_to_tech(area)
    inbox = tmp_path / "docs" / "rr" / "inbox" / "tech.md"
    assert "spec" in inbox.read_text(encoding="utf-8")
    assert list(area.iterdir()) == []


def test_archive_frd_keeps_the_source_when_the_archive_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "frd.md"
    source.write_text("spec\n", encoding="utf-8")

    def full_disk(*_args: object, **_kwargs: object) -> int:
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_text", full_disk)
    with pytest.raises(OSError, match="disk full"):
        sm.archive_frd_to_tech(tmp_path)
    assert source.read_text(encoding="utf-8") == "spec\n"


def test_archive_frd_absent_is_noop(tmp_path: Path) -> None:
    assert sm.archive_frd_to_tech(tmp_path) == []
    assert list(tmp_path.iterdir()) == []


# --- exec-summary stem migration branches -----------------------------------


def test_rename_legacy_es_files_collision_keeps_legacy(tmp_path: Path) -> None:
    (tmp_path / "exec-summary.md").write_text("legacy body\n", encoding="utf-8")
    (tmp_path / "executive-summary.md").write_text("canonical body\n", encoding="utf-8")
    renamed, issues = sm._rename_legacy_es_files(tmp_path, *_STEM)
    assert renamed is False
    assert [(i.code, i.message) for i in issues] == [
        (
            "MIGRATE_ES_STEM_COLLISION",
            "both exec-summary.md and executive-summary.md exist; "
            "left legacy file in place",
        )
    ]
    assert (tmp_path / "exec-summary.md").read_text(encoding="utf-8") == (
        "legacy body\n"
    )
    assert (tmp_path / "executive-summary.md").read_text(encoding="utf-8") == (
        "canonical body\n"
    )


def test_rename_legacy_es_files_collision_does_not_block_other_suffixes(
    tmp_path: Path,
) -> None:
    (tmp_path / "exec-summary.md").write_text("legacy\n", encoding="utf-8")
    (tmp_path / "executive-summary.md").write_text("canonical\n", encoding="utf-8")
    (tmp_path / "exec-summary.yaml").write_text(
        "doc_type: exec-summary\n", encoding="utf-8"
    )
    renamed, issues = sm._rename_legacy_es_files(tmp_path, *_STEM)
    assert renamed is True
    assert [i.code for i in issues] == ["MIGRATE_ES_STEM_COLLISION"]
    assert not (tmp_path / "exec-summary.yaml").exists()
    assert (tmp_path / "executive-summary.yaml").read_text(encoding="utf-8") == (
        "doc_type: executive-summary\n"
    )
    assert (tmp_path / "exec-summary.md").read_text(encoding="utf-8") == "legacy\n"


def test_migrate_exec_summary_stem_collision_emits_no_rename_issue(
    tmp_path: Path,
) -> None:
    (tmp_path / "exec-summary.md").write_text("legacy\n", encoding="utf-8")
    (tmp_path / "executive-summary.md").write_text("canonical\n", encoding="utf-8")
    issues = sm.migrate_exec_summary_stem(tmp_path)
    assert [i.code for i in issues] == ["MIGRATE_ES_STEM_COLLISION"]


def test_rename_legacy_es_status_missing_file_returns_false(tmp_path: Path) -> None:
    assert sm._rename_legacy_es_status(tmp_path, *_STEM) is False


def test_rename_legacy_es_status_non_mapping_is_left_untouched(
    tmp_path: Path,
) -> None:
    path = tmp_path / "status.yaml"
    path.write_text("- exec-summary\n- mrd\n", encoding="utf-8")
    assert sm._rename_legacy_es_status(tmp_path, *_STEM) is False
    assert path.read_text(encoding="utf-8") == "- exec-summary\n- mrd\n"


@pytest.mark.parametrize(
    "raw",
    [
        "levels:\n  mrd: {}\n",
        "summary: exec-summary is mentioned only in prose\nlevels:\n  mrd: {}\n",
    ],
)
def test_rename_legacy_es_status_nothing_to_rename(tmp_path: Path, raw: str) -> None:
    path = tmp_path / "status.yaml"
    path.write_text(raw, encoding="utf-8")
    assert sm._rename_legacy_es_status(tmp_path, *_STEM) is False
    assert path.read_text(encoding="utf-8") == raw


def test_rename_status_stem_keys_canonical_present_is_not_overwritten() -> None:
    data = {
        "levels": {
            "exec-summary": {"rev": 1},
            "executive-summary": {"rev": 2},
        }
    }
    assert sm._rename_status_stem_keys(data, *_STEM) is False
    assert data == {
        "levels": {
            "exec-summary": {"rev": 1},
            "executive-summary": {"rev": 2},
        }
    }


def test_rename_status_stem_keys_skips_non_dict_pin_rows() -> None:
    data = {
        "levels": {
            "exec-summary": {"rev": 1},
            "note": "scalar row",
            "mrd": {"pins": {"exec-summary": {"rev": 1}}},
            "prd": {"pins": ["exec-summary"]},
        }
    }
    assert sm._rename_status_stem_keys(data, *_STEM) is True
    assert data == {
        "levels": {
            "note": "scalar row",
            "mrd": {"pins": {"executive-summary": {"rev": 1}}},
            "prd": {"pins": ["exec-summary"]},
            "executive-summary": {"rev": 1},
        }
    }


def test_rename_status_stem_keys_ignores_non_dict_blocks_and_other_sections() -> None:
    data = {"levels": ["exec-summary"], "challenge": None, "other": {"exec-summary": 1}}
    assert sm._rename_status_stem_keys(data, *_STEM) is False
    assert data == {
        "levels": ["exec-summary"],
        "challenge": None,
        "other": {"exec-summary": 1},
    }


def test_rename_legacy_es_status_rewrites_yaml_on_disk(tmp_path: Path) -> None:
    path = tmp_path / "status.yaml"
    path.write_text(
        yaml.safe_dump({"levels": {"exec-summary": {"rev": 1}}}, sort_keys=False),
        encoding="utf-8",
    )
    assert sm._rename_legacy_es_status(tmp_path, *_STEM) is True
    assert yaml.safe_load(path.read_text(encoding="utf-8")) == {
        "levels": {"executive-summary": {"rev": 1}}
    }
