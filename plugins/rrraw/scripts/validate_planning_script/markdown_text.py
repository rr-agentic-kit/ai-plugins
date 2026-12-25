"""Sections, bullets and tables of a markdown file.

Only the subset that rrraw templates use. Fenced code and comments are examples or
hints, never content: a heading, bullet or table row in them does not count.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

_LIST_MARK_RE = re.compile(r"\s*(?:[-*+]|\d{1,9}[.)])\s+")
# A backtick fence has no backtick after its mark: ```code``` is inline code.
_FENCE_RE = re.compile(r"\s*+(?P<mark>`{3,}+(?=[^`]*$)|~{3,}+).*")
_COMMENT_START, _COMMENT_END = "<!--", "-->"
_COMMENT_OR_CODE_RE = re.compile(rf"{_COMMENT_START}|`+")
_HEADING_RE = re.compile(r" {0,3}(?P<level>#{1,2})\s(?P<title>.*)")
_ANY_HEADING_RE = re.compile(r" {0,3}#{1,6}\s.*")
_BULLET_RE = re.compile(r"\s*[-*+]\s++(?P<text>.*)")
_NESTED_INDENT = 2  # less is a sloppy bullet of the same level
_FENCE_SLACK = 3  # a fence that is indented more than this is code in the block
_EMPHASIS_RE = re.compile(r"[*_]+")
_LABEL_RE = re.compile(
    r"\*\*(?P<label>[^*:]+)(?::\s*\*\*|\*\*\s*:)(?P<value>.*)", re.DOTALL
)
_CELL_BORDER_RE = re.compile(r"(?<!\\)\|")
_SEPARATOR_CELL_RE = re.compile(r":?-+:?")
_NOT_APPLICABLE_RE = re.compile(
    r"n/a(?:\s*:\s*(?P<reason>.*)|\b.*)", re.IGNORECASE | re.DOTALL
)
_ANGLE_PLACEHOLDER_RE = re.compile(r"<[^>]*>")
# "Todo list" and `todo.tsx` are content; "TODO later" and "todo: later" are not.
_PLACEHOLDER_RE = re.compile(
    r"(?:…|\.{3}|[-—\u2013]"
    r"|(?-i:TBD|TODO)(?:\s.*)?"
    r"|(?:tbd|todo)(?:[.,:;!?]+(?:\s.*)?|\s*[(—\u2013].*|\s+-\s.*)?)?",
    re.IGNORECASE | re.DOTALL,
)
# One name in code marks, or a list of names: `todo` can be one of them.
_CODE_NAME_RE = re.compile(r"`(?![nN]/[aA]\b)(?=[^`]*\w)[^`]+`")
_NAME_LIST_RE = re.compile(r"[a-z][\w-]*,\s.*", re.DOTALL)

type Cells = tuple[str, ...]


@dataclass(frozen=True)
class Table:
    header: Cells  # lower case
    rows: tuple[Cells, ...]


@dataclass(frozen=True)
class _Bullet:
    indent: int
    text: str


def _comment_start(line: str, position: int) -> int:
    """Where the next comment starts, or -1. In inline code it is no comment."""
    while match := _COMMENT_OR_CODE_RE.search(line, position):
        mark = match[0]
        if mark == _COMMENT_START:
            return match.start()
        code_end = re.compile(rf"(?<!`){mark}(?!`)").search(line, match.end())
        position = code_end.end() if code_end else match.end()
    return -1


def _strip_comments(
    line: str, *, in_comment: bool, ends_later: bool
) -> tuple[str, bool]:
    """The line without comments, and whether one goes on after it.

    A comment that never ends is text; ``ends_later``: an end mark is still to come.
    """
    kept: list[str] = []
    position = 0
    while True:
        if in_comment:
            end = line.find(_COMMENT_END, position)
            if end < 0:
                return "".join(kept), True
            position = end + len(_COMMENT_END)
        start = _comment_start(line, position)
        body = start + len(_COMMENT_START)
        if start < 0 or not (ends_later or _COMMENT_END in line[body:]):
            kept.append(line[position:])
            return "".join(kept), False
        kept.append(line[position:start])
        position, in_comment = body, True


def _width(space: str) -> int:
    return len(space.expandtabs(4))


def _indent(line: str) -> int:
    return _width(line[: len(line) - len(line.lstrip())])


def _closes(line: str, fence: str, indent: int) -> bool:
    mark = line.strip()
    return (
        len(mark) >= len(fence)
        and mark == fence[0] * len(mark)
        and _indent(line) <= indent + _FENCE_SLACK
    )


def _opening_fence(line: str) -> re.Match[str] | None:
    """The code fence that this line opens, also as the text of a list item."""
    list_mark = _LIST_MARK_RE.match(line)
    return _FENCE_RE.fullmatch(line, list_mark.end() if list_mark else 0)


def _lines(text: str) -> Iterator[tuple[str, bool]]:
    """Each line without comments, and whether it belongs to a fenced code block."""
    lines = text.splitlines()
    ends = [number for number, line in enumerate(lines) if _COMMENT_END in line]
    last_end = ends[-1] if ends else -1
    fence = ""
    fence_indent = 0
    in_comment = False
    for number, line in enumerate(lines):
        opening = None if fence or in_comment else _opening_fence(line)
        if fence:
            yield line, True
            if _closes(line, fence, fence_indent):
                fence = ""
        elif opening:
            fence = opening["mark"]
            fence_indent = _width(line[: opening.start("mark")])
            yield line, True
        else:
            visible, in_comment = _strip_comments(
                line, in_comment=in_comment, ends_later=number < last_end
            )
            yield visible, False


def without_comments(text: str) -> str:
    """The text without comments. In code, a comment is code and stays."""
    return "\n".join(line for line, _ in _lines(text))


def _without_emphasis(text: str) -> str:
    text = text.strip()
    return _EMPHASIS_RE.sub("", text).strip() or text  # `*` alone is content


def plain_text(text: str) -> str:
    """The text without emphasis, outer whitespace and outer code marks."""
    return _without_emphasis(text).strip("`").strip()


def not_applicable_reason(text: str) -> str | None:
    """The reason of an ``n/a: <reason>`` text, "" without one; None: not ``n/a``."""
    match = _NOT_APPLICABLE_RE.fullmatch(plain_text(text))
    if match is None:
        return None
    reason = match["reason"] or ""
    return reason if is_filled(reason) else ""


def is_filled(text: str) -> bool:
    """False for an empty text, a template placeholder and ``n/a``."""
    if _ANGLE_PLACEHOLDER_RE.fullmatch(_without_emphasis(text)):
        return False  # in code marks it is a name
    plain = plain_text(text)
    return not (_PLACEHOLDER_RE.fullmatch(plain) or _NOT_APPLICABLE_RE.fullmatch(plain))


def has_names(text: str) -> bool:
    """``is_filled`` for a value made of names, where `` `todo` `` is one."""
    names = _without_emphasis(text)
    return bool(
        _CODE_NAME_RE.fullmatch(names) or _NAME_LIST_RE.fullmatch(names)
    ) or is_filled(text)


def _content(text: str) -> str:
    return "\n".join(line for line, is_code in _lines(text) if not is_code)


def sections(body: str) -> dict[str, str]:
    """Title -> text of every ``##`` section, with its code but without comments."""
    found: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line, is_code in _lines(body):
        heading = None if is_code else _HEADING_RE.fullmatch(line)
        if heading is None:
            if current is not None:
                current.append(line)
        elif heading["level"] == "##":
            title = heading["title"].strip().rstrip("#").strip()
            current = found.setdefault(title, [])
        else:
            current = None
    return {title: "\n".join(lines) for title, lines in found.items()}


def _bullets(text: str) -> list[_Bullet]:
    """Every bullet of any depth, with the lines that continue it.

    After a blank line, only a line indented deeper than a bullet continues it,
    and it goes to the innermost such bullet.
    """
    found: list[tuple[int, list[str]]] = []
    open_bullets: list[tuple[int, list[str]]] = []  # each is nested in the one before
    after_blank = False
    for line in _content(text).splitlines():
        match = _BULLET_RE.fullmatch(line)
        content, indent = line.strip(), _indent(line)
        if _ANY_HEADING_RE.fullmatch(line):
            open_bullets.clear()
        elif match or (after_blank and content):
            while open_bullets and open_bullets[-1][0] >= indent:
                open_bullets.pop()
        if match:
            open_bullets.append((indent, [match["text"]]))
            found.append(open_bullets[-1])
        elif open_bullets and content:
            open_bullets[-1][1].append(content)
        after_blank = not content
    return [_Bullet(indent, "\n".join(lines)) for indent, lines in found]


def _is_nested(bullet: _Bullet, indent: int) -> bool:
    return bullet.indent >= indent + _NESTED_INDENT


def top_bullets(text: str) -> list[str]:
    """The bullets of the first level, each with the bullets nested in it."""
    found: list[tuple[int, list[str]]] = []
    for bullet in _bullets(text):
        if found and _is_nested(bullet, found[-1][0]):
            found[-1][1].append(bullet.text)
        else:
            found.append((bullet.indent, [bullet.text]))
    return ["\n".join(texts) for _, texts in found]


def labelled_bullets(text: str, labels: tuple[str, ...]) -> dict[str, str]:
    """Label -> text of the ``- **Label:** text`` bullets, nested bullets included.

    Another bullet of the same level belongs to none of ``labels``.
    """
    known = {label.casefold(): label for label in labels}
    found: dict[str, list[str]] = {}
    current: tuple[int, list[str]] | None = None
    for bullet in _bullets(text):
        match = _LABEL_RE.fullmatch(bullet.text)
        label = known.get(match["label"].strip().casefold()) if match else None
        if match and label:
            found[label] = [match["value"]]
            current = (bullet.indent, found[label])
        elif current and _is_nested(bullet, current[0]):
            current[1].append(bullet.text)
        else:
            current = None
    return {label: "\n".join(texts).strip() for label, texts in found.items()}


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
