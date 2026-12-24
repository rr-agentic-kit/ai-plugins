#!/usr/bin/env python3
"""Mint compose item IDs from reserved_ids + items.json + frozen_levels + slots.

Shared plugin script — used by both pm-discovery and pm-planner compose Tasks.

Execute — do not load this file as documentation.

Input JSON (--input path or stdin):
{
  "doc_type": "prd",
  "frozen": false,
  "reserved_ids": {"prd": [4]},
  "existing_ids": ["PRD-1", "PRD-2", "PRD-4"],
  "slots": [
    {"slot_key": "s1", "parent_slot_key": null, "keep_id": "PRD-1"},
    {"slot_key": "s2", "parent_slot_key": "s1"},
    {"slot_key": "s3", "parent_slot_key": null}
  ]
}

Stdout JSON:
{
  "ok": true,
  "assignments": {"s1": "PRD-1", "s2": "PRD-1.1", "s3": "PRD-2"},
  "id_remap": {},
  "items_removed": ["PRD-4"],
  "error": null
}

Exit: 0 ok; 2 bad input / logic error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from typing import Any

DOC_TO_PREFIX: dict[str, str] = {
    "executive-summary": "ES",
    "mrd": "MRD",
    "brd": "BRD",
    "prd": "PRD",
}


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


def _safe_input_path(path: str) -> str:
    """Resolve ``path`` and reject escapes outside the process cwd."""
    resolved = os.path.realpath(path)
    base_dir = os.path.realpath(os.getcwd())
    if resolved != base_dir and not resolved.startswith(base_dir + os.sep):
        raise ValueError(f"path {path!r} is outside the allowed directory")
    return resolved


def _ingest_reserved_raw(
    raw: Any, *, top: set[int], nested: dict[int, set[int]]
) -> None:
    match raw:
        case bool():
            return
        case int() as n:
            top.add(n)
        case str() as s if s.isdigit():
            top.add(int(s))
        case str() as s if "." in s:
            major_s, _, minor_s = s.partition(".")
            if major_s.isdigit() and minor_s.isdigit():
                nested[int(major_s)].add(int(minor_s))


def _parse_reserved(
    reserved_ids: dict[str, Any] | None, doc_type: str
) -> tuple[set[int], dict[int, set[int]]]:
    top: set[int] = set()
    nested: dict[int, set[int]] = defaultdict(set)
    if not isinstance(reserved_ids, dict):
        return top, nested
    values = reserved_ids.get(doc_type)
    if not isinstance(values, list):
        return top, nested
    for raw in values:
        _ingest_reserved_raw(raw, top=top, nested=nested)
    return top, nested


def _parse_id(item_id: str, prefix: str) -> tuple[int, int | None] | None:
    if not item_id.startswith(f"{prefix}-"):
        return None
    rest = item_id[len(prefix) + 1 :]
    if "." in rest:
        major_s, _, minor_s = rest.partition(".")
        if major_s.isdigit() and minor_s.isdigit():
            return int(major_s), int(minor_s)
        return None
    if rest.isdigit():
        return int(rest), None
    return None


_MAX_MINT_INDEX = 10_000


def _next_free(
    start: int, *, reserved: set[int], occupied: set[int] | None, overflow: str
) -> int:
    n = start
    while n in reserved or (occupied is not None and n in occupied):
        n += 1
        if n > _MAX_MINT_INDEX:
            raise RuntimeError(overflow)
    return n


def _alloc_ints(
    count: int, *, reserved: set[int], occupied: set[int], frozen: bool
) -> list[int]:
    """Allocate `count` integers skipping reserved; dense from 1 or append after max."""
    if count <= 0:
        return []
    chosen: list[int] = []
    if frozen:
        n = max(occupied | reserved, default=0) + 1
        while len(chosen) < count:
            n = _next_free(
                n, reserved=reserved, occupied=None, overflow="append mint overflow"
            )
            chosen.append(n)
            n += 1
        return chosen
    n = 1
    while len(chosen) < count:
        n = _next_free(
            n, reserved=reserved, occupied=occupied, overflow="dense mint overflow"
        )
        chosen.append(n)
        n += 1
    return chosen


def _index_slots(
    slots: list[Any],
) -> tuple[
    dict[str, dict[str, Any]],
    list[dict[str, Any]],
    dict[str, list[dict[str, Any]]],
]:
    by_key: dict[str, dict[str, Any]] = {}
    for slot in slots:
        if not isinstance(slot, dict) or "slot_key" not in slot:
            raise ValueError("each slot needs slot_key")
        key = str(slot["slot_key"])
        if key in by_key:
            raise ValueError(f"duplicate slot_key: {key}")
        by_key[key] = slot

    roots: list[dict[str, Any]] = []
    children: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for slot in slots:
        parent = slot.get("parent_slot_key")
        if parent is None or parent == "" or parent == "—":
            roots.append(slot)
        else:
            parent_s = str(parent)
            if parent_s not in by_key:
                raise ValueError(f"unknown parent_slot_key: {parent_s}")
            children[parent_s].append(slot)
    return by_key, roots, children


def _assign_keep_root(
    slot: dict[str, Any],
    *,
    prefix: str,
    reserved_top: set[int],
    occupied_roots: set[int],
    assignments: dict[str, str],
    id_remap: dict[str, str],
) -> None:
    keep = slot.get("keep_id")
    parsed = _parse_id(str(keep), prefix)
    if not parsed or parsed[1] is not None:
        raise ValueError(f"keep_id for root must be {prefix}-N: {keep!r}")
    major, _ = parsed
    if major in reserved_top:
        raise ValueError(f"keep_id {keep} is reserved")
    occupied_roots.add(major)
    new_id = f"{prefix}-{major}"
    assignments[str(slot["slot_key"])] = new_id
    if str(keep) != new_id:
        id_remap[str(keep)] = new_id


def _assign_keep_child(
    slot: dict[str, Any],
    *,
    prefix: str,
    major: int,
    parent_id: str,
    reserved_minors: set[int],
    occupied_minors: set[int],
    assignments: dict[str, str],
    id_remap: dict[str, str],
) -> None:
    keep = slot.get("keep_id")
    parsed = _parse_id(str(keep), prefix)
    if not parsed or parsed[1] is None or parsed[0] != major:
        raise ValueError(f"keep_id nested under {parent_id} invalid: {keep!r}")
    _, minor = parsed
    if minor is None:
        raise ValueError(f"keep_id nested under {parent_id} invalid: {keep!r}")
    if minor in reserved_minors:
        raise ValueError(f"keep_id {keep} is reserved")
    occupied_minors.add(minor)
    new_id = f"{prefix}-{major}.{minor}"
    assignments[str(slot["slot_key"])] = new_id
    if str(keep) != new_id:
        id_remap[str(keep)] = new_id


def _assign_roots(
    roots: list[dict[str, Any]],
    *,
    prefix: str,
    frozen: bool,
    reserved_top: set[int],
    assignments: dict[str, str],
    id_remap: dict[str, str],
) -> set[int]:
    occupied_roots: set[int] = set()
    need_roots: list[dict[str, Any]] = []
    for slot in roots:
        if slot.get("keep_id"):
            _assign_keep_root(
                slot,
                prefix=prefix,
                reserved_top=reserved_top,
                occupied_roots=occupied_roots,
                assignments=assignments,
                id_remap=id_remap,
            )
        else:
            need_roots.append(slot)

    for slot, major in zip(
        need_roots,
        _alloc_ints(
            len(need_roots),
            reserved=reserved_top,
            occupied=occupied_roots,
            frozen=frozen,
        ),
        strict=True,
    ):
        assignments[str(slot["slot_key"])] = f"{prefix}-{major}"
        occupied_roots.add(major)
    return occupied_roots


def _assign_children(
    children: dict[str, list[dict[str, Any]]],
    *,
    prefix: str,
    frozen: bool,
    reserved_nested: dict[int, set[int]],
    assignments: dict[str, str],
    id_remap: dict[str, str],
) -> None:
    for parent_key, kids in children.items():
        parent_id = assignments.get(parent_key)
        if not parent_id:
            raise ValueError(f"parent slot not assigned: {parent_key}")
        parent_parsed = _parse_id(parent_id, prefix)
        if not parent_parsed or parent_parsed[1] is not None:
            raise ValueError(f"parent must be top-level id: {parent_id}")
        major = parent_parsed[0]
        _assign_parent_kids(
            kids,
            prefix=prefix,
            major=major,
            parent_id=parent_id,
            frozen=frozen,
            reserved_minors=reserved_nested.get(major, set()),
            assignments=assignments,
            id_remap=id_remap,
        )


def _assign_fresh_kids(
    need_kids: list[dict[str, Any]],
    *,
    prefix: str,
    major: int,
    frozen: bool,
    reserved_minors: set[int],
    occupied_minors: set[int],
    assignments: dict[str, str],
) -> None:
    minors = _alloc_ints(
        len(need_kids),
        reserved=reserved_minors,
        occupied=occupied_minors,
        frozen=frozen,
    )
    for slot, minor in zip(need_kids, minors, strict=True):
        assignments[str(slot["slot_key"])] = f"{prefix}-{major}.{minor}"


def _assign_parent_kids(
    kids: list[dict[str, Any]],
    *,
    prefix: str,
    major: int,
    parent_id: str,
    frozen: bool,
    reserved_minors: set[int],
    assignments: dict[str, str],
    id_remap: dict[str, str],
) -> None:
    """Keep-id kids claim their minors first; the rest get fresh minors."""
    occupied_minors: set[int] = set()
    need_kids: list[dict[str, Any]] = []
    for slot in kids:
        if slot.get("keep_id"):
            _assign_keep_child(
                slot,
                prefix=prefix,
                major=major,
                parent_id=parent_id,
                reserved_minors=reserved_minors,
                occupied_minors=occupied_minors,
                assignments=assignments,
                id_remap=id_remap,
            )
        else:
            need_kids.append(slot)
    _assign_fresh_kids(
        need_kids,
        prefix=prefix,
        major=major,
        frozen=frozen,
        reserved_minors=reserved_minors,
        occupied_minors=occupied_minors,
        assignments=assignments,
    )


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


def _assign_all_slots(
    slots: list[Any],
    *,
    prefix: str,
    frozen: bool,
    reserved_top: set[int],
    reserved_nested: dict[int, set[int]],
) -> tuple[dict[str, str], dict[str, str]]:
    _by_key, roots, children = _index_slots(slots)
    assignments: dict[str, str] = {}
    id_remap: dict[str, str] = {}
    _assign_roots(
        roots,
        prefix=prefix,
        frozen=frozen,
        reserved_top=reserved_top,
        assignments=assignments,
        id_remap=id_remap,
    )
    _assign_children(
        children,
        prefix=prefix,
        frozen=frozen,
        reserved_nested=reserved_nested,
        assignments=assignments,
        id_remap=id_remap,
    )
    return assignments, id_remap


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


if __name__ == "__main__":
    raise SystemExit(main())
