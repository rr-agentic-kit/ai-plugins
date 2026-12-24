"""Migrate pre-redesign planning doc shapes during --rewrite."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ._shape_migrate_blocks import (
    FUNCTIONAL_DELIVERABLES_HEADING as FUNCTIONAL_DELIVERABLES_HEADING,
)
from ._shape_migrate_blocks import (
    MOSCOW_SHOULD_COULD_RE as MOSCOW_SHOULD_COULD_RE,
)
from ._shape_migrate_blocks import (
    RELEASE_PHASING_RE as RELEASE_PHASING_RE,
)
from ._shape_migrate_blocks import (
    _consume_item_body as _consume_item_body,
)
from ._shape_migrate_blocks import (
    _consume_item_meta as _consume_item_meta,
)
from ._shape_migrate_blocks import (
    _consume_list_meta as _consume_list_meta,
)
from ._shape_migrate_blocks import (
    _display_value as _display_value,
)
from ._shape_migrate_blocks import (
    _DocBlock as _DocBlock,
)
from ._shape_migrate_blocks import (
    _emit_plain_body as _emit_plain_body,
)
from ._shape_migrate_blocks import (
    _format_meta_line as _format_meta_line,
)
from ._shape_migrate_blocks import (
    _has_should_or_could_moscow as _has_should_or_could_moscow,
)
from ._shape_migrate_blocks import (
    _is_old_es_shape as _is_old_es_shape,
)
from ._shape_migrate_blocks import (
    _is_old_prd_shape as _is_old_prd_shape,
)
from ._shape_migrate_blocks import (
    _normalize_section as _normalize_section,
)
from ._shape_migrate_blocks import (
    _parse_item_block as _parse_item_block,
)
from ._shape_migrate_blocks import (
    _parse_meta_line as _parse_meta_line,
)
from ._shape_migrate_blocks import (
    _parse_section_block as _parse_section_block,
)
from ._shape_migrate_blocks import (
    _rebuild_document as _rebuild_document,
)
from ._shape_migrate_blocks import (
    _render_item_block as _render_item_block,
)
from ._shape_migrate_blocks import (
    _section_has_functional_deliverables as _section_has_functional_deliverables,
)
from ._shape_migrate_blocks import (
    _skip_blank_lines as _skip_blank_lines,
)
from ._shape_migrate_blocks import (
    _split_doc_blocks as _split_doc_blocks,
)
from ._shape_migrate_blocks import (
    _strip_moscow_meta as _strip_moscow_meta,
)
from ._shape_migrate_challenge import (
    CHALLENGE_REPORT_NAME as CHALLENGE_REPORT_NAME,
)
from ._shape_migrate_challenge import (
    FINDING_FIELD_RE as FINDING_FIELD_RE,
)
from ._shape_migrate_challenge import (
    FINDING_HEADING_BASE_RE as FINDING_HEADING_BASE_RE,
)
from ._shape_migrate_challenge import (
    FINDING_HEADING_DOC_RE as FINDING_HEADING_DOC_RE,
)
from ._shape_migrate_challenge import (
    FINDING_HEADING_SEVERITY_RE as FINDING_HEADING_SEVERITY_RE,
)
from ._shape_migrate_challenge import (
    _collect_challenge_findings as _collect_challenge_findings,
)
from ._shape_migrate_challenge import (
    _finding_doc_stem as _finding_doc_stem,
)
from ._shape_migrate_challenge import (
    _flush_challenge_finding as _flush_challenge_finding,
)
from ._shape_migrate_challenge import (
    _load_challenge_shared_front as _load_challenge_shared_front,
)
from ._shape_migrate_challenge import (
    _parse_finding_heading as _parse_finding_heading,
)
from ._shape_migrate_challenge import (
    _record_finding_line as _record_finding_line,
)
from ._shape_migrate_challenge import (
    _render_per_doc_challenge_report as _render_per_doc_challenge_report,
)
from ._shape_migrate_challenge import (
    _write_split_challenge_reports as _write_split_challenge_reports,
)
from ._shape_migrate_challenge import (
    split_challenge_report as split_challenge_report,
)
from ._shape_migrate_stems import (
    FRD_STEM as FRD_STEM,
)
from ._shape_migrate_stems import (
    _rename_legacy_es_files as _rename_legacy_es_files,
)
from ._shape_migrate_stems import (
    _rename_legacy_es_status as _rename_legacy_es_status,
)
from ._shape_migrate_stems import (
    _rename_status_stem_keys as _rename_status_stem_keys,
)
from ._shape_migrate_stems import (
    archive_frd_to_tech as archive_frd_to_tech,
)
from ._shape_migrate_stems import (
    migrate_exec_summary_stem as migrate_exec_summary_stem,
)
from .models import Issue


def _functional_deliverables_blocks(
    functional_items: list[_DocBlock],
) -> list[_DocBlock]:
    return [
        _DocBlock(
            kind="prose",
            lines=[FUNCTIONAL_DELIVERABLES_HEADING],
            section="Functional deliverables",
        ),
        *functional_items,
    ]


def _is_es_item(block: _DocBlock) -> bool:
    return (
        block.kind == "item"
        and block.item_id is not None
        and block.item_id.startswith("ES-")
    )


def _should_insert_functional_section(
    block: _DocBlock,
    inserted_functional: bool,
    functional_items: list[_DocBlock],
) -> bool:
    return (
        not inserted_functional
        and block.kind == "prose"
        and block.section is not None
        and _normalize_section(block.section) == "constraints"
        and bool(functional_items)
    )


def _prepare_es_item(block: _DocBlock) -> _DocBlock | None:
    moscow = block.meta.get("moscow") or block.meta.get("MoSCoW")
    if moscow in {"Should", "Could"}:
        return None
    block.meta = _strip_moscow_meta(block.meta)
    block.lines = block.lines[:1]
    return block


def _append_functional_section_if_needed(
    rebuilt: list[_DocBlock], functional_items: list[_DocBlock]
) -> None:
    if not functional_items:
        return
    insert_at = len(rebuilt)
    for idx, block in enumerate(rebuilt):
        if block.kind == "prose" and block.section:
            section_key = _normalize_section(block.section)
            if section_key in {"constraints", "non-goals", "horizons"}:
                insert_at = idx
                break
    rebuilt[insert_at:insert_at] = _functional_deliverables_blocks(functional_items)


def migrate_exec_summary_shape(text: str, source_file: str) -> tuple[str, list[Issue]]:
    if not _is_old_es_shape(text):
        return text, []
    frontmatter, blocks = _split_doc_blocks(text)
    functional_items: list[_DocBlock] = []
    rebuilt: list[_DocBlock] = []
    inserted_functional = False
    for block in blocks:
        if not _is_es_item(block):
            if _should_insert_functional_section(
                block, inserted_functional, functional_items
            ):
                rebuilt.extend(_functional_deliverables_blocks(functional_items))
                inserted_functional = True
            rebuilt.append(block)
            continue
        prepared = _prepare_es_item(block)
        if prepared is None:
            functional_items.append(block)
            continue
        rebuilt.append(prepared)
    if functional_items and not inserted_functional:
        _append_functional_section_if_needed(rebuilt, functional_items)
    migrated = _rebuild_document(frontmatter, rebuilt)
    return migrated, [
        Issue.warn(
            "MIGRATE_ES_SHAPE",
            f"{source_file}: moved Should/Could items to Functional deliverables "
            "and stripped MoSCoW from other ES ranked sections",
        )
    ]


def _drop_release_phasing_section(blocks: list[_DocBlock]) -> list[_DocBlock]:
    out: list[_DocBlock] = []
    skipping = False
    for block in blocks:
        if block.kind == "prose" and block.lines:
            if RELEASE_PHASING_RE.match(block.lines[0]):
                skipping = True
                continue
            skipping = False
        if skipping:
            continue
        out.append(block)
    return out


def _migrate_prd_shape(text: str, source_file: str) -> tuple[str, list[Issue]]:
    if not _is_old_prd_shape(text):
        return text, []
    frontmatter, blocks = _split_doc_blocks(text)
    blocks = _drop_release_phasing_section(blocks)
    for block in blocks:
        if (
            block.kind != "item"
            or not block.item_id
            or not block.item_id.startswith("PRD-")
        ):
            continue
        block.meta = _strip_moscow_meta(block.meta)
        block.lines = block.lines[:1]
    migrated = _rebuild_document(frontmatter, blocks)
    return migrated, [
        Issue.warn(
            "NEEDS_RICE_RESCORE",
            f"{source_file}: removed MoSCoW/release phasing; add RICE/RIC factors "
            "manually — migration does not invent scores",
        )
    ]


def migrate_planning_shapes(
    planning_dir: Path, would_lose_content: Callable[[str, str], bool]
) -> list[Issue]:
    """Bring older docs to the current shape.

    A doc for which ``would_lose_content(text, name)`` holds keeps its text.
    """
    issues: list[Issue] = []
    issues.extend(split_challenge_report(planning_dir))
    issues.extend(archive_frd_to_tech(planning_dir))
    issues.extend(migrate_exec_summary_stem(planning_dir))
    es_path = planning_dir / "executive-summary.md"
    if es_path.is_file():
        text = es_path.read_text(encoding="utf-8")
        if not would_lose_content(text, es_path.name):
            migrated, migrate_issues = migrate_exec_summary_shape(text, es_path.name)
            if migrated != text:
                es_path.write_text(migrated, encoding="utf-8")
            issues.extend(migrate_issues)
    prd_path = planning_dir / "prd.md"
    if prd_path.is_file():
        text = prd_path.read_text(encoding="utf-8")
        if not would_lose_content(text, prd_path.name):
            migrated, migrate_issues = _migrate_prd_shape(text, prd_path.name)
            if migrated != text:
                prd_path.write_text(migrated, encoding="utf-8")
            issues.extend(migrate_issues)
    return issues
