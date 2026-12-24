"""Walk plan dirs and resolve linked markdown/yaml docs."""

from __future__ import annotations

import re
from pathlib import Path

from .constants import LINK_EXTS, is_plan_markdown

_MD_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
_BARE_PATH = re.compile(
    r"(?:^|\s)((?:\./|\.\./)?(?:deltas/|constitution/|adrs/)?"
    r"[\w./-]+\.(?:md|ya?ml))",
    re.MULTILINE,
)


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def collect_plan_markdown(plan_dir: Path) -> list[Path]:
    """All `.md` under plan_dir (recursive), sorted."""
    if not plan_dir.is_dir():
        return []
    found = sorted(p for p in plan_dir.rglob("*.md") if p.is_file())
    return found


def extract_linked_paths(text: str, base: Path) -> list[Path]:
    """Resolve relative links from markdown/yaml text next to base file."""
    candidates: list[str] = []
    candidates.extend(_MD_LINK.findall(text))
    candidates.extend(m.group(1) for m in _BARE_PATH.finditer(text))
    out: list[Path] = []
    seen: set[Path] = set()
    for raw in candidates:
        href = raw.strip().strip("\"'")
        if not href or href.startswith(("http://", "https://", "#", "mailto:")):
            continue
        href = href.split("#", 1)[0].split("?", 1)[0]
        if not href:
            continue
        path = (base.parent / href).resolve()
        if path.suffix.lower() not in LINK_EXTS:
            continue
        if not path.is_file() or path in seen:
            continue
        seen.add(path)
        out.append(path)
    return out


def _include_linked(linked: Path, plan_dir: Path) -> bool:
    """Keep linked docs under plan_dir, plan markdown, or .md under docs/rr."""
    if linked.is_relative_to(plan_dir) or is_plan_markdown(linked):
        return True
    if linked.suffix.lower() != ".md":
        return False
    # Allow sibling constitution shards / explicit relative md under docs/rr
    return "/docs/rr/" in linked.as_posix().lower()


def collect_plan_and_linked(plan_dir: Path) -> list[Path]:
    """Plan markdown plus explicitly linked docs under/near the plan tree."""
    plan_dir = plan_dir.resolve()
    files = collect_plan_markdown(plan_dir)
    seen = set(files)
    queue = list(files)
    while queue:
        current = queue.pop(0)
        text = _read_text(current)
        if text is None:
            continue
        for linked in extract_linked_paths(text, current):
            if linked in seen:
                continue
            if not _include_linked(linked, plan_dir):
                continue
            seen.add(linked)
            files.append(linked)
            if linked.suffix.lower() == ".md":
                queue.append(linked)
    return sorted(files)
