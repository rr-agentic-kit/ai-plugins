"""Sections, bullets and tables of a markdown file.

Only the subset that rrraw templates use. Fenced code and comments are examples or
hints, never content: a heading, bullet or table row in them does not count.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

_FENCE_RE = re.compile(r" {0,3}(?P<mark>`{3,}|~{3,})(?P<rest>.*)")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_HEADING_RE = re.compile(r" {0,3}(?P<level>#{1,2})\s+(?P<title>.*?)\s*#*\s*")
_BULLET_RE = re.compile(r"\s*[-*+]\s+(?P<text>.*)")
_LABEL_RE = re.compile(
    r"\*\*(?P<label>[^*:]+?)\s*(?::\s*\*\*|\*\*\s*:)\s*(?P<value>.*)", re.DOTALL
)
_CELL_BORDER_RE = re.compile(r"(?<!\\)\|")
_SEPARATOR_CELL_RE = re.compile(r":?-+:?")
_NOT_APPLICABLE_RE = re.compile(
    r"n/a(?:\s*:\s*(?P<reason>.*)|\b.*)", re.IGNORECASE | re.DOTALL
)
_PLACEHOLDER_RE = re.compile(r"(?:<[^>]*>|…|\.{3}|[-—\u2013]|tbd|todo)?", re.IGNORECASE)

type Cells = tuple[str, ...]


@dataclass(frozen=True)
class Table:
    header: Cells  # lower case
    rows: tuple[Cells, ...]


def _lines(text: str) -> Iterator[tuple[str, bool]]:
    """Each line, and whether it belongs to a fenced code block."""
    fence = ""
    for line in text.splitlines():
        match = _FENCE_RE.fullmatch(line)
        mark = match["mark"] if match else ""
        if fence:
            yield line, True
            if match and mark.startswith(fence) and not match["rest"].strip():
                fence = ""
        elif match:
            fence = mark
            yield line, True
        else:
            yield line, False


def without_comments(text: str) -> str:
    return _COMMENT_RE.sub("", text)


def plain_text(text: str) -> str:
    """The text without comments, outer whitespace and outer code marks."""
    return without_comments(text).strip().strip("`").strip()


def not_applicable_reason(text: str) -> str | None:
    """The reason of an ``n/a: <reason>`` text, "" without one; None: not ``n/a``."""
    match = _NOT_APPLICABLE_RE.fullmatch(plain_text(text))
    if match is None:
        return None
    reason = match["reason"] or ""
    return reason if is_filled(reason) else ""


def is_filled(text: str) -> bool:
    """False for an empty text, a template placeholder and ``n/a``."""
    plain = plain_text(text)
    return not (_PLACEHOLDER_RE.fullmatch(plain) or _NOT_APPLICABLE_RE.fullmatch(plain))


def _content(text: str) -> str:
    return without_comments(
        "\n".join(line for line, is_code in _lines(text) if not is_code)
    )


def sections(body: str) -> dict[str, str]:
    """Title -> text of every ``##`` section, code included."""
    found: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line, is_code in _lines(body):
        heading = None if is_code else _HEADING_RE.fullmatch(line)
        if heading is None:
            if current is not None:
                current.append(line)
        elif heading["level"] == "##":
            current = found.setdefault(heading["title"], [])
        else:
            current = None
    return {title: "\n".join(lines) for title, lines in found.items()}


def bullets(text: str) -> list[str]:
    """Every bullet of any depth, with the lines that continue it."""
    found: list[str] = []
    for line in _content(text).splitlines():
        match = _BULLET_RE.fullmatch(line)
        if match:
            found.append(match["text"])
        elif found and line.strip():
            found[-1] += f"\n{line.strip()}"
    return found


def labelled_bullets(text: str, labels: tuple[str, ...]) -> dict[str, str]:
    """Label -> text of the ``- **Label:** text`` bullets.

    A bullet without one of ``labels`` is a detail of the bullet above it.
    """
    known = {label.casefold(): label for label in labels}
    found: dict[str, str] = {}
    current: str | None = None
    for bullet in bullets(text):
        match = _LABEL_RE.fullmatch(bullet)
        label = known.get(match["label"].casefold()) if match else None
        if match and label:
            current = label
            found[label] = match["value"].strip()
        elif current:
            found[current] = f"{found[current]}\n{bullet}".strip()
    return found


def _cells(line: str) -> Cells:
    inner = line.strip().removeprefix("|")
    cells = _CELL_BORDER_RE.split(inner)
    if len(cells) > 1 and not cells[-1].strip():  # the closing border
        cells = cells[:-1]
    return tuple(cell.replace(r"\|", "|").strip() for cell in cells)


def _pipe_blocks(text: str) -> Iterator[tuple[list[str], bool]]:
    """Runs of lines with ``|``, and whether only blank lines part it from the last."""
    block: list[str] = []
    follows = False
    for line in [*_content(text).splitlines(), ""]:
        if "|" in line:
            block.append(line)
            continue
        if block:
            yield block, follows
            block, follows = [], True
        if line.strip():
            follows = False


def _tables(text: str) -> list[Table]:
    """Every table. Rows that a blank line cuts off still belong to their table."""
    found: list[tuple[Cells, list[Cells]]] = []
    for block, follows in _pipe_blocks(text):
        rows = [_cells(line) for line in block]
        if len(rows) > 1 and all(_SEPARATOR_CELL_RE.fullmatch(c) for c in rows[1]):
            found.append((rows[0], rows[2:]))
        elif found and follows and block[0].lstrip().startswith("|"):
            found[-1][1].extend(rows)
    return [
        Table(tuple(name.strip("`* ").lower() for name in header), tuple(rows))
        for header, rows in found
    ]


def tables_with(text: str, columns: tuple[str, ...]) -> list[Table]:
    """The tables that have all of ``columns``."""
    return [table for table in _tables(text) if set(columns) <= set(table.header)]


def row_cells(table: Table, row: Cells) -> Mapping[str, str] | None:
    """Column -> cell, or None when the row has too many or too few cells."""
    if len(row) != len(table.header):
        return None
    return dict(zip(table.header, row, strict=True))
