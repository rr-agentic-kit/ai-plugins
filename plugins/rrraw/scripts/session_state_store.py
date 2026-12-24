"""Storage I/O, JSON envelope, and projection helpers for session_state_cli."""

from __future__ import annotations

import contextlib
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

_DEFAULT_DECISIONS_TAIL = 3
_DEFAULT_ASSUMPTIONS_TAIL = 5


def _envelope(
    command: str, *, ok: bool, result: Any = None, error: dict[str, Any] | None = None
) -> int:
    json.dump(
        {"command": command, "ok": ok, "result": result, "error": error}, sys.stdout
    )
    sys.stdout.write("\n")
    sys.stdout.flush()
    return 0 if ok else 1


def _fail(command: str, code: str, message: str) -> int:
    return _envelope(command, ok=False, error={"code": code, "message": message})


def _touch_metadata(data: dict[str, Any], updated: str | None) -> None:
    """Set metadata.updated when a value is given and metadata is an object."""
    if not updated:
        return
    meta = data.setdefault("metadata", {})
    if isinstance(meta, dict):
        meta["updated"] = updated


def _missing_checkpoint(command: str, path: Path) -> int | None:
    """Failure code when the checkpoint file is absent, else None."""
    if path.is_file():
        return None
    return _fail(command, "MISSING_CHECKPOINT", f"not found: {path}")


def _load(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("session-state root must be an object")
    return data


def _atomic_write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".session-state.", suffix=".json", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


def _tail(items: Any, n: int) -> list[Any]:
    if not isinstance(items, list):
        return []
    if n <= 0:
        return []
    return items[-n:]


def _project_view(
    data: dict[str, Any], preset: str, decisions_n: int, assumptions_n: int
) -> dict[str, Any]:
    """Projection for the view command (never includes item_registry: bloat)."""
    if preset == "status":
        return {
            "metadata": data.get("metadata"),
            "checkpoint": data.get("checkpoint"),
            "preferences": data.get("preferences"),
        }
    if preset == "tail":
        return {
            "decisions_tail": _tail(data.get("decisions"), decisions_n),
            "assumptions_tail": _tail(data.get("assumptions"), assumptions_n),
            "level_facts_tail": {
                k: _tail(v, assumptions_n) if isinstance(v, list) else v
                for k, v in (data.get("level_facts") or {}).items()
            },
        }
    return {  # resume (default)
        "metadata": data.get("metadata"),
        "checkpoint": data.get("checkpoint"),
        "preferences": data.get("preferences"),
        "resolution": data.get("resolution"),
        "cuts": data.get("cuts"),
        "project_posture": data.get("project_posture"),
        "discovery_complete": data.get("discovery_complete"),
        "frozen_levels": data.get("frozen_levels"),
        "decisions_tail": _tail(data.get("decisions"), decisions_n),
        "assumptions_tail": _tail(data.get("assumptions"), assumptions_n),
        "composed_docs": data.get("composed_docs"),
        "note_sessions": data.get("note_sessions"),
    }


def _parse_json_arg(raw: str, command: str) -> tuple[Any | None, int | None]:
    try:
        return json.loads(raw), None
    except json.JSONDecodeError as e:
        return None, _fail(command, "INVALID_JSON", str(e))


def _load_json_object_cmd(
    path: Path, raw_json: str, command: str, invalid_msg: str
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, int | None]:
    """Check checkpoint existence, parse JSON object arg, and load state."""
    if (rc := _missing_checkpoint(command, path)) is not None:
        return None, None, rc
    obj, err = _parse_json_arg(raw_json, command)
    if err is not None:
        return None, None, err
    if not isinstance(obj, dict):
        return None, None, _fail(command, "INVALID_JSON", invalid_msg)
    return _load(path), obj, None


def _find_single_fact_index(
    bucket: list[Any], level: str, match: str, command: str
) -> tuple[int | None, int | None]:
    hits = [i for i, row in enumerate(bucket) if isinstance(row, str) and match in row]
    if not hits:
        return None, _fail(command, "NO_MATCH", f"no level_facts.{level} entry matches")
    if len(hits) > 1:
        return None, _fail(
            command, "AMBIGUOUS_MATCH", f"{len(hits)} entries match; narrow --match"
        )
    return hits[0], None


def _upsert_note_index_row(bucket: list[Any], obj: dict[str, Any]) -> bool:
    for i, row in enumerate(bucket):
        if isinstance(row, dict) and row.get("id") == obj["id"]:
            bucket[i] = {**row, **obj}
            return True
    bucket.append(obj)
    return False
