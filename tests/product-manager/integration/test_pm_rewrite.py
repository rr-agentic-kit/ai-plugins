"""Rewrite yaml/list-meta to canonical md (filesystem)."""

from __future__ import annotations

import re
from pathlib import Path

import pm_validate as vp
from pm_helpers import (
    OLD_CHALLENGE_REPORT,
    OLD_ES_FILES,
    OLD_PRD_FILES,
    RATIONALE_YAML_FILES,
    VALID_FILES,
    VALID_LEDGER,
    VALID_YAML_FILES,
    error_codes,
    write_planning,
)
from pm_validate.rewrite import rewrite_planning_dir, rewrite_yaml_to_md


def _headings(text: str) -> list[str]:
    return re.findall(r"^#{1,4} .*$", text, flags=re.MULTILINE)


def _items_by_id(path: Path) -> dict[str, vp.Item]:
    items, _ = vp.parse_markdown(path.read_text(encoding="utf-8"), path.name)
    return {item.id: item for item in items}


def _item_body(text: str, item_id: str) -> str:
    """Prose under the item heading, excluding the meta line."""
    lines = text.splitlines()
    start = next(
        idx
        for idx, line in enumerate(lines)
        if re.match(rf"^#{{2,4}} {re.escape(item_id)}:", line)
    )
    body: list[str] = []
    for line in lines[start + 2 :]:
        if line.startswith("#"):
            break
        body.append(line)
    return "\n".join(body).strip()


def test_rewrite_yaml_to_md_moves_files(tmp_path: Path):
    write_planning(tmp_path, VALID_YAML_FILES)
    assert vp.main([str(tmp_path), "--rewrite"]) == 0
    for stem in vp.DOC_STEMS:
        assert (tmp_path / f"{stem}.md").is_file()
        assert not (tmp_path / f"{stem}.yaml").exists()


def test_rewrite_yaml_to_md_round_trips_through_parse(tmp_path: Path):
    write_planning(tmp_path, VALID_YAML_FILES)
    assert vp.main([str(tmp_path), "--rewrite"]) == 0
    items, issues = vp.parse_planning_dir(tmp_path)
    assert not error_codes(issues)
    by_id = {item.id: item for item in items}
    assert by_id["PRD-1.1"].reach == "40% of monthly active users"
    assert by_id["PRD-1.1"].parent == "PRD-1"


def test_rewrite_yaml_to_md_text_shape(tmp_path: Path):
    write_planning(tmp_path, VALID_YAML_FILES)
    assert vp.main([str(tmp_path), "--rewrite"]) == 0
    prd = (tmp_path / "prd.md").read_text(encoding="utf-8")
    assert "_parent_: PRD-1" in prd
    assert "As a guest, I can complete checkout without an account." in prd
    assert "> As a guest" not in prd


def test_rewrite_yaml_to_md_heading_level_follows_nesting():
    text, issues = rewrite_yaml_to_md(VALID_YAML_FILES["prd.yaml"], "prd.yaml")
    assert not issues
    headings = _headings(text)
    assert "### PRD-1: Checkout" in headings
    assert "#### PRD-1.1: Guest checkout" in headings
    assert "### PRD-1.1: Guest checkout" not in headings


def test_rewrite_yaml_to_md_item_index_prd_rice_column():
    text, _ = rewrite_yaml_to_md(VALID_YAML_FILES["prd.yaml"], "prd.yaml")
    lines = text.splitlines()
    assert "## Item index" in lines
    assert "| ID | Parent | Spec | RICE |" in lines
    assert "| PRD-1 | BRD-1 | draft | — |" in lines
    assert (
        "| PRD-1.1 | PRD-1 | ready | 40% of monthly active users / 2 / medium / 5 |"
        in lines
    )


def test_rewrite_yaml_to_md_item_index_mrd_kano_column():
    text, _ = rewrite_yaml_to_md(VALID_YAML_FILES["mrd.yaml"], "mrd.yaml")
    lines = text.splitlines()
    assert "| ID | Parent | Spec | Kano |" in lines
    assert "| MRD-1 | ES-3 | ready | basic |" in lines


def test_rewrite_yaml_to_md_item_index_moscow_column():
    text, _ = rewrite_yaml_to_md(
        VALID_YAML_FILES["executive-summary.yaml"], "executive-summary.yaml"
    )
    lines = text.splitlines()
    assert "| ID | Parent | Spec | MoSCoW |" in lines
    assert "| ES-3 | — | ready | Must |" in lines
    assert "| ES-1 | — | ready | — |" in lines


def test_rewrite_yaml_to_md_invalid_yaml_reports_and_emits_nothing():
    text, issues = rewrite_yaml_to_md("a: [\n", "prd.yaml")
    assert text == ""
    assert [(i.severity, i.code) for i in issues] == [("error", "INVALID_YAML")]
    assert "prd.yaml" in issues[0].message


def test_rewrite_yaml_to_md_non_mapping_root_is_invalid():
    text, issues = rewrite_yaml_to_md("- just a list\n", "prd.yaml")
    assert text == ""
    assert [i.code for i in issues] == ["INVALID_YAML"]
    assert "must be a mapping" in issues[0].message


def test_rewrite_yaml_to_md_empty_doc_emits_title_and_empty_index():
    text, issues = rewrite_yaml_to_md("", "prd.yaml")
    assert not issues
    assert text.startswith("# prd\n")
    assert "| ID | Parent | Spec | RICE |" in text.splitlines()
    assert "| PRD-" not in text


def test_rewrite_yaml_to_md_root_level_ids_without_items_key():
    source = (
        "PRD-1:\n  title: Solo\n  Parent: —\n  Kind: leaf\n  Spec: ready\n"
        "  body: Solo body.\n"
    )
    text, issues = rewrite_yaml_to_md(source, "prd.yaml")
    assert not issues
    assert "### PRD-1: Solo" in _headings(text)
    assert _item_body(text, "PRD-1") == "Solo body."
    assert "| PRD-1 | — | ready | — |" in text.splitlines()


def test_rewrite_list_meta_to_inline(tmp_path: Path):
    files = {"executive-summary.md": """\
# Exec summary

## ES-1: Competitive window
- **Parent:** —
- **Kind:** leaf
- **Spec:** ready
- **MoSCoW:** Must

Why now.
"""}
    write_planning(tmp_path, files)
    assert vp.main([str(tmp_path), "--rewrite"]) == 0
    text = (tmp_path / "executive-summary.md").read_text(encoding="utf-8")
    assert "- **Parent:**" not in text
    assert "_parent_: — | _kind_: leaf | _spec_: ready | _moscow_: Must" in text
    assert "Why now." in text
    assert "> Why now." not in text
    issues = vp.validate_dir(tmp_path)
    assert "STALE_FORMAT" not in error_codes(issues)
    assert error_codes(issues) == set(), [i.format() for i in issues]


def test_rewrite_does_not_inject_omitted_moscow(tmp_path: Path):
    files = {"executive-summary.md": """\
# Exec summary

## ES-1: Competitive window
_parent_: — | _kind_: leaf | _spec_: idea

> Why now, cut undecided.
"""}
    write_planning(tmp_path, files)
    assert vp.main([str(tmp_path), "--rewrite"]) == 0
    text = (tmp_path / "executive-summary.md").read_text(encoding="utf-8")
    assert "_moscow_:" not in text
    assert "_parent_: — | _kind_: leaf | _spec_: idea" in text
    issues = vp.validate_dir(tmp_path)
    assert "MISSING_KEY" not in error_codes(issues)
    assert "DOR" not in error_codes(issues)
    assert error_codes(issues) == set(), [i.format() for i in issues]


def test_rewrite_preserves_prose_headings(tmp_path: Path):
    files = {
        "executive-summary.md": """\
# Exec summary

## Vision

Guest checkout growth.

## ES-1: Self-serve conversion
_parent_: — | _kind_: leaf | _spec_: ready | _moscow_: Must

> Metric.
""",
        "mrd.md": """\
# MRD

## Target segments

**Primary:** SMB buyers.

## MRD-1: Account-free purchase
_parent_: ES-1 | _kind_: leaf | _spec_: ready | _kano_: basic
""",
        "brd.md": """\
# BRD

## Stakeholders

Buyer vs user vs approver.

## BRD-1: Increase self-serve revenue
_parent_: MRD-1 | _kind_: leaf | _spec_: ready | _moscow_: Must
""",
        "prd.md": """\
# PRD

## User personas

Guest shopper.

## PRD-1: Guest checkout
_parent_: BRD-1 | _kind_: leaf | _spec_: ready | _reach_: 40% of monthly active users | _impact_: 2 | _confidence_: medium | _effort_: 5

> As a guest, I can complete checkout without an account.
""",
    }
    write_planning(tmp_path, files)
    assert vp.main([str(tmp_path), "--rewrite"]) == 0
    es = (tmp_path / "executive-summary.md").read_text(encoding="utf-8")
    mrd = (tmp_path / "mrd.md").read_text(encoding="utf-8")
    brd = (tmp_path / "brd.md").read_text(encoding="utf-8")
    prd = (tmp_path / "prd.md").read_text(encoding="utf-8")
    assert "## Vision" in es
    assert "## Target segments" in mrd
    assert "## Stakeholders" in brd
    assert "## User personas" in prd
    issues = vp.validate_dir(tmp_path)
    assert "STALE_FORMAT" not in error_codes(issues)
    assert error_codes(issues) == set(), [i.format() for i in issues]


def test_mixed_dir_rewrites_yaml_away(tmp_path: Path):
    write_planning(tmp_path, VALID_FILES)
    (tmp_path / "prd.yaml").write_text(VALID_YAML_FILES["prd.yaml"], encoding="utf-8")
    assert vp.main([str(tmp_path), "--rewrite"]) == 0
    assert not (tmp_path / "prd.yaml").exists()
    assert (tmp_path / "prd.md").is_file()
    issues = vp.validate_dir(tmp_path)
    assert "STALE_FORMAT" not in error_codes(issues)
    assert error_codes(issues) == set(), [i.format() for i in issues]


def test_rewrite_invalid_yaml_keeps_source(tmp_path: Path):
    files = {"executive-summary.yaml": "- just a list\n"}
    write_planning(tmp_path, files)
    assert vp.main([str(tmp_path), "--rewrite"]) == 1
    assert (tmp_path / "executive-summary.yaml").is_file()
    assert not (tmp_path / "executive-summary.md").exists()


def test_valid_rationale_round_trip_yaml_rewrite(tmp_path: Path):
    write_planning(tmp_path, RATIONALE_YAML_FILES, ledger=VALID_LEDGER)
    assert vp.main([str(tmp_path), "--rewrite"]) == 0
    issues = vp.validate_dir(tmp_path)
    assert error_codes(issues) == set(), [i.format() for i in issues]
    items, _ = vp.parse_planning_dir(tmp_path)
    by_id = {item.id: item for item in items}
    assert by_id["PRD-1.1"].rationale == "r-004"
    assert by_id["PRD-1"].rationale is None


def _migrate_old_es(tmp_path: Path):
    write_planning(tmp_path, OLD_ES_FILES, write_json=False)
    issues = rewrite_planning_dir(tmp_path)
    return issues, (tmp_path / "executive-summary.md").read_text(encoding="utf-8")


def test_rewrite_migrates_old_exec_summary_preserves_item_bodies(tmp_path: Path):
    _, text = _migrate_old_es(tmp_path)
    assert _item_body(text, "ES-2") == (
        "15% of visitors complete purchase without an account."
    )
    assert _item_body(text, "ES-4") == "Must comply with PCI scope limits."


def _migrate_old_prd(tmp_path: Path):
    write_planning(tmp_path, OLD_PRD_FILES, write_json=False)
    issues = rewrite_planning_dir(tmp_path)
    return issues, (tmp_path / "prd.md").read_text(encoding="utf-8")


def test_rewrite_migrates_old_prd_emits_plain_body(tmp_path: Path):
    _, text = _migrate_old_prd(tmp_path)
    assert _item_body(text, "PRD-2") == (
        "As a guest shopper, I can pay without creating an account."
    )
    assert "> As a guest shopper" not in text


def _split_challenge(tmp_path: Path) -> int:
    write_planning(tmp_path, VALID_FILES)
    (tmp_path / "challenge-report.md").write_text(
        OLD_CHALLENGE_REPORT, encoding="utf-8"
    )
    return vp.main([str(tmp_path), "--rewrite"])
