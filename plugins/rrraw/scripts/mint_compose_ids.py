#!/usr/bin/env python3
"""Mint compose item IDs from reserved_ids + items.json + frozen_levels + slots."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from mint_compose_ids_alloc import DOC_TO_PREFIX as DOC_TO_PREFIX
from mint_compose_ids_alloc import _alloc_ints as _alloc_ints
from mint_compose_ids_alloc import _assign_all_slots as _assign_all_slots
from mint_compose_ids_alloc import _assign_children as _assign_children
from mint_compose_ids_alloc import _assign_fresh_kids as _assign_fresh_kids
from mint_compose_ids_alloc import _assign_keep_child as _assign_keep_child
from mint_compose_ids_alloc import _assign_keep_root as _assign_keep_root
from mint_compose_ids_alloc import _assign_parent_kids as _assign_parent_kids
from mint_compose_ids_alloc import _assign_roots as _assign_roots
from mint_compose_ids_alloc import _index_slots as _index_slots
from mint_compose_ids_alloc import _ingest_reserved_raw as _ingest_reserved_raw
from mint_compose_ids_alloc import _next_free as _next_free
from mint_compose_ids_alloc import _parse_id as _parse_id
from mint_compose_ids_alloc import _parse_reserved as _parse_reserved


def _fail(msg: str, code: int = 2) -> int:
    print(
        json.dumps(
            {
                "ok": False,
                "assignments": {},
                "id_remap": {},
                "items_removed": [],
                "error": msg,
            }
        )
    )
    return code


def _validated_doc_type(payload: dict[str, Any]) -> str:
    doc_type = payload.get("doc_type")
    if doc_type not in DOC_TO_PREFIX:
        raise ValueError(f"unsupported doc_type: {doc_type!r}")
    return str(doc_type)


def _validated_existing_and_slots(
    payload: dict[str, Any],
) -> tuple[set[str], list[Any]]:
    existing_ids = payload.get("existing_ids") or []
    if not isinstance(existing_ids, list):
        raise ValueError("existing_ids must be a list")
    slots = payload.get("slots")
    if not isinstance(slots, list) or not slots:
        raise ValueError("slots must be a non-empty list")
    return {str(x) for x in existing_ids}, slots


def mint(payload: dict[str, Any]) -> dict[str, Any]:
    doc_type = _validated_doc_type(payload)
    prefix = DOC_TO_PREFIX[doc_type]
    frozen = bool(payload.get("frozen", False))
    reserved_top, reserved_nested = _parse_reserved(
        payload.get("reserved_ids"), doc_type
    )
    existing_set, slots = _validated_existing_and_slots(payload)
    assignments, id_remap = _assign_all_slots(
        slots,
        prefix=prefix,
        frozen=frozen,
        reserved_top=reserved_top,
        reserved_nested=reserved_nested,
    )
    assigned_ids = set(assignments.values())
    items_removed = sorted(
        eid
        for eid in existing_set
        if eid.startswith(f"{prefix}-") and eid not in assigned_ids
    )
    return {
        "ok": True,
        "assignments": assignments,
        "id_remap": id_remap,
        "items_removed": items_removed,
        "error": None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mint compose cascade item IDs")
    parser.add_argument("--input", "-i", help="Path to slots JSON (default: stdin)")
    args = parser.parse_args(argv)
    try:
        if args.input:
            with open(_safe_input_path(args.input), encoding="utf-8") as f:
                payload = json.load(f)
        else:
            payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return _fail("input must be a JSON object")
        result = mint(payload)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        return _fail(str(exc))


def _safe_input_path(raw: str) -> Path:
    resolved = Path(raw).resolve()
    base = Path.cwd().resolve()
    if not resolved.is_relative_to(base):
        raise ValueError(f"path {raw!r} is outside the allowed directory")
    return resolved


if __name__ == "__main__":
    raise SystemExit(main())
