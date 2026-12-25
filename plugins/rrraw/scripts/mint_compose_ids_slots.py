"""Reserved-ID parsing and slot indexing for mint_compose_ids."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

_MAX_MINT_INDEX = 10_000

DOC_TO_PREFIX: dict[str, str] = {
    "executive-summary": "ES",
    "brd": "BRD",
    "mrd": "MRD",
    "prd": "PRD",
}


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
