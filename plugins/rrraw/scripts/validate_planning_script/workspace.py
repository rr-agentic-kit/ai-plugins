"""status.yaml, frontmatter, mint hash, challenge, baselines (facade)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ._workspace_baselines import _check_doc_baseline as _check_doc_baseline
from ._workspace_baselines import _check_frontmatter_rev as _check_frontmatter_rev
from ._workspace_baselines import _check_frozen_rev_state as _check_frozen_rev_state
from ._workspace_baselines import _check_maturity as _check_maturity
from ._workspace_baselines import _check_parent_pin as _check_parent_pin
from ._workspace_baselines import _item_from_json_row as _item_from_json_row
from ._workspace_baselines import _items_from_json as _items_from_json
from ._workspace_baselines import _items_from_markdown as _items_from_markdown
from ._workspace_baselines import _levels_for_dir as _levels_for_dir
from ._workspace_baselines import _load_frozen_levels as _load_frozen_levels
from ._workspace_baselines import _load_parent_items as _load_parent_items
from ._workspace_baselines import _merged_levels_for_pins as _merged_levels_for_pins
from ._workspace_baselines import _validate_maturity_values as _validate_maturity_values
from ._workspace_baselines import check_baselines as check_baselines
from ._workspace_briefs import _business_case_path as _business_case_path
from ._workspace_briefs import _check_slice_delta_paths as _check_slice_delta_paths
from ._workspace_briefs import _check_slice_delta_pin as _check_slice_delta_pin
from ._workspace_briefs import _check_slice_payload as _check_slice_payload
from ._workspace_briefs import _check_slice_pins as _check_slice_pins
from ._workspace_briefs import _check_slice_scope_pins as _check_slice_scope_pins
from ._workspace_briefs import _check_track_slices as _check_track_slices
from ._workspace_briefs import _discovery_brd_frozen as _discovery_brd_frozen
from ._workspace_briefs import _empty_field_issues as _empty_field_issues
from ._workspace_briefs import _scope_pin_problems as _scope_pin_problems
from ._workspace_briefs import check_business_case as check_business_case
from ._workspace_briefs import check_execute_slice as check_execute_slice
from ._workspace_briefs import check_plan_entry as check_plan_entry
from ._workspace_briefs import has_prd_doc as has_prd_doc
from ._workspace_briefs import is_name_list as is_name_list
from ._workspace_briefs import load_business_case as load_business_case
from ._workspace_briefs import load_slice as load_slice
from ._workspace_challenge import _canonical_level as _canonical_level
from ._workspace_challenge import _canonical_levels as _canonical_levels
from ._workspace_challenge import _canonical_pins as _canonical_pins
from ._workspace_challenge import _challenge_key as _challenge_key
from ._workspace_challenge import _collect_dirty_stems as _collect_dirty_stems
from ._workspace_challenge import _collect_scanned_stems as _collect_scanned_stems
from ._workspace_challenge import _live_digest as _live_digest
from ._workspace_challenge import _status_levels_key as _status_levels_key
from ._workspace_challenge import accept_challenge_residual as accept_challenge_residual
from ._workspace_challenge import canonical_mint_payload as canonical_mint_payload
from ._workspace_challenge import challenge_doc_stem as challenge_doc_stem
from ._workspace_challenge import challenge_map as challenge_map
from ._workspace_challenge import compute_doc_digest as compute_doc_digest
from ._workspace_challenge import compute_mint_hash as compute_mint_hash
from ._workspace_challenge import (
    invalidate_challenge_on_compose as invalidate_challenge_on_compose,
)
from ._workspace_challenge import (
    invalidate_challenge_on_digest_change as invalidate_challenge_on_digest_change,
)
from ._workspace_challenge import is_frozen_rev as is_frozen_rev
from ._workspace_challenge import is_open_rev as is_open_rev
from ._workspace_challenge import stamp_challenge_status as stamp_challenge_status
from ._workspace_frontmatter import _UTC_STAMP_FMT as _UTC_STAMP_FMT
from ._workspace_frontmatter import _fill_status_levels as _fill_status_levels
from ._workspace_frontmatter import _fill_status_payload as _fill_status_payload
from ._workspace_frontmatter import _frontmatter_for_doc as _frontmatter_for_doc
from ._workspace_frontmatter import _frontmatter_pins as _frontmatter_pins
from ._workspace_frontmatter import _load_doc_frontmatter as _load_doc_frontmatter
from ._workspace_frontmatter import _normalize_md as _normalize_md
from ._workspace_frontmatter import _own_frontmatter_keys as _own_frontmatter_keys
from ._workspace_frontmatter import _preserve_created as _fm_preserve_created
from ._workspace_frontmatter import _utc_now_stamp as _utc_now_stamp
from ._workspace_frontmatter import area_owner as area_owner
from ._workspace_frontmatter import default_unfrozen_status as default_unfrozen_status
from ._workspace_frontmatter import dump_frontmatter as dump_frontmatter
from ._workspace_frontmatter import ensure_doc_frontmatter as ensure_doc_frontmatter
from ._workspace_frontmatter import fill_rrr_status_missing as fill_rrr_status_missing
from ._workspace_frontmatter import fill_status_missing as fill_status_missing
from ._workspace_frontmatter import has_cascade_docs as has_cascade_docs
from ._workspace_frontmatter import parse_frontmatter as parse_frontmatter
from ._workspace_frontmatter import split_frontmatter as split_frontmatter
from ._workspace_paths import _UNFROZEN_REV as _UNFROZEN_REV
from ._workspace_paths import _has_planning_files as _has_planning_files
from ._workspace_paths import challenge_report_path as challenge_report_path
from ._workspace_paths import current_track as current_track
from ._workspace_paths import default_rrr_status as default_rrr_status
from ._workspace_paths import discovery_dir_for as discovery_dir_for
from ._workspace_paths import docs_root as docs_root
from ._workspace_paths import find_phase_status_path as find_phase_status_path
from ._workspace_paths import find_rrr_status_path as find_rrr_status_path
from ._workspace_paths import find_status_path as find_status_path
from ._workspace_paths import inbox_dir as inbox_dir
from ._workspace_paths import is_track as is_track
from ._workspace_paths import load_status as load_status
from ._workspace_paths import phase_name as phase_name
from ._workspace_paths import phase_root as phase_root
from ._workspace_paths import planning_doc_path as planning_doc_path
from ._workspace_paths import plans_root as plans_root
from ._workspace_paths import resolve_within_root as resolve_within_root
from ._workspace_paths import rr_root as rr_root
from ._workspace_paths import rrr_status_path as rrr_status_path
from ._workspace_paths import scalar_text as scalar_text
from ._workspace_paths import slices_dir as slices_dir
from ._workspace_paths import state_path as state_path
from ._workspace_paths import stems_for_dir as stems_for_dir
from ._workspace_paths import tasks_dir as tasks_dir
from ._workspace_paths import tech_inbox_path as tech_inbox_path
from ._workspace_paths import track_for_phase as track_for_phase
from ._workspace_paths import track_phase_dir as track_phase_dir
from ._workspace_paths import write_status_yaml as write_status_yaml
from .constants import AREA_STEMS as AREA_STEMS
from .constants import DOCS_ROOT_NAME, RR_DIR, TRACK_DIR_RE
from .constants import PLAN_DIR as PLAN_DIR


def find_repo_root(start: Path) -> Path:
    """Directory with ``.git``, else the one that holds the rrraw docs, else start."""
    resolved = start.resolve()
    chain = (resolved, *resolved.parents)
    for candidate in chain:
        if (candidate / ".git").exists():
            return candidate
    for candidate in chain:  # {root}/{docs}/rr/{track}, whatever docs is called
        if TRACK_DIR_RE.fullmatch(candidate.name) and candidate.parent.name == RR_DIR:
            return candidate.parent.parent.parent
    for candidate in chain:
        if candidate.name == DOCS_ROOT_NAME and rr_root(candidate).is_dir():
            return candidate.parent
    return resolved


def resolve_planning_dir(planning_dir: Path) -> Path:
    return resolve_within_root(planning_dir, find_repo_root(planning_dir))


def _preserve_created(raw: Any) -> str:
    return _fm_preserve_created(raw, now_fn=_utc_now_stamp)
