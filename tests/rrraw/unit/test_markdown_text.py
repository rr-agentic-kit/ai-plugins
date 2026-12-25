"""Markdown subset of the delivery check: code, comments, bullets, tables."""

from __future__ import annotations

import pytest
from validate_planning_script.markdown_text import (
    has_names,
    is_filled,
    labelled_bullets,
    not_applicable_reason,
    row_cells,
    sections,
    tables_with,
    top_bullets,
    without_comments,
)

LABELS = ("Flag", "Alert")


# --- code and comments


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("## A\n<!--\n## B\n-->\ntext", {"A": "\n\n\ntext"}),
        ("<!-- ## A\n-->\n## B\ntext", {"B": "text"}),
        ("## A\n<!--\n```\n-->\n## B\ntext", {"A": "\n\n", "B": "text"}),
        ("## A\n`<!--` starts it\n## B\n`-->` ends it", None),
        ("## A\n```\n<!--\n```\n## B\n-->", None),
        ("## A\nnever closed <!--\n## B\ntext", None),
        ("## A\na <!-- x --> b <!-- y -->\n## B\n", {"A": "a  b ", "B": ""}),
        ("## A\n`open <!-- x --> code\n## B\n", {"A": "`open  code", "B": ""}),
    ],
    ids=[
        "heading in a comment",
        "comment around the first heading",
        "fence in a comment",
        "marks in inline code",
        "mark in a code block",
        "comment without an end",
        "two comments in a line",
        "code mark without an end",
    ],
)
def test_comments_are_removed_before_sections(
    body: str, expected: dict[str, str] | None
):
    found = sections(body)
    if expected is None:  # nothing is a comment, so nothing is lost
        assert list(found) == ["A", "B"]
        assert without_comments(body) == body
    else:
        assert found == expected


@pytest.mark.parametrize(
    "block",
    [
        "```\n## X\n```",
        "~~~ `js`\n## X\n~~~",
        "````\n```\n## X\n````",
        "```\n~~~\n## X\n```",
        "```\n``` js\n## X\n```",
        "- ```sh\n  ## X\n  ```",
        "1. ```\n   ## X\n   ```",
        "```\n## X\n````",
        "```\n## X\n   ```",
        "```\n    ```sh\n    ```\n## X\n```",
        "- ```\n      ```\n  ## X\n  ```",
        "\t```\n## X\n\t   ```",
    ],
)
def test_heading_in_a_code_block_is_code(block: str):
    assert sections(f"## A\n{block}\n## B\n") == {"A": block, "B": ""}


def test_inline_code_with_three_marks_opens_no_block():
    assert list(sections("## A\n```npm test``` passes\n## B\n")) == ["A", "B"]


def test_sections_end_at_a_top_heading_and_a_repeated_one_goes_on():
    body = "## A ##\none\n### sub\n# Other\nlost\n## B\ntwo\n## A\nthree"
    assert sections(body) == {"A": "one\n### sub\nthree", "B": "two"}


def test_heading_with_many_spaces_is_read_in_linear_time():
    title = "a" + " " * 50_000 + "b"
    assert sections(f"## {title}\ntext") == {title: "text"}


# --- values


@pytest.mark.parametrize(
    "text",
    [
        *("", " ", "…", "...", "-", "\u2013", "<reason>", " <reason> ", "``"),
        *("TBD", "tbd", "TBD.", "TODO", "TODO: later", "todo: later", "TODO later"),
        *("**TBD**", "_todo_: later", "**<reason>**", "*n/a*", "`todo`"),
        *("TBD (ask the team)", "tbd - later", "n/a", "N/A: x", "`n/a`"),
    ],
)
def test_placeholder_is_not_filled(text: str):
    assert not is_filled(text)


@pytest.mark.parametrize(
    "text",
    [
        "x",
        "`<Checkout>`",
        "<a> and <b>",
        "Todo list",
        "`todo.tsx`",
        "n/abc",
        "0",
        "*",
        "**x**",
    ],
)
def test_content_is_filled(text: str):
    assert is_filled(text)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("n/a: no KPI", "no KPI"),
        ("n/a", ""),
        ("n/a: TBD", ""),
        ("n/a: <reason>", ""),
        ("no KPI", None),
    ],
)
def test_not_applicable_reason(text: str, reason: str | None):
    assert not_applicable_reason(text) == reason


@pytest.mark.parametrize(
    "text", ["`todo`", "`TBD`", "**`todo`**", "todo, settings", "`<Checkout>`", "x"]
)
def test_name_that_looks_like_a_placeholder(text: str):
    assert has_names(text)


@pytest.mark.parametrize(
    "text", ["", "``", "` `", "`…`", "`n/a`", "n/a, later", "todo", "TBD", "todo: x"]
)
def test_value_without_a_name(text: str):
    assert not has_names(text)


# --- bullets


def test_nested_bullets_belong_to_the_bullet_above():
    text = "- a\n  goes on\n  - b\n    - c\n* d\n - e"
    assert top_bullets(text) == ["a\ngoes on\nb\nc", "d", "e"]


@pytest.mark.parametrize(
    ("rest", "expected"),
    [
        ("goes on", "goes on"),
        ("  goes on\nand on", "goes on\nand on"),
        ("\n  goes on\nand on", "goes on\nand on"),
        ("\t- goes on", "goes on"),
        ("  - a\n\n    b\n\n  c", "c\na\nb"),  # own text first
        ("\nSee the runbook.", ""),
        ("\nSee the runbook.\nIt is long.", ""),
        ("\n### Notes\ntext", ""),
        ("### Notes\n\n  text", ""),
        ("  - a\n\nSee the runbook.", "a"),
    ],
)
def test_lines_that_continue_a_bullet(rest: str, expected: str):
    assert labelled_bullets(f"- **Flag:**\n{rest}", LABELS) == {"Flag": expected}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("- **Flag:** a\n- **Alert:** b", {"Flag": "a", "Alert": "b"}),
        ("- **flag**: a\n- **ALERT** : b", {"Flag": "a", "Alert": "b"}),
        ("- **Flag:**\n  - a\n  - **Owner:** b", {"Flag": "a\n**Owner:** b"}),
        ("- **Flag:**\n- **Owner:** b", {"Flag": ""}),
        ("- **Flag:**\n- b", {"Flag": ""}),
        ("- **Flag:**\n- b\n  - c", {"Flag": ""}),
        ("  - **Flag:**\n- b", {"Flag": ""}),
    ],
)
def test_labelled_bullets(text: str, expected: dict[str, str]):
    assert labelled_bullets(text, LABELS) == expected


# --- tables


@pytest.mark.parametrize(
    ("between", "rows"),
    [
        ("", ["1", "2"]),
        ("\n", ["1", "2"]),
        ("\nThe others:\n\n", ["1"]),
    ],
)
def test_only_blank_lines_keep_a_table_together(between: str, rows: list[str]):
    text = f"| id | b |\n|---|---|\n| 1 | x |\n{between}| 2 | y |\n"
    [table] = tables_with(text, ("id",))
    assert [row[0] for row in table.rows] == rows


def test_prose_with_a_pipe_after_a_table_is_no_row():
    text = "| id | b |\n|---|---|\n| 1 | x |\n\nuse a | b\n"
    [table] = tables_with(text, ("id",))
    assert [row_cells(table, row) for row in table.rows] == [{"id": "1", "b": "x"}]
