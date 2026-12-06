#!/usr/bin/env python3
"""Mint compose item IDs from reserved_ids + items.json + frozen_levels + slots.

Intended final path: plugins/rrraw/scripts/mint_compose_ids.py
(shared plugin scripts — used by both rr-discovery and rr-planner compose Tasks;
neither skill has a scripts/ tree today).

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
        if isinstance(raw, bool):
            continue
        if isinstance(raw, int):
            top.add(raw)
            continue
        if isinstance(raw, str) and raw.isdigit():
            top.add(int(raw))
            continue
        if isinstance(raw, str) and "." in raw:
            major_s, _, minor_s = raw.partition(".")
            if major_s.isdigit() and minor_s.isdigit():
                nested[int(major_s)].add(int(minor_s))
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
            if n not in reserved:
                chosen.append(n)
            n += 1
            if n > 10_000:
                raise RuntimeError("append mint overflow")
        return chosen
    n = 1
    while len(chosen) < count:
        if n not in reserved and n not in occupied:
            chosen.append(n)
        n += 1
        if n > 10_000:
            raise RuntimeError("dense mint overflow")
    return chosen


def mint(payload: dict[str, Any]) -> dict[str, Any]:
    doc_type = payload.get("doc_type")
    if doc_type not in DOC_TO_PREFIX:
        raise ValueError(f"unsupported doc_type: {doc_type!r}")
    prefix = DOC_TO_PREFIX[doc_type]
    frozen = bool(payload.get("frozen", False))
    reserved_top, reserved_nested = _parse_reserved(
        payload.get("reserved_ids"), doc_type
    )

    existing_ids = payload.get("existing_ids") or []
    if not isinstance(existing_ids, list):
        raise ValueError("existing_ids must be a list")
    existing_set = {str(x) for x in existing_ids}

    slots = payload.get("slots")
    if not isinstance(slots, list) or not slots:
        raise ValueError("slots must be a non-empty list")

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

    assignments: dict[str, str] = {}
    id_remap: dict[str, str] = {}

    occupied_roots: set[int] = set()
    need_roots: list[dict[str, Any]] = []
    for slot in roots:
        keep = slot.get("keep_id")
        if keep:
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

    for parent_key, kids in children.items():
        parent_id = assignments.get(parent_key)
        if not parent_id:
            raise ValueError(f"parent slot not assigned: {parent_key}")
        parent_parsed = _parse_id(parent_id, prefix)
        if not parent_parsed or parent_parsed[1] is not None:
            raise ValueError(f"parent must be top-level id: {parent_id}")
        major = parent_parsed[0]
        reserved_minors = reserved_nested.get(major, set())

        occupied_minors: set[int] = set()
        need_kids: list[dict[str, Any]] = []
        for slot in kids:
            keep = slot.get("keep_id")
            if keep:
                parsed = _parse_id(str(keep), prefix)
                if not parsed or parsed[1] is None or parsed[0] != major:
                    raise ValueError(
                        f"keep_id nested under {parent_id} invalid: {keep!r}"
                    )
                _, minor = parsed
                if minor is None:
                    raise ValueError(
                        f"keep_id nested under {parent_id} invalid: {keep!r}"
                    )
                if minor in reserved_minors:
                    raise ValueError(f"keep_id {keep} is reserved")
                occupied_minors.add(minor)
                new_id = f"{prefix}-{major}.{minor}"
                assignments[str(slot["slot_key"])] = new_id
                if str(keep) != new_id:
                    id_remap[str(keep)] = new_id
            else:
                need_kids.append(slot)

        for slot, minor in zip(
            need_kids,
            _alloc_ints(
                len(need_kids),
                reserved=reserved_minors,
                occupied=occupied_minors,
                frozen=frozen,
            ),
            strict=True,
        ):
            assignments[str(slot["slot_key"])] = f"{prefix}-{major}.{minor}"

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
            with open(args.input, encoding="utf-8") as f:
                payload = json.load(f)
        else:
            payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return _fail("input must be a JSON object")
        result = mint(payload)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        return _fail(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
