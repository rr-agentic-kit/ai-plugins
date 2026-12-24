"""Characterization tests pinning parse/split/dump frontmatter behavior."""

from __future__ import annotations

from typing import Any

import pytest
from pm_validate import workspace as ws

_CREATED = "2026-03-04T05:06:07Z"


@pytest.mark.parametrize(
    ("text", "expected_fm", "expected_body"),
    [
        ("# Body\n", {}, "# Body\n"),
        ("", {}, ""),
        ("---\na: 1\nb: x\n---\n# Body\n", {"a": 1, "b": "x"}, "# Body\n"),
        ("---\r\na: 1\r\n---\r\n# Body\r\n", {"a": 1}, "# Body\r\n"),
        ("---\n\n---\nbody\n", {}, "body\n"),
        ("---\n- a\n- b\n---\nbody\n", {}, "body\n"),
        ("---\njust a scalar\n---\nbody\n", {}, "body\n"),
        ("---\na: 1\n---", {}, "---\na: 1\n---"),
        ("\n---\na: 1\n---\nbody\n", {}, "\n---\na: 1\n---\nbody\n"),
    ],
)
def test_parse_and_split_characterization(
    text: str, expected_fm: dict[str, Any], expected_body: str
) -> None:
    assert ws.parse_frontmatter(text) == expected_fm
    assert ws.split_frontmatter(text) == (expected_fm, expected_body)


@pytest.mark.parametrize(
    ("fm", "expected"),
    [
        (
            {"doc_type": "prd", "track": "0.1", "doc_rev": "?", "created": _CREATED},
            f'---\ndoc_type: prd\ntrack: "0.1"\ndoc_rev: "?"\npins: {{}}\n'
            f"created: {_CREATED}\n---\n",
        ),
        (
            {
                "doc_type": "prd",
                "track": "0.1",
                "doc_rev": 3,
                "maturity": "draft",
                "pins": {},
                "created": _CREATED,
            },
            f'---\ndoc_type: prd\ntrack: "0.1"\ndoc_rev: 3\nmaturity: draft\n'
            f"pins: {{}}\ncreated: {_CREATED}\n---\n",
        ),
        (
            {
                "doc_type": "prd",
                "track": "0.1",
                "doc_rev": "?",
                "maturity": "bogus",
                "pins": "not-a-dict",
                "created": _CREATED,
            },
            f'---\ndoc_type: prd\ntrack: "0.1"\ndoc_rev: "?"\npins: {{}}\n'
            f"created: {_CREATED}\n---\n",
        ),
    ],
)
def test_dump_frontmatter_characterization(fm: dict[str, Any], expected: str) -> None:
    assert ws.dump_frontmatter(fm) == expected


def test_dump_frontmatter_nonempty_pins_and_frozen_rev() -> None:
    fm = {
        "doc_type": "prd",
        "track": "0.1",
        "doc_rev": 2,
        "pins": {"executive-summary": {"rev": 2, "digest": "ab"}},
        "created": _CREATED,
    }
    out = ws.dump_frontmatter(fm)
    assert out.startswith('---\ndoc_type: prd\ntrack: "0.1"\ndoc_rev: 2\n')
    assert "pins:\n  executive-summary:\n    rev: 2\n    digest: ab\n" in out
    assert out.endswith(f"created: {_CREATED}\n---\n")
    assert ws.split_frontmatter(out + "x")[0]["pins"] == fm["pins"]
