#!/usr/bin/env python3
"""Deterministic bin-packing for s-test-endless remediation work packs."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from pack_work_packs_algo import _SMALL_PACK_MAX_UNITS as _SMALL_PACK_MAX_UNITS
from pack_work_packs_algo import ACTION_UNITS as ACTION_UNITS
from pack_work_packs_algo import HARD_MAX as HARD_MAX
from pack_work_packs_algo import KIND_UNITS as KIND_UNITS
from pack_work_packs_algo import PATH_OVERHEAD as PATH_OVERHEAD
from pack_work_packs_algo import RISK_UNITS as RISK_UNITS
from pack_work_packs_algo import TEST_TYPE_UNITS as TEST_TYPE_UNITS
from pack_work_packs_algo import _assign_greedy_layers as _assign_greedy_layers
from pack_work_packs_algo import _fill_one_pack as _fill_one_pack
from pack_work_packs_algo import _merge_disjoint_packs as _merge_disjoint_packs
from pack_work_packs_algo import _rebin_disjoint as _rebin_disjoint
from pack_work_packs_algo import _sequential_deps as _sequential_deps
from pack_work_packs_algo import assign_parallel_and_edges as assign_parallel_and_edges
from pack_work_packs_algo import collision_components as collision_components
from pack_work_packs_algo import file_score as file_score
from pack_work_packs_algo import pack_component as pack_component
from pack_work_packs_algo import step_paths as step_paths
from pack_work_packs_algo import step_score as step_score


def _fail(msg: str) -> int:
    print(json.dumps({"ok": False, "packs": [], "error": msg}))
    return 2


def _empty_pack_result(
    *,
    short_branch: str,
    review_id: str,
    date: str,
    branch_prefix: str,
    assessment_refs: list[Any],
) -> dict[str, Any]:
    filename = f"trp-{short_branch}-{review_id}-pack-01.md"
    return {
        "ok": True,
        "packs": [
            {
                "filename": filename,
                "pack_sequence": 1,
                "frontmatter": {
                    "title": "Review remediation plan",
                    "type": "review-plan",
                    "complexity": "small",
                    "status": "active",
                    "date": date,
                    "assessment_refs": assessment_refs,
                    "branch_prefix": branch_prefix,
                    "branch": f"{branch_prefix}/pack-01",
                    "pack_sequence": 1,
                    "sequential_after": [],
                    "estimated_context_units": 0,
                    "target_files": [],
                },
                "step_indices": [],
                "estimated_context_units": 0,
            }
        ],
        "error": None,
    }


def _build_pack_entry(
    seq: int,
    filename: str,
    m: dict[str, Any],
    filenames: list[str],
    *,
    date: str,
    branch_prefix: str,
    assessment_refs: list[Any],
) -> dict[str, Any]:
    units = m["estimated_context_units"]
    complexity = (
        "small"
        if units < _SMALL_PACK_MAX_UNITS
        else "medium" if units <= HARD_MAX else "large"
    )
    fm: dict[str, Any] = {
        "title": "Review remediation plan",
        "type": "review-plan",
        "complexity": complexity,
        "status": "active",
        "date": date,
        "assessment_refs": assessment_refs,
        "branch_prefix": branch_prefix,
        "branch": f"{branch_prefix}/pack-{seq:02d}",
        "pack_sequence": seq,
        "sequential_after": [filenames[j] for j in m["sequential_after_pack_indexes"]],
        "estimated_context_units": units,
        "target_files": m["paths"],
    }
    if m.get("parallel_group"):
        fm["parallel_group"] = m["parallel_group"]
    if m.get("packing_exception"):
        fm["packing_exception"] = m["packing_exception"]
    return {
        "filename": filename,
        "pack_sequence": seq,
        "frontmatter": fm,
        "step_indices": m["step_indices"],
        "estimated_context_units": units,
    }


def pack(payload: dict[str, Any]) -> dict[str, Any]:
    steps = payload.get("steps")
    if not isinstance(steps, list):
        raise ValueError("steps must be a list")
    review_id = str(payload.get("review_id") or "unknown")
    short_branch = str(payload.get("short_branch") or "branch")
    date = str(payload.get("date") or "1970-01-01")
    branch_prefix = str(payload.get("branch_prefix") or f"review-fix/{short_branch}")
    assessment_refs = payload.get("assessment_refs") or []
    if not isinstance(assessment_refs, list):
        raise ValueError("assessment_refs must be a list")
    if not steps:
        return _empty_pack_result(
            short_branch=short_branch,
            review_id=review_id,
            date=date,
            branch_prefix=branch_prefix,
            assessment_refs=assessment_refs,
        )

    components = sorted(collision_components(steps), key=lambda c: c[0])
    raw_packs: list[list[int]] = []
    for comp in components:
        raw_packs.extend(pack_component(comp, steps))
    meta = assign_parallel_and_edges(_merge_disjoint_packs(raw_packs, steps), steps)
    filenames = [
        f"trp-{short_branch}-{review_id}-pack-{i + 1:02d}.md" for i in range(len(meta))
    ]
    packs_out = [
        _build_pack_entry(
            i + 1,
            filenames[i],
            m,
            filenames,
            date=date,
            branch_prefix=branch_prefix,
            assessment_refs=assessment_refs,
        )
        for i, m in enumerate(meta)
    ]
    return {"ok": True, "packs": packs_out, "error": None}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pack test-endless work-packs")
    parser.add_argument("--input", "-i", help="Path to steps JSON (default: stdin)")
    args = parser.parse_args(argv)
    try:
        if args.input:
            with open(args.input, encoding="utf-8") as f:
                payload = json.load(f)
        else:
            payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return _fail("input must be a JSON object")
        result = pack(payload)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        return _fail(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
