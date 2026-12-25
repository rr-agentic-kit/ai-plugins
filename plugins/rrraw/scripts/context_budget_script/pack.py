"""Size of a context pack: whole files and markdown sections, measured together."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .constants import tier_for
from .tokenize import count_tokens

_HEADING_RE = re.compile(r" {0,3}(?P<marks>#{1,6})(?:[ \t](?P<title>.*))?")
_LIST_MARK = r"\s*(?:[-*+]|\d{1,9}[.)])\s+"
_FENCE_RE = re.compile(r"(?:" + _LIST_MARK + r"|\s*)(?P<mark>`{3,}(?=[^`]*$)|~{3,}).*")
# HTML in which markdown does not count, up to its end mark.
_HTML_START = r"(?:" + _LIST_MARK + r"| {0,3})<"
_COMMENT_RE = re.compile(_HTML_START + r"!--")
_RAW_TAG_RE = re.compile(
    _HTML_START + r"(?:pre|script|style|textarea)(?=[\s>]|$)", re.IGNORECASE
)
# Lower case. As in CommonMark, "--!>" does not end a comment.
_COMMENT_ENDS = ("-->",)
_RAW_TAG_ENDS = ("</pre>", "</script>", "</style>", "</textarea>")
_LINK_RE = re.compile(r"!?\[([^\[\]]*)\]\((?:[^()]++|\([^()]*\))*+\)")
_ID_RE = re.compile(r"\w+(?:-\w+)+")
_AFTER_ID_RE = re.compile(r":|\s+[-\u2013\u2014]\s")
_NOT_IN_SLUG_RE = re.compile(r"[^\w\- ]")
_FRONTMATTER_MARK = "---"


class PackError(Exception):
    """One or more items cannot be measured; the message has a line for each."""


@dataclass(frozen=True)
class _Section:
    path: Path
    anchor: str | None  # None: the whole file
    first: int  # line numbers, from 1
    last: int
    text: str


@dataclass(frozen=True)
class _Heading:
    line: int  # from 1
    level: int
    slug: str
    id: str  # ``adr-3`` in "ADR-3: Hosted fields"; "" without one


def _without_closing_marks(title: str) -> str:
    """``Flow ##`` is the heading Flow; ``C#`` stays."""
    title = title.strip()
    bare = title.rstrip("#")
    return title if bare and not bare[-1].isspace() else bare


def _slug(title: str) -> str:
    """The anchor GitHub gives a heading, without the counter of a repeated one."""
    text = _NOT_IN_SLUG_RE.sub("", _LINK_RE.sub(r"\1", title).strip().lower())
    return text.replace(" ", "-")


def _id(title: str) -> str:
    """The id a heading starts with, "" without one.

    "ADR-3 Hosted", "ADR-3: Hosted" and "eac-pay: pays" have one. "ADR-3.1" and
    "Pre-launch list" have none.
    """
    title = re.sub("[`*]", "", _LINK_RE.sub(r"\1", title))
    found = _ID_RE.match(title)
    if not found:
        return ""
    rest = title[found.end() :]
    numbered = found[0].rpartition("-")[2].isdecimal()
    if _AFTER_ID_RE.match(rest) or (numbered and (not rest or rest[0].isspace())):
        return found[0].lower()
    return ""


def _frontmatter_end(lines: Sequence[str]) -> int:
    """Number of lines the frontmatter takes, 0 without one."""
    if not lines or lines[0].rstrip() != _FRONTMATTER_MARK:
        return 0
    for number, line in enumerate(lines[1:], start=2):
        if line.rstrip() == _FRONTMATTER_MARK:
            return number
    return 0


def _html_ends(line: str) -> tuple[str, ...]:
    """The marks that can end the raw HTML that starts on this line, if any does."""
    if _COMMENT_RE.match(line):
        return _COMMENT_ENDS
    return _RAW_TAG_ENDS if _RAW_TAG_RE.match(line) else ()


def _headings(lines: Sequence[str]) -> Iterator[_Heading]:
    """Headings outside frontmatter, code fences, HTML comments and ``<pre>``."""
    start = _frontmatter_end(lines)
    fence = ""
    html_ends: tuple[str, ...] = ()
    for number, line in enumerate(lines[start:], start=start + 1):
        if fence:
            mark = line.strip()
            if len(mark) >= len(fence) and mark == fence[0] * len(mark):
                fence = ""
        elif ends := html_ends or _html_ends(line):
            lowered = line.lower()
            html_ends = () if any(end in lowered for end in ends) else ends
        elif opening := _FENCE_RE.fullmatch(line):
            fence = opening["mark"]
        elif heading := _HEADING_RE.fullmatch(line):
            title = _without_closing_marks(heading["title"] or "")
            yield _Heading(number, len(heading["marks"]), _slug(title), _id(title))


def _find(headings: Sequence[_Heading], anchor: str) -> _Heading:
    """The heading with this anchor, else the only one that starts with it as its id.

    ``adr-3`` finds ``ADR-3: Hosted fields``, not ``ADR-30``. ``eac-pay`` does not
    find ``eac-pay-as-guest``, nor ``refund`` a ``Refund history``.
    """
    wanted = anchor.lower()
    found = [h for h in headings if h.slug == wanted]
    if not found:
        found = [h for h in headings if wanted and h.id == wanted]
    if not found:
        raise PackError("no such heading")
    if len(found) > 1:
        numbers = ", ".join(str(heading.line) for heading in found)
        raise PackError(f"more than one heading fits, on lines {numbers}")
    return found[0]


def _inside(path: Path) -> Path:
    """The real path. PackError: it leads out of the folder the pack is measured in."""
    real = path.resolve()
    if not real.is_relative_to(Path.cwd().resolve()):
        raise PackError("outside the working folder")
    return real


def _read(path: Path) -> str:
    if not path.is_file():
        raise PackError("not a file")
    try:
        # Not read_text: it makes a line end of a lone "\r".
        return path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as exc:
        raise PackError(f"cannot read: {exc}") from exc


def _read_item(item: str) -> _Section:
    """Resolve ``path`` or ``path#anchor``. PackError: it cannot be measured."""
    whole = _inside(Path(item))
    if whole.is_file() or "#" not in item:
        text = _read(whole)
        last = len(text.split("\n")) - text.endswith("\n")
        return _Section(whole, None, 1, last, text)
    name, anchor = item.rsplit("#", 1)
    path = _inside(Path(name))
    # Only "\n" ends a line here, as in the tools that read a range of lines.
    lines = _read(path).split("\n")
    headings = list(_headings(lines))
    start = _find(headings, anchor)
    after = (h.line for h in headings if h.line > start.line and h.level <= start.level)
    last = next(after, len(lines) + (lines[-1] != "")) - 1
    text = "\n".join(lines[start.line - 1 : last])
    return _Section(path, anchor, start.line, last, text)


def _is_inside(inner: _Section, outer: _Section) -> bool:
    return (
        inner.path == outer.path
        and outer.first <= inner.first
        and inner.last <= outer.last
    )


def _read_items(items: Sequence[str]) -> list[_Section]:
    """Resolve every item. PackError names all that fail.

    An item that lies inside another one is left out. Sections nest, so two items
    never overlap in part.
    """
    sections: dict[tuple[Path, int, int], _Section] = {}
    problems: list[str] = []
    for item in items:
        try:
            section = _read_item(item)
        except PackError as exc:
            problems.append(f"{item}: {exc}")
        else:
            key = (section.path, section.first, section.last)
            sections.setdefault(key, section)
    if problems:
        raise PackError("\n".join(problems))
    found = list(sections.values())
    return [
        section
        for section in found
        if not any(o is not section and _is_inside(section, o) for o in found)
    ]


def measure_pack(items: Sequence[str]) -> dict[str, Any]:
    """Tokens of every item, their total and its tier. The same text counts once."""
    files: list[dict[str, Any]] = [
        {
            "path": str(section.path),
            "anchor": section.anchor,
            "lines": [section.first, section.last],
            "tokens": count_tokens(section.text),
        }
        for section in _read_items(items)
    ]
    total = sum(file["tokens"] for file in files)
    return {"files": files, "tokens": total, "tier": tier_for(total)}
