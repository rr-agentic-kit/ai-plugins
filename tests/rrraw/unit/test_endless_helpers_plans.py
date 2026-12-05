"""Plan-file parsing helpers of endless_test_helpers.cli (s-test-endless)."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest
from endless_test_helpers import cli


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


# --- _load_frontmatter -------------------------------------------------------


def test_load_frontmatter_parses_list_int_quoted_and_plain(tmp_path):
    plan = _write(
        tmp_path / "trp-a.md",
        "---\n"
        "target_files: [a/b.py, 'c.py', \"d.md\"]\n"
        "empty_list: []\n"
        "pack_sequence: 3\n"
        'title: "Quoted title"\n'
        "single: 'x'\n"
        "branch: review-fix/x\n"
        "url: http://host:80/p\n"
        "negative: -1\n"
        "---\n"
        "body\n",
    )

    assert cli._load_frontmatter(plan) == {
        "target_files": ["a/b.py", "c.py", "d.md"],
        "empty_list": [],
        "pack_sequence": 3,
        "title": "Quoted title",
        "single": "x",
        "branch": "review-fix/x",
        "url": "http://host:80/p",
        "negative": "-1",
    }


def test_load_frontmatter_skips_comment_and_colonless_lines(tmp_path):
    plan = _write(
        tmp_path / "trp-a.md",
        "---\n# note: ignored\nno colon here\n\nkeep: yes\n---\nbody\n",
    )

    assert cli._load_frontmatter(plan) == {"keep": "yes"}


def test_load_frontmatter_without_opening_fence_is_empty(tmp_path):
    plan = _write(tmp_path / "trp-a.md", "key: value\n---\nbody\n")

    assert cli._load_frontmatter(plan) == {}


def test_load_frontmatter_unterminated_fence_is_empty(tmp_path):
    plan = _write(tmp_path / "trp-a.md", "---\nkey: value\nmore: 1\n")

    assert cli._load_frontmatter(plan) == {}


# --- _plan_paths -------------------------------------------------------------


def _plans_dir(tmp_path: Path) -> Path:
    plans = tmp_path / "plans"
    plans.mkdir()
    _write(plans / "trp-beta-02.md", "no chunk word here\n")
    _write(plans / "trp-alpha-01.md", "plain\n")
    _write(plans / "trp-gamma-03.md", "mentions plugins/rrraw somewhere\n")
    _write(plans / "notes.md", "alpha plugins/rrraw\n")
    return plans


def test_plan_paths_without_chunk_returns_sorted_trp_files_only(tmp_path):
    plans = _plans_dir(tmp_path)

    assert [p.name for p in cli._plan_paths(plans, None)] == [
        "trp-alpha-01.md",
        "trp-beta-02.md",
        "trp-gamma-03.md",
    ]


def test_plan_paths_chunk_matches_filename(tmp_path):
    plans = _plans_dir(tmp_path)

    assert [p.name for p in cli._plan_paths(plans, "beta")] == ["trp-beta-02.md"]


def test_plan_paths_chunk_matches_body(tmp_path):
    plans = _plans_dir(tmp_path)

    assert [p.name for p in cli._plan_paths(plans, "plugins/rrraw")] == [
        "trp-gamma-03.md"
    ]


def test_plan_paths_chunk_without_match_is_empty(tmp_path):
    plans = _plans_dir(tmp_path)

    assert cli._plan_paths(plans, "zeta") == []


# --- _file_set ---------------------------------------------------------------


def test_file_set_prefers_frontmatter_target_files(tmp_path):
    plan = _write(tmp_path / "trp-a.md", "body mentions `ignored/body.py`\n")

    assert cli._file_set(plan, {"target_files": ["a/b.py", "c.py"]}) == {
        "a/b.py",
        "c.py",
    }


def test_file_set_scrapes_backticked_body_paths_when_no_target_files(tmp_path):
    plan = _write(
        tmp_path / "trp-a.md",
        "Edit `src/x.py` and `README.md` but not `plain` or `Step`.\n"
        "Also `tests/y.py` twice: `tests/y.py`.\n",
    )

    assert cli._file_set(plan, {}) == {"src/x.py", "README.md", "tests/y.py"}


def test_file_set_empty_target_files_falls_back_to_body(tmp_path):
    plan = _write(tmp_path / "trp-a.md", "see `a/b.py`\n")

    assert cli._file_set(plan, {"target_files": []}) == {"a/b.py"}


def test_file_set_no_backticks_is_empty(tmp_path):
    plan = _write(tmp_path / "trp-a.md", "nothing to see\n")

    assert cli._file_set(plan, {}) == set()


# --- _grouping_label ---------------------------------------------------------


def test_grouping_label_empty_set_is_none_marker():
    assert cli._grouping_label(set()) == "(none)"


def test_grouping_label_single_part_path_is_itself():
    assert cli._grouping_label({"setup.py"}) == "setup.py"


def test_grouping_label_uses_first_two_segments():
    assert cli._grouping_label({"tests/rrraw/unit/a.py"}) == "tests/rrraw"


def test_grouping_label_returns_min_prefix():
    files = {"tests/rrraw/unit/a.py", "plugins/rrraw/scripts/x.py", "setup.py"}

    assert cli._grouping_label(files) == "plugins/rrraw"


# --- cmd_manifest_table ------------------------------------------------------


def test_manifest_table_renders_header_and_rows(tmp_path, capsys):
    plans = tmp_path / "plans"
    plans.mkdir()
    first = _write(
        plans / "trp-a-01.md",
        "---\n"
        "pack_sequence: 1\n"
        "branch: review-fix/a\n"
        "parallel_group: g1\n"
        "target_files: [tests/rrraw/unit/a.py]\n"
        "---\n",
    )
    second = _write(
        plans / "trp-b-02.md",
        "---\n"
        "pack_sequence: 2\n"
        "branch: review-fix/b\n"
        f"sequential_after: {first}\n"
        "---\n"
        "touches `plugins/rrraw/x.py`\n",
    )

    rc = cli.cmd_manifest_table(argparse.Namespace(plans_dir=str(plans), iteration="4"))

    assert rc == 0
    assert capsys.readouterr().out.splitlines() == [
        "## Endless add-test — iteration 4 / Work-pack dispatch",
        "",
        "| pack_sequence | plan_path | branch_name | sequential_after | "
        "parallel_group | Grouping (heuristic) |",
        "| --- | --- | --- | --- | --- | --- |",
        f"| 1 | {first} | review-fix/a |  | g1 | tests/rrraw |",
        f"| 2 | {second} | review-fix/b | {first} |  | plugins/rrraw |",
    ]


def test_manifest_table_missing_frontmatter_renders_blank_cells(tmp_path, capsys):
    plans = tmp_path / "plans"
    plans.mkdir()
    bare = _write(plans / "trp-x.md", "no frontmatter\n")

    rc = cli.cmd_manifest_table(argparse.Namespace(plans_dir=str(plans), iteration="1"))

    assert rc == 0
    assert capsys.readouterr().out.splitlines()[4:] == [
        f"|  | {bare} |  |  |  | (none) |"
    ]


@pytest.mark.parametrize("iteration", ["1", "12"])
def test_manifest_table_empty_dir_prints_only_header(tmp_path, capsys, iteration):
    plans = tmp_path / "plans"
    plans.mkdir()

    rc = cli.cmd_manifest_table(
        argparse.Namespace(plans_dir=str(plans), iteration=iteration)
    )

    assert rc == 0
    assert capsys.readouterr().out.splitlines() == [
        f"## Endless add-test — iteration {iteration} / Work-pack dispatch",
        "",
        "| pack_sequence | plan_path | branch_name | sequential_after | "
        "parallel_group | Grouping (heuristic) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
