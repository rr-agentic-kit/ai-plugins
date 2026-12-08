"""Marketplace-wide: no refs/**/skill.md under any plugin skill."""

from __future__ import annotations

from pathlib import Path


def _forbidden_ref_skill_paths(repo_root: Path) -> list[str]:
    plugins = repo_root / "plugins"
    offenders: list[str] = []
    for skill_md in plugins.glob("*/skills/**/SKILL.md"):
        skill_dir = skill_md.parent
        for ref_name in ("refs", "references"):
            ref_root = skill_dir / ref_name
            if not ref_root.is_dir():
                continue
            for path in ref_root.rglob("*"):
                if path.is_file() and path.name.lower() == "skill.md":
                    offenders.append(path.relative_to(repo_root).as_posix())
    return sorted(offenders)


def test_marketplace_has_no_ref_skill_md_basenames(repo_root: Path) -> None:
    offenders = _forbidden_ref_skill_paths(repo_root)
    assert offenders == [], f"forbidden refs/**/skill.md: {', '.join(offenders)}"
