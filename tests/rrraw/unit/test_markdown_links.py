"""Every relative link and anchor in the plugin's markdown resolves."""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[3] / "plugins" / "rrraw"
FENCE = re.compile(r"\s*(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"`[^`]*`")
LINK = re.compile(r"\]\(([^)\s]+)\)")
HEADING = re.compile(r"#{1,6} +(.+)")


def _prose_lines(text: str) -> list[tuple[int, str]]:
    """Return numbered lines outside fenced code blocks."""
    lines = []
    fence = ""
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if match and not fence:
            fence = match[1]
        elif match and match[1].startswith(fence):
            fence = ""
        elif not fence:
            lines.append((number, line))
    return lines


def _slug(heading: str) -> str:
    """Turn a heading into its GitHub anchor."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


@cache
def _anchors(path: Path) -> frozenset[str]:
    seen: dict[str, int] = {}
    anchors = set()
    for _, line in _prose_lines(path.read_text(encoding="utf-8")):
        if match := HEADING.match(line):
            slug = _slug(match[1])
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            anchors.add(f"{slug}-{count}" if count else slug)
    return frozenset(anchors)


def broken_links(source: Path, root: Path) -> list[str]:
    """Return ``line -> link`` for each link without a target inside ``root``."""
    broken = []
    for number, line in _prose_lines(source.read_text(encoding="utf-8")):
        # A link text may hold code marks; a link inside code marks is an example.
        visible = INLINE_CODE.sub(lambda m: "" if "](" in m[0] else m[0], line)
        for link in LINK.findall(visible):
            if re.match(r"[a-z]+:", link):
                continue
            name, _, anchor = link.partition("#")
            target = (source.parent / name).resolve() if name else source
            missing_anchor = (
                anchor and target.suffix == ".md" and target.is_file()
            ) and anchor not in _anchors(target)
            outside = not target.is_relative_to(root)
            if outside or not target.exists() or missing_anchor:
                broken.append(f"{number} -> {link}")
    return broken


def test_links_in_plugin_markdown_resolve():
    sources = sorted(PLUGIN.rglob("*.md"))

    assert sources
    assert [
        f"{source.relative_to(PLUGIN)}:{link}"
        for source in sources
        for link in broken_links(source, PLUGIN)
    ] == []


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("[a](other.md#second-part)", []),
        ("[a](#own-part)", []),
        ("[a](#own-part-1)", []),
        ("[a](https://example.com/gone.md)", []),
        ("`[a](gone.md)`", []),
        ("[a](gone.md)", ["3 -> gone.md"]),
        ("[a](other.md#third)", ["3 -> other.md#third"]),
        ("[a](#gone)", ["3 -> #gone"]),
        ("[a](../outside.md)", ["3 -> ../outside.md"]),
    ],
)
def test_broken_links_names_only_dead_targets(tmp_path, line, expected):
    root = tmp_path.resolve() / "plugin"
    root.mkdir()
    (tmp_path / "outside.md").write_text("# Not in the install\n")
    (root / "other.md").write_text("# Other\n\n## Second `part`\n")
    page = root / "page.md"
    page.write_text(f"# Own part\n\n{line}\n\n```\n[b](gone.md)\n```\n\n# Own part\n")

    assert broken_links(page, root) == expected
