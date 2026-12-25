"""Refresh area ``status.yaml`` after wording-only absorb (``--sync-status``).

Open (``rev: ?``) stems get ``digest`` recomputed from the parsed docs, stale
``challenge`` rows go ``dirty``, and ``mint_hash`` is recomputed when it was
valid before the run. Frozen stems are never touched: a digest change on a
frozen stem is an obligation change, and minting stays a skill decision.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import Issue, Item
from .parse import parse_planning_dir
from .workspace import (
    _levels_for_dir,
    challenge_map,
    compute_doc_digest,
    compute_mint_hash,
    find_repo_root,
    find_status_path,
    invalidate_challenge_on_digest_change,
    is_open_rev,
    load_status,
    phase_root,
    resolve_within_root,
    stems_for_dir,
    write_status_yaml,
)


def _short(value: Any) -> str:
    text = str(value) if value else "none"
    return text.removeprefix("sha256:")[:8]


def _sync_digests(
    planning_dir: Path, levels: dict[str, Any], items: list[Item]
) -> list[str]:
    """Refresh open-stem digests in place; report frozen-stem drift as skips."""
    changes: list[str] = []
    for doc in stems_for_dir(planning_dir):
        row = levels.get(doc)
        if not isinstance(row, dict):
            continue
        live = compute_doc_digest(items, doc)
        if row.get("digest") == live:
            continue
        if not is_open_rev(row.get("rev")):
            changes.append(f"skip\tfrozen\t{doc}\tdigest drift, mint decision")
            continue
        changes.append(
            f"sync\tdigest\t{doc}\t{_short(row.get('digest'))}>{_short(live)}"
        )
        row["digest"] = live
    return changes


def _sync_challenge(status: dict[str, Any], *, next_track: bool) -> list[str]:
    """Dirty stale challenge rows; report each status flip."""
    challenge = challenge_map(status, next_track=next_track)
    before = {doc: dict(row) for doc, row in challenge.items() if isinstance(row, dict)}
    invalidate_challenge_on_digest_change(status, next_track=next_track)
    return [
        f"sync\tchallenge\t{doc}\t{before[doc].get('status')}>dirty"
        for doc, row in challenge.items()
        if isinstance(row, dict)
        and row.get("status") != before.get(doc, {}).get("status")
    ]


def sync_status(planning_dir: Path) -> tuple[list[str], list[Issue]]:
    """Return (change lines, issues). Writes ``status.yaml`` only on change."""
    items, issues = parse_planning_dir(planning_dir)
    if any(issue.severity == "error" for issue in issues):
        return [], issues
    status_path = find_status_path(planning_dir)
    if status_path is None:
        return [], [Issue.error("NO_STATUS", f"no status.yaml for {planning_dir}")]
    try:
        resolve_within_root(status_path, find_repo_root(phase_root(planning_dir)))
    except ValueError as exc:
        return [], [Issue.error("PATH_OUTSIDE_ROOT", str(exc))]
    status, load_issues = load_status(status_path)
    if status is None:
        return [], load_issues
    mint_was_valid = status.get("mint_hash") == compute_mint_hash(status)
    levels = _levels_for_dir(status, planning_dir)
    next_track = levels is status.get("next_levels")
    changes = _sync_digests(planning_dir, levels, items)
    changes += _sync_challenge(status, next_track=next_track)
    mint = compute_mint_hash(status)
    # A hand-bumped rev/pin leaves mint_hash invalid before this run; keep it so
    # the validator still reports HAND_BUMP instead of laundering the edit.
    if mint_was_valid and status.get("mint_hash") != mint:
        changes.append(
            f"sync\tmint_hash\t{_short(status.get('mint_hash'))}>{_short(mint)}"
        )
        status["mint_hash"] = mint
    if any(line.startswith("sync\t") for line in changes):
        write_status_yaml(status_path, status)
    return changes, []
