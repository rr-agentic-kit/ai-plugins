#!/usr/bin/env python3
"""Pack lean remediation steps into work-pack partitions + frontmatter fields.

Intended final path: plugins/rrraw/skills/s-test-endless/scripts/pack_work_packs.py

Semantics SoT: skills/s-test-endless/refs/work-pack-sizing.md
(do not load this script as docs).

Input JSON (--input path or stdin):
{
  "review_id": "20261206-01",
  "short_branch": "feat-x",
  "assessment_refs": [".../tra-....md"],
  "date": "2026-12-06",
  "branch_prefix": "review-fix/feat-x",
  "steps": [
    {
      "action": "update",
      "kind": "test",
      "test_type": "unit",
      "target_file": "src/Foo.java",
      "mutex": null,
      "risk": "medium",
      "traces": []
    }
  ]
}

Stdout JSON:
{
  "ok": true,
  "packs": [
    {
      "filename": "trp-feat-x-20261206-01-pack-01.md",
      "pack_sequence": 1,
      "frontmatter": { ... },
      "step_indices": [0, 1],
      "estimated_context_units": 95000
    }
  ],
  "error": null
}

Exit: 0 ok; 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from typing import Any

HARD_MAX = 120_000
PATH_OVERHEAD = 8_000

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


def _fail(msg: str) -> int:
    print(json.dumps({"ok": False, "packs": [], "error": msg}))
    return 2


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
        set().union(*(step_paths(s) for s in steps)) if steps else set()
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


def pack_component(indices: list[int], steps: list[dict[str, Any]]) -> list[list[int]]:
    """Bin-pack one collision component with re-bin on colliding overflow."""
    if not indices:
        return []
    # Oversize single steps
    packs: list[list[int]] = []
    remaining = list(indices)
    while remaining:
        current: list[int] = []
        i = 0
        while i < len(remaining):
            idx = remaining[i]
            candidate = [*current, idx]
            cand_steps = [steps[j] for j in candidate]
            score = file_score(cand_steps)
            alone = file_score([steps[idx]])
            if alone > HARD_MAX and not current:
                packs.append([idx])
                remaining.pop(i)
                continue
            if score <= HARD_MAX:
                current.append(idx)
                remaining.pop(i)
                continue
            # Overflow
            cur_paths = (
                set().union(*(step_paths(steps[j]) for j in current))
                if current
                else set()
            )
            next_paths = step_paths(steps[idx])
            if current and cur_paths.isdisjoint(next_paths):
                # Disjoint → close current pack, start new with this step later
                break
            if current:
                # Colliding overflow → re-bin: move largest disjoint chunk out
                moved = _rebin_disjoint(current, steps)
                if moved:
                    packs.append(moved)
                    # retry same idx against shrunk current
                    continue
            # Cannot place: force into current if empty else break
            if not current:
                packs.append([idx])
                remaining.pop(i)
            else:
                break
        if current:
            packs.append(current)
            # remove placed from remaining (already removed when added)
        elif remaining and not packs:
            # safety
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
        other_paths = (
            set().union(*(step_paths(steps[j]) for j in others)) if others else set()
        )
        if step_paths(steps[idx]).isdisjoint(other_paths):
            sc = step_score(steps[idx])
            if sc > best_score:
                best_score = sc
                best = [idx]
    if best:
        current.remove(best[0])
    return best


def assign_parallel_and_edges(
    pack_index_lists: list[list[int]], steps: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    path_sets = [
        set().union(*(step_paths(steps[i]) for i in idxs)) if idxs else set()
        for idxs in pack_index_lists
    ]
    # Greedy layers: packs pairwise disjoint share a parallel_group
    layers: list[list[int]] = []
    placed = [False] * len(pack_index_lists)
    for _ in range(len(pack_index_lists)):
        layer: list[int] = []
        layer_paths: set[str] = set()
        for i, used in enumerate(placed):
            if used:
                continue
            if layer_paths.isdisjoint(path_sets[i]):
                layer.append(i)
                layer_paths |= path_sets[i]
                placed[i] = True
        if layer:
            layers.append(layer)
        if all(placed):
            break

    # sequential_after: intersect prior packs; else previous layer when not parallel.
    meta: list[dict[str, Any]] = []
    for i, idxs in enumerate(pack_index_lists):
        seq_after: list[int] = []
        for j in range(i):
            if path_sets[i] & path_sets[j]:
                seq_after.append(j)
        # No intersection → depend on i-1 only when not same parallel layer.
        if not seq_after and i > 0:
            # only if not parallel with i-1
            same_layer = any(i in layer and (i - 1) in layer for layer in layers)
            if not same_layer:
                seq_after.append(i - 1)
        oversize = len(idxs) == 1 and file_score([steps[idxs[0]]]) > HARD_MAX
        meta.append(
            {
                "step_indices": idxs,
                "sequential_after_pack_indexes": seq_after,
                "packing_exception": "oversize_step" if oversize else None,
                "paths": sorted(path_sets[i]),
                "estimated_context_units": file_score([steps[k] for k in idxs]),
            }
        )

    # parallel_group labels
    for layer_i, layer in enumerate(layers):
        if len(layer) < 2:
            continue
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
            exist_paths = (
                set().union(*(step_paths(steps[i]) for i in existing))
                if existing
                else set()
            )
            cand_paths = (
                set().union(*(step_paths(steps[i]) for i in candidate))
                if candidate
                else set()
            )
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

    components = collision_components(steps)
    # Process components in order of first index
    components.sort(key=lambda c: c[0])
    raw_packs: list[list[int]] = []
    for comp in components:
        raw_packs.extend(pack_component(comp, steps))
    raw_packs = _merge_disjoint_packs(raw_packs, steps)

    meta = assign_parallel_and_edges(raw_packs, steps)
    packs_out: list[dict[str, Any]] = []
    filenames: list[str] = []
    for i, _m in enumerate(meta):
        seq = i + 1
        filename = f"trp-{short_branch}-{review_id}-pack-{seq:02d}.md"
        filenames.append(filename)

    for i, m in enumerate(meta):
        seq = i + 1
        filename = filenames[i]
        seq_after_paths = [filenames[j] for j in m["sequential_after_pack_indexes"]]
        units = m["estimated_context_units"]
        complexity = (
            "small" if units < 80_000 else "medium" if units <= HARD_MAX else "large"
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
            "sequential_after": seq_after_paths,
            "estimated_context_units": units,
            "target_files": m["paths"],
        }
        if m.get("parallel_group"):
            fm["parallel_group"] = m["parallel_group"]
        if m.get("packing_exception"):
            fm["packing_exception"] = m["packing_exception"]
        packs_out.append(
            {
                "filename": filename,
                "pack_sequence": seq,
                "frontmatter": fm,
                "step_indices": m["step_indices"],
                "estimated_context_units": units,
            }
        )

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
