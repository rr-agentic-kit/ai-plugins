"""Block parsing and rendering helpers for planning shape migrations."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .constants import (
    ATX_HEADING_RE,
    BODY_QUOTE_RE,
    CANONICAL_KEY_ORDER,
    EM_DASH,
    FRONTMATTER_RE,
    HEADING_RE,
    INLINE_KEY_RE,
    LIST_META_RE,
    META_SPLIT_RE,
    NULL_SENTINELS,
    YAML_KEY_MAP,
)
from .parse import parse_inline_meta_line

MOSCOW_SHOULD_COULD_RE = re.compile(r"_moscow_:\s*(Should|Could)\b")
FUNCTIONAL_DELIVERABLES_HEADING = "## Functional deliverables"
RELEASE_PHASING_RE = re.compile(
    r"^##\s+Release phasing\s*$",
    re.IGNORECASE | re.MULTILINE,
)


def _display_value(raw: str) -> str:
    if raw.strip() in NULL_SENTINELS:
        return EM_DASH
    return raw.strip()


def _format_meta_line(meta: dict[str, str]) -> str:
    parts = [
        f"_{key}_: {_display_value(meta[key])}"
        for key in CANONICAL_KEY_ORDER
        if key in meta
    ]
    return " | ".join(parts)


def _emit_plain_body(body: str) -> str:
    """Emit canonical plain leaf body; strip stale `>` prefixes on ingest."""
    stripped = body.strip("\n")
    if not stripped.strip():
        return ""
    lines: list[str] = []
    for line in stripped.splitlines():
        match = BODY_QUOTE_RE.match(line)
        lines.append(match.group(1) if match else line)
    return "\n".join(lines)


def _normalize_section(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().lower())


def _section_has_functional_deliverables(text: str) -> bool:
    for line in text.splitlines():
        match = ATX_HEADING_RE.match(line)
        if match and _normalize_section(line.lstrip("#").strip()) == (
            "functional deliverables"
        ):
            return True
    return False


def _has_should_or_could_moscow(text: str) -> bool:
    return MOSCOW_SHOULD_COULD_RE.search(text) is not None


def _is_old_es_shape(text: str) -> bool:
    if _section_has_functional_deliverables(text):
        return False
    return _has_should_or_could_moscow(text)


def _is_old_prd_shape(text: str) -> bool:
    return RELEASE_PHASING_RE.search(text) is not None


@dataclass
class _DocBlock:
    kind: str
    lines: list[str] = field(default_factory=list)
    section: str | None = None
    item_id: str | None = None
    meta: dict[str, str] = field(default_factory=dict)
    body: str = ""


def _parse_meta_line(line: str) -> dict[str, str]:
    if INLINE_KEY_RE.match(line.strip()) or META_SPLIT_RE.search(line):
        meta, _ = parse_inline_meta_line(line)
        return meta
    return {}


def _skip_blank_lines(lines: list[str], index: int) -> int:
    while index < len(lines) and not lines[index].strip():
        index += 1
    return index


def _consume_list_meta(lines: list[str], index: int, block: _DocBlock) -> int:
    while index < len(lines) and LIST_META_RE.match(lines[index]):
        meta_match = LIST_META_RE.match(lines[index])
        if meta_match:
            raw_key = meta_match.group(1).strip()
            key = YAML_KEY_MAP.get(raw_key, raw_key.lower())
            block.meta[key] = meta_match.group(2).strip()
        block.lines.append(lines[index])
        index += 1
    return index


def _consume_item_meta(lines: list[str], index: int, block: _DocBlock) -> int:
    if index >= len(lines):
        return index
    if LIST_META_RE.match(lines[index]):
        return _consume_list_meta(lines, index, block)
    if INLINE_KEY_RE.match(lines[index].strip()) or META_SPLIT_RE.search(lines[index]):
        block.meta = _parse_meta_line(lines[index])
        block.lines.append(lines[index])
        return index + 1
    return index


def _consume_item_body(lines: list[str], index: int) -> tuple[str, int]:
    body_lines: list[str] = []
    while index < len(lines):
        peek = lines[index]
        if HEADING_RE.match(peek) or (
            ATX_HEADING_RE.match(peek) and not peek.startswith("###")
        ):
            break
        body_lines.append(peek)
        index += 1
    return "\n".join(body_lines).strip("\n"), index


def _parse_item_block(
    lines: list[str], index: int, line: str, current_section: str | None
) -> tuple[_DocBlock, int]:
    item_match = HEADING_RE.match(line)
    if not item_match:
        raise ValueError("expected item heading")
    item_id = f"{item_match.group(2)}-{item_match.group(3)}"
    block = _DocBlock(
        kind="item",
        lines=[line],
        section=current_section,
        item_id=item_id,
    )
    index += 1
    index = _skip_blank_lines(lines, index)
    index = _consume_item_meta(lines, index, block)
    block.body, index = _consume_item_body(lines, index)
    return block, index


def _parse_section_block(
    line: str,
) -> tuple[_DocBlock, str | None]:
    title = line.lstrip("#").strip()
    if line.startswith("# ") and not line.startswith("## "):
        return _DocBlock(kind="title", lines=[line]), None
    return _DocBlock(kind="prose", lines=[line], section=title), title


def _split_doc_blocks(text: str) -> tuple[str, list[_DocBlock]]:
    lines = text.splitlines()
    frontmatter = ""
    start = 0
    match = FRONTMATTER_RE.match(text)
    if match:
        frontmatter = match.group(0)
        start = text[: match.end()].count("\n") + 1
    blocks: list[_DocBlock] = []
    current_section: str | None = None
    index = start
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        if HEADING_RE.match(line):
            block, index = _parse_item_block(lines, index, line, current_section)
            blocks.append(block)
            continue
        if ATX_HEADING_RE.match(line):
            block, section = _parse_section_block(line)
            if section is not None:
                current_section = section
            blocks.append(block)
            index += 1
            continue
        blocks.append(_DocBlock(kind="text", lines=[line]))
        index += 1
    return frontmatter, blocks


def _strip_moscow_meta(meta: dict[str, str]) -> dict[str, str]:
    return {key: value for key, value in meta.items() if key != "moscow"}


def _render_item_block(block: _DocBlock) -> list[str]:
    out = list(block.lines[:1])
    if block.meta:
        out.append(_format_meta_line(block.meta))
    if block.body.strip():
        out.append("")
        out.append(_emit_plain_body(block.body))
    return out


def _rebuild_document(frontmatter: str, blocks: list[_DocBlock]) -> str:
    parts: list[str] = []
    if frontmatter:
        parts.append(frontmatter.rstrip("\n"))
    body_lines: list[str] = []
    for block in blocks:
        if block.kind == "item":
            rendered = _render_item_block(block)
            if body_lines and body_lines[-1].strip():
                body_lines.append("")
            body_lines.extend(rendered)
        else:
            if body_lines and body_lines[-1].strip() and block.lines:
                body_lines.append("")
            body_lines.extend(block.lines)
    parts.extend(body_lines)
    text = "\n".join(parts)
    if text and not text.endswith("\n"):
        text += "\n"
    return text
