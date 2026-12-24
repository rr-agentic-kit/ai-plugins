"""Mint hash, digest, and challenge lifecycle for validate_planning_script."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .constants import (
    DOC_STEMS,
    canonicalize_doc_stem,
)
from .models import Item


def is_frozen_rev(rev: Any) -> bool:
    return isinstance(rev, int) and not isinstance(rev, bool) and rev >= 1


def is_open_rev(rev: Any) -> bool:
    return rev == "?" or rev is None


def compute_doc_digest(items: list[Item], doc: str) -> str:
    records = [item.to_record() for item in items if item.doc == doc]
    records.sort(key=lambda row: str(row.get("id", "")))
    payload = json.dumps(records, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _canonical_pins(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return {}
    pins: dict[str, Any] = {}
    for name, pin in raw.items():
        if isinstance(pin, dict):
            pins[str(name)] = {"digest": pin.get("digest"), "rev": pin.get("rev")}
        else:
            pins[str(name)] = pin
    return pins


def _canonical_level(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return {}
    return {
        "digest": raw.get("digest"),
        "pins": _canonical_pins(raw.get("pins")),
        "rev": raw.get("rev"),
    }


def _canonical_levels(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return {}
    return {str(name): _canonical_level(value) for name, value in raw.items()}


def canonical_mint_payload(status: dict[str, Any]) -> dict[str, Any]:
    # MINT_EXCLUDED_KEYS (claude_config_version, product_status, challenge,
    # next_challenge, owner, mint_hash) stay out — unknown top-level keys are ignored.
    return {
        "docs": str(status.get("docs", "")),
        "docs_shipped": bool(status.get("docs_shipped", False)),
        "levels": _canonical_levels(status.get("levels")),
        "next": status.get("next"),
        "next_levels": _canonical_levels(status.get("next_levels")),
        "product": str(status.get("product", "")),
        "track": str(status.get("track", "")),
    }


def compute_mint_hash(status: dict[str, Any]) -> str:
    payload = json.dumps(
        canonical_mint_payload(status),
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _challenge_key(*, next_track: bool) -> str:
    return "next_challenge" if next_track else "challenge"


def _status_levels_key(*, next_track: bool) -> str:
    return "next_levels" if next_track else "levels"


def challenge_map(
    status: dict[str, Any], *, next_track: bool = False
) -> dict[str, Any]:
    key = _challenge_key(next_track=next_track)
    raw = status.get(key)
    if not isinstance(raw, dict):
        empty: dict[str, Any] = {}
        status[key] = empty
        return empty
    return raw


def challenge_doc_stem(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    token = value.strip().split()[0]
    if token.endswith(".md"):
        token = token[:-3]
    canonical = canonicalize_doc_stem(token)
    if canonical in DOC_STEMS:
        return canonical
    return None


def _live_digest(status: dict[str, Any], doc: str, *, next_track: bool) -> str | None:
    levels = status.get(_status_levels_key(next_track=next_track))
    if not isinstance(levels, dict):
        return None
    row = levels.get(doc)
    if not isinstance(row, dict):
        return None
    digest = row.get("digest")
    return digest if isinstance(digest, str) else None


def invalidate_challenge_on_compose(
    status: dict[str, Any],
    doc: str,
    *,
    next_track: bool = False,
) -> None:
    if doc not in DOC_STEMS:
        return
    row = challenge_map(status, next_track=next_track).get(doc)
    if not isinstance(row, dict):
        return
    if row.get("status") in {"clean", "dirty-accepted"}:
        row["status"] = "dirty"


def invalidate_challenge_on_digest_change(
    status: dict[str, Any],
    *,
    next_track: bool = False,
) -> None:
    challenge = challenge_map(status, next_track=next_track)
    for doc, row in challenge.items():
        if doc not in DOC_STEMS or not isinstance(row, dict):
            continue
        if _live_digest(status, doc, next_track=next_track) != row.get(
            "scanned_digest"
        ):
            row["status"] = "dirty"


def _collect_dirty_stems(findings: list[Any]) -> set[str]:
    dirty_stems: set[str] = set()
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        stem = challenge_doc_stem(finding.get("doc"))
        if stem is None:
            stem = challenge_doc_stem(finding.get("doc_ref"))
        if stem is not None:
            dirty_stems.add(stem)
    return dirty_stems


def _collect_scanned_stems(
    docs_reviewed: list[Any] | None, dirty_stems: set[str]
) -> set[str]:
    scanned: set[str] = set()
    if docs_reviewed:
        for name in docs_reviewed:
            stem = challenge_doc_stem(name)
            if stem is not None:
                scanned.add(stem)
    if not scanned:
        scanned = set(dirty_stems)
    return scanned


def stamp_challenge_status(
    status: dict[str, Any],
    findings: list[Any],
    docs_reviewed: list[Any] | None = None,
    *,
    next_track: bool = False,
) -> None:
    challenge = challenge_map(status, next_track=next_track)
    dirty_stems = _collect_dirty_stems(findings)
    scanned = _collect_scanned_stems(docs_reviewed, dirty_stems)
    for doc in scanned:
        challenge[doc] = {
            "status": "dirty" if doc in dirty_stems else "clean",
            "scanned_digest": _live_digest(status, doc, next_track=next_track),
        }


def accept_challenge_residual(
    status: dict[str, Any],
    docs: list[str],
    *,
    next_track: bool = False,
) -> None:
    challenge = challenge_map(status, next_track=next_track)
    for doc in docs:
        if doc not in DOC_STEMS:
            continue
        row = challenge.get(doc)
        if not isinstance(row, dict):
            row = {"scanned_digest": None}
            challenge[doc] = row
        row["status"] = "dirty-accepted"
        digest = _live_digest(status, doc, next_track=next_track)
        if digest is not None:
            row["scanned_digest"] = digest
        elif "scanned_digest" not in row:
            row["scanned_digest"] = None
