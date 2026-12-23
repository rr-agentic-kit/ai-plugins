"""Constants and path predicates for plan-doc budget walks."""

from __future__ import annotations

import re
from pathlib import Path

from . import HARD_THRESHOLD, SOFT_THRESHOLD

LINK_EXTS = frozenset({".md", ".yaml", ".yml"})
# Track dirs that hold measured docs; "plan" is the pre-migration name.
AREA_NAMES: tuple[str, ...] = ("requirements", "solution", "plan")
_AREA_PATH = re.compile(
    r"/docs/rr/(?:(?:.*/)?plan|\d+\.\d+/(?:requirements|solution))/"
)


def is_plan_markdown(path: Path) -> bool:
    """True when path looks like a Plan doc under a requirements or solution area."""
    if path.suffix.lower() != ".md":
        return False
    normalized = path.as_posix().replace("\\", "/")
    return _AREA_PATH.search(normalized.lower()) is not None


def area_roots(directory: Path) -> list[Path]:
    """Walk roots for one track: requirements/ + solution/ (or legacy plan/).

    ``directory`` may be the track dir or any of those areas. Another directory
    is its own single root.
    """
    track = directory.parent if directory.name in AREA_NAMES else directory
    if track.parent.name != "rr":
        return [directory]
    roots = [track / name for name in AREA_NAMES if (track / name).is_dir()]
    return roots or [directory]


def tier_for(tokens: int) -> str:
    if tokens >= HARD_THRESHOLD:
        return "hard"
    if tokens >= SOFT_THRESHOLD:
        return "soft"
    return "ok"
