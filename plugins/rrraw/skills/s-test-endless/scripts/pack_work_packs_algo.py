"""Scoring, union-find collision grouping, bin-packing, and layer scheduling."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

HARD_MAX = 120_000
PATH_OVERHEAD = 8_000
_SMALL_PACK_MAX_UNITS = 80_000

ACTION_UNITS = {
    "create": 12_000,
    "update": 9_000,
    "delete": 7_000,
    "refactor": 11_000,
    "harden": 10_000,
}
KIND_UNITS = {"code": 8_000, "test": 5_000, "security": 12_000}
TEST_TYPE_UNITS = {
    "unit": 5_000,
    "component": 8_000,
    "integration": 15_000,
    "contract": 16_000,
    "e2e": 22_000,
}
RISK_UNITS = {"low": 6_000, "medium": 10_000, "high": 18_000}


def _union_step_paths(steps: list[dict[str, Any]]) -> set[str]:
    return set().union(*(step_paths(s) for s in steps)) if steps else set()


def _union_paths(indices: list[int], steps: list[dict[str, Any]]) -> set[str]:
    return _union_step_paths([steps[i] for i in indices])


def step_score(step: dict[str, Any]) -> int:
    action = str(step.get("action") or "update").lower()
    kind = str(step.get("kind") or "test").lower()
    risk = str(step.get("risk") or "medium").lower()
    total = ACTION_UNITS.get(action, 9_000)
    total += KIND_UNITS.get(kind, 5_000)
    if kind == "test":
        tt = str(step.get("test_type") or "integration").lower()
        total += TEST_TYPE_UNITS.get(tt, 12_000)
    total += RISK_UNITS.get(risk, 10_000)
    return total


def step_paths(step: dict[str, Any]) -> set[str]:
    paths: set[str] = set()
    tf = step.get("target_file")
    if tf:
        paths.add(str(tf))
    for t in step.get("traces") or []:
        s = str(t)
        if "/" in s:
            paths.add(s)
    return paths


def file_score(steps: list[dict[str, Any]]) -> int:
    return sum(step_score(s) for s in steps) + PATH_OVERHEAD * len(
        _union_step_paths(steps)
    )


def collision_components(steps: list[dict[str, Any]]) -> list[list[int]]:
    """Union-find components by shared target_file or mutex."""
    n = len(steps)
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    path_owners: dict[str, int] = {}
    mutex_owners: dict[str, int] = {}
    for i, step in enumerate(steps):
        for p in step_paths(step):
            if p in path_owners:
                union(i, path_owners[p])
            else:
                path_owners[p] = i
        mutex = step.get("mutex")
        if mutex:
            m = str(mutex)
            if m in mutex_owners:
                union(i, mutex_owners[m])
            else:
                mutex_owners[m] = i

    buckets: dict[int, list[int]] = defaultdict(list)
    for i in range(n):
        buckets[find(i)].append(i)
    # Preserve assessment order within each component
    return [sorted(idxs) for idxs in buckets.values()]


def _fill_one_pack(
    remaining: list[int],
    steps: list[dict[str, Any]],
    packs: list[list[int]],
) -> list[int]:
    current: list[int] = []
    while remaining:
        idx = remaining[0]
        alone = file_score([steps[idx]])
        if alone > HARD_MAX and not current:
            packs.append([remaining.pop(0)])
            continue
        if file_score([steps[j] for j in (*current, idx)]) <= HARD_MAX:
            current.append(remaining.pop(0))
            continue
        if not current:
            packs.append([remaining.pop(0)])
            continue
        cur_paths = _union_paths(current, steps)
        if cur_paths.isdisjoint(step_paths(steps[idx])):
            break
        moved = _rebin_disjoint(current, steps)
        if not moved:
            break
        packs.append(moved)
    return current


def pack_component(indices: list[int], steps: list[dict[str, Any]]) -> list[list[int]]:
    """Bin-pack one collision component with re-bin on colliding overflow."""
    if not indices:
        return []
    packs: list[list[int]] = []
    remaining = list(indices)
    while remaining:
        current = _fill_one_pack(remaining, steps, packs)
        if current:
            packs.append(current)
        elif remaining and not packs:
            packs.append([remaining.pop(0)])
    return packs


def _rebin_disjoint(current: list[int], steps: list[dict[str, Any]]) -> list[int]:
    """Move largest path-disjoint step out of current pack when re-binning."""
    if len(current) < 2:
        return []
    # Try moving largest single step whose paths are disjoint from the rest
    best: list[int] = []
    best_score = -1
    for k, idx in enumerate(current):
        others = current[:k] + current[k + 1 :]
        other_paths = _union_paths(others, steps)
        if step_paths(steps[idx]).isdisjoint(other_paths):
            sc = step_score(steps[idx])
            if sc > best_score:
                best_score = sc
                best = [idx]
    if best:
        current.remove(best[0])
    return best


def _assign_greedy_layers(path_sets: list[set[str]]) -> list[list[int]]:
    layers: list[list[int]] = []
    placed = [False] * len(path_sets)
    for _ in range(len(path_sets)):
        layer: list[int] = []
        layer_paths: set[str] = set()
        for i, used in enumerate(placed):
            if not used and layer_paths.isdisjoint(path_sets[i]):
                layer.append(i)
                layer_paths |= path_sets[i]
                placed[i] = True
        if layer:
            layers.append(layer)
        if all(placed):
            break
    return layers


def _sequential_deps(
    idx: int, path_sets: list[set[str]], layers: list[list[int]]
) -> list[int]:
    seq_after = [j for j in range(idx) if path_sets[idx] & path_sets[j]]
    if not seq_after and idx > 0:
        same_layer = any(idx in layer and (idx - 1) in layer for layer in layers)
        if not same_layer:
            seq_after.append(idx - 1)
    return seq_after


def assign_parallel_and_edges(
    pack_index_lists: list[list[int]], steps: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    path_sets = [_union_paths(idxs, steps) for idxs in pack_index_lists]
    layers = _assign_greedy_layers(path_sets)
    meta: list[dict[str, Any]] = []
    for i, idxs in enumerate(pack_index_lists):
        oversize = len(idxs) == 1 and file_score([steps[idxs[0]]]) > HARD_MAX
        meta.append(
            {
                "step_indices": idxs,
                "sequential_after_pack_indexes": _sequential_deps(i, path_sets, layers),
                "packing_exception": "oversize_step" if oversize else None,
                "paths": sorted(path_sets[i]),
                "estimated_context_units": file_score([steps[k] for k in idxs]),
            }
        )
    for layer_i, layer in enumerate(layers):
        if len(layer) >= 2:
            label = f"pg-{layer_i + 1}"
            for pi in layer:
                meta[pi]["parallel_group"] = label
    return meta


def _merge_disjoint_packs(
    raw_packs: list[list[int]], steps: list[dict[str, Any]]
) -> list[list[int]]:
    """Fill toward HARD_MAX with mixed-fill of disjoint component packs."""
    if not raw_packs:
        return []
    merged: list[list[int]] = []
    for candidate in raw_packs:
        placed = False
        for mi, existing in enumerate(merged):
            exist_paths = _union_paths(existing, steps)
            cand_paths = _union_paths(candidate, steps)
            if not exist_paths.isdisjoint(cand_paths):
                continue
            trial = existing + candidate
            if file_score([steps[i] for i in trial]) <= HARD_MAX:
                merged[mi] = trial
                placed = True
                break
        if not placed:
            merged.append(list(candidate))
    return merged
