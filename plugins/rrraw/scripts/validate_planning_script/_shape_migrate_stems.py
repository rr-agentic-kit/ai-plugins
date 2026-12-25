"""Archive legacy FRD docs and rename legacy exec-summary stems."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from .constants import (
    CHALLENGE_REPORT_SUFFIX,
    NOTES_SUFFIX,
    STATUS_NAME,
    TECH_NAME,
)
from .models import Issue
from .workspace import (
    find_repo_root,
    resolve_within_root,
    state_path,
    tech_inbox_path,
)

FRD_STEM = "frd"


def archive_frd_to_tech(planning_dir: Path) -> list[Issue]:
    md_path = planning_dir / f"{FRD_STEM}.md"
    yaml_path = planning_dir / f"{FRD_STEM}.yaml"
    if not md_path.is_file() and not yaml_path.is_file():
        return []
    parts: list[str] = []
    if md_path.is_file():
        parts.append(md_path.read_text(encoding="utf-8").strip("\n"))
    if yaml_path.is_file():
        parts.append(
            "```yaml\n" + yaml_path.read_text(encoding="utf-8").strip("\n") + "\n```"
        )
    archive = "\n\n".join(part for part in parts if part.strip())
    try:
        tech_path = resolve_within_root(
            tech_inbox_path(planning_dir), find_repo_root(planning_dir)
        )
    except ValueError as exc:
        return [Issue.error("PATH_OUTSIDE_ROOT", f"kept {FRD_STEM} in place: {exc}")]
    tech_path.parent.mkdir(parents=True, exist_ok=True)
    header = f"## Archived from {FRD_STEM}.md\n\n"
    if tech_path.is_file():
        existing = tech_path.read_text(encoding="utf-8").rstrip("\n")
        tech_path.write_text(f"{existing}\n\n{header}{archive}\n", encoding="utf-8")
    else:
        tech_path.write_text(f"# tech\n\n{header}{archive}\n", encoding="utf-8")
    # Sources go only once the archive is on disk.
    md_path.unlink(missing_ok=True)
    yaml_path.unlink(missing_ok=True)
    return [
        Issue.warn(
            "FRD_ARCHIVED",
            f"archived {FRD_STEM}.md into {TECH_NAME}; removed frd from cascade docs",
        )
    ]


def _rename_legacy_es_files(
    planning_dir: Path, legacy: str, canonical: str
) -> tuple[bool, list[Issue]]:
    issues: list[Issue] = []
    renamed = False
    for suffix in (".md", ".yaml", NOTES_SUFFIX, CHALLENGE_REPORT_SUFFIX):
        src = planning_dir / f"{legacy}{suffix}"
        if suffix in {NOTES_SUFFIX, CHALLENGE_REPORT_SUFFIX}:
            src = state_path(planning_dir, src.name)
        dst = src.with_name(f"{canonical}{suffix}")
        if not src.is_file():
            continue
        if os.path.lexists(dst):  # a dangling symlink occupies the name too
            issues.append(
                Issue.warn(
                    "MIGRATE_ES_STEM_COLLISION",
                    f"both {src.name} and {dst.name} exist; left legacy file in place",
                )
            )
            continue
        text = src.read_text(encoding="utf-8")
        if suffix in {".md", ".yaml"}:
            text = text.replace(f"doc_type: {legacy}", f"doc_type: {canonical}")
            text = text.replace(f"doc: {legacy}", f"doc: {canonical}")
        dst.write_text(text, encoding="utf-8")
        src.unlink()
        renamed = True
    return renamed, issues


def _rename_legacy_es_status(planning_dir: Path, legacy: str, canonical: str) -> bool:
    status_path = state_path(planning_dir, STATUS_NAME)
    if not status_path.is_file():
        return False
    resolve_within_root(status_path, find_repo_root(planning_dir))
    raw = status_path.read_text(encoding="utf-8")
    if legacy not in raw:
        return False
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        return False
    if not _rename_status_stem_keys(data, legacy, canonical):
        return False
    status_path.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    return True


def migrate_exec_summary_stem(planning_dir: Path) -> list[Issue]:
    """Rename legacy exec-summary.* → executive-summary.*; rewrite status.yaml keys."""
    legacy = "exec-summary"
    canonical = "executive-summary"
    renamed, issues = _rename_legacy_es_files(planning_dir, legacy, canonical)
    try:
        renamed |= _rename_legacy_es_status(planning_dir, legacy, canonical)
    except ValueError as exc:
        issues.append(Issue.error("PATH_OUTSIDE_ROOT", str(exc)))
    if renamed:
        issues.append(
            Issue.warn(
                "MIGRATE_ES_STEM",
                f"renamed {legacy} → {canonical} (files and/or status.yaml keys)",
            )
        )
    return issues


def _rename_status_stem_keys(data: dict[str, Any], legacy: str, canonical: str) -> bool:
    changed = False
    for key in ("levels", "next_levels", "challenge", "next_challenge"):
        block = data.get(key)
        if not isinstance(block, dict) or legacy not in block:
            continue
        if canonical in block:
            continue
        block[canonical] = block.pop(legacy)
        changed = True
        # Rewrite pin keys that name the parent stem
        for row in block.values():
            if not isinstance(row, dict):
                continue
            pins = row.get("pins")
            if isinstance(pins, dict) and legacy in pins:
                pins[canonical] = pins.pop(legacy)
                changed = True
    return changed
