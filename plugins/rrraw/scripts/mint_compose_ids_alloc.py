"""Root and child ID assignment for mint_compose_ids."""

from __future__ import annotations

from typing import Any

from mint_compose_ids_slots import DOC_TO_PREFIX as DOC_TO_PREFIX
from mint_compose_ids_slots import _alloc_ints as _alloc_ints
from mint_compose_ids_slots import _index_slots as _index_slots
from mint_compose_ids_slots import _ingest_reserved_raw as _ingest_reserved_raw
from mint_compose_ids_slots import _next_free as _next_free
from mint_compose_ids_slots import _parse_id as _parse_id
from mint_compose_ids_slots import _parse_reserved as _parse_reserved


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
