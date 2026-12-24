"""View handlers for graph-backed change_context."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from change_context_core import (
    HOTSPOT_DIRS,
    HOTSPOT_KINDS,
    TESTS_MAX_FILES,
    ChangeContextError,
    is_test_path,
)

if TYPE_CHECKING:
    from change_context import Ctx, Normalizer, Target


def _symbols(norm: Normalizer, items: Any, cap: int) -> list[Any]:
    out: list[Any] = []
    for item in (items or [])[:cap]:
        out.append(norm.symbol(item) if isinstance(item, dict) else item)
    return out


def _scope_filter(rows: list[dict[str, Any]], target: Target) -> list[dict[str, Any]]:
    if target.kind == "all":
        return rows
    scope = set(target.files)
    return [r for r in rows if r.get("file") in scope]


def view_ensure(ctx: Ctx) -> dict[str, Any]:
    status = ctx.need_engine().status()
    graph = {
        "nodes": status.get("nodes"),
        "files": status.get("files"),
        "languages": status.get("languages"),
        "built_at_commit": status.get("built_at_commit"),
        "fresh": status.get("built_at_commit") == status.get("current_sha"),
        "build_incomplete": status.get("build_incomplete"),
    }
    return {"installed": True, **ctx.engine_info, "graph": graph}


def view_files(ctx: Ctx) -> dict[str, Any]:
    target = ctx.need_target(allow_empty=True)
    return {"target": target.describe(), "files": target.files, "notes": target.notes}


def view_review(ctx: Ctx) -> dict[str, Any]:
    target, engine, norm, cap = ctx.need_target(), ctx.need_engine(), ctx.norm, ctx.cap
    detect: dict[str, Any] = {}
    if target.diff_base:
        detect = engine.detect_changes(target.diff_base)
    impact = engine.impact(base=target.diff_base, files=target.files, max_files=cap)
    changed = set(target.files)
    impacted = [
        p
        for p in (norm.path(f) for f in impact.get("impacted_files") or [])
        if p and p not in changed
    ]
    functions = detect.get("changed_functions") or []
    return {
        "target": target.describe(),
        "risk": detect.get("risk_score", impact.get("risk")),
        "changed_symbols": _symbols(norm, functions, cap),
        "impacted_files": [p for p in impacted if not is_test_path(p)],
        "impacted_tests": [p for p in impacted if is_test_path(p)],
        "removed_symbols": _symbols(norm, detect.get("removed_symbols"), cap),
        "test_gaps": _symbols(norm, detect.get("test_gaps"), cap),
        "unmatched_files": [norm.path(f) for f in impact.get("unmatched_files") or []],
        "truncated": bool(
            impact.get("truncated")
            or detect.get("functions_truncated")
            or len(functions) > cap
        ),
        "notes": target.notes,
    }


def _caller_entry(
    norm: Normalizer, symbol: str, data: dict[str, Any]
) -> dict[str, Any]:
    status = data.get("status")
    entry: dict[str, Any] = {"symbol": norm.qualified(symbol), "status": status}
    if status == "ok":
        seen: set[tuple[str | None, Any]] = set()
        callers = []
        for row in data.get("results") or []:
            file = norm.path(row.get("file_path"))
            line = (row.get("call_site") or {}).get("line") or row.get("line_start")
            if (file, line) in seen:
                continue
            seen.add((file, line))
            callers.append(
                {"symbol": row.get("name"), "file": file, "line": line}
                | ({"is_test": True} if row.get("is_test") else {})
            )
        entry["callers"] = callers
    elif status == "ambiguous":
        entry["candidates"] = [
            norm.qualified(c.get("qualified_name"))
            for c in data.get("candidates") or []
        ]
    else:
        entry["message"] = data.get("summary")
    return entry


def _engine_symbol(repo: Path, symbol: str) -> tuple[str, str]:
    """Return (query pattern, engine target) for a user symbol."""
    head, sep, tail = symbol.partition("::")
    if sep and not Path(head).is_absolute() and (repo / head).is_file():
        return "callers_of", f"{repo / head}::{tail}"
    if not sep and "/" in symbol and (repo / symbol).is_file():
        return "importers_of", symbol
    return "callers_of", symbol


def view_callers(ctx: Ctx) -> dict[str, Any]:
    engine, norm = ctx.need_engine(), ctx.norm
    symbols: list[str] = list(ctx.args.symbol or [])
    changed: set[str] = set()
    described: dict[str, Any] | None = None
    if not symbols:
        from change_context import resolve_target

        target = resolve_target(ctx.args, ctx.runner, ctx.repo)
        if not target.diff_base:
            raise ChangeContextError(
                "bad_target", "callers needs --symbol or a diff target"
            )
        changed, described = set(target.files), target.describe()
        functions = engine.detect_changes(target.diff_base).get("changed_functions")
        symbols = [f["qualified_name"] for f in (functions or [])[: ctx.cap]]
    entries = []
    for symbol in symbols:
        pattern, query_target = _engine_symbol(ctx.repo, symbol)
        entries.append(_caller_entry(norm, symbol, engine.query(pattern, query_target)))
    caller_files = sorted(
        {c["file"] for e in entries for c in e.get("callers", []) if c.get("file")}
    )
    result: dict[str, Any] = {"symbols": entries, "caller_files": caller_files}
    if described:
        result["target"] = described
        result["outside_files"] = [f for f in caller_files if f not in changed]
    return result


def view_tests(ctx: Ctx) -> dict[str, Any]:
    target, engine, norm = ctx.need_target(), ctx.need_engine(), ctx.norm
    impact = engine.impact(
        base=target.diff_base, files=target.files, max_files=TESTS_MAX_FILES
    )
    tests = {f for f in target.files if is_test_path(f)}
    tests |= {
        p
        for p in (norm.path(f) for f in impact.get("impacted_files") or [])
        if p and is_test_path(p)
    }
    untested: list[Any] = []
    if target.diff_base:
        gaps = engine.detect_changes(target.diff_base).get("test_gaps")
        untested = _symbols(norm, gaps, ctx.cap)
    unmatched = [norm.path(f) for f in impact.get("unmatched_files") or []]
    return {
        "target": target.describe(),
        "impacted_tests": sorted(tests),
        "untested_changed": untested,
        "selection_complete": not impact.get("truncated") and not unmatched,
        "unmatched_files": unmatched,
        "notes": target.notes,
    }


def view_dead_code(ctx: Ctx) -> dict[str, Any]:
    target = ctx.need_target(allow_empty=ctx.args.target == "all")
    rows = [ctx.norm.symbol(r) for r in ctx.need_engine().dead_code(ctx.args.kind)]
    found = _scope_filter(rows, target)
    return {"target": target.describe(), "findings": found, "total": len(found)}


def _hotspot_filters(target: Target, paths: list[str]) -> list[str | None]:
    """Engine path filters: the engine caps results, so query per directory."""
    if target.kind == "all":
        return [p.rstrip("/") for p in paths] or [None]
    if target.kind == "paths":
        return [p.rstrip("/") for p in paths]
    dirs = sorted({str(Path(f).parent) for f in target.files})
    if "." in dirs or len(dirs) > HOTSPOT_DIRS:
        return [None]
    return list(dirs)


def view_hotspots(ctx: Ctx) -> dict[str, Any]:
    target = ctx.need_target(allow_empty=ctx.args.target == "all")
    engine, truncated = ctx.need_engine(), False
    rows: dict[tuple[Any, Any], dict[str, Any]] = {}
    for path in _hotspot_filters(target, ctx.args.paths):
        data = engine.large_functions(ctx.args.min_lines, ctx.args.kind, path)
        truncated = truncated or bool(data.get("truncated"))
        for raw in data.get("results") or []:
            if raw.get("kind") not in HOTSPOT_KINDS:
                continue
            row = ctx.norm.symbol(raw)
            rows[(row.get("file"), row.get("line_start"))] = row
    found = _scope_filter(list(rows.values()), target)
    found.sort(key=lambda r: -int(r.get("line_count") or 0))
    return {
        "target": target.describe(),
        "min_lines": ctx.args.min_lines,
        "findings": found,
        "total": len(found),
        "truncated": truncated,
    }


def _check_rename_status(ctx: Ctx, symbol: str, data: dict[str, Any]) -> None:
    status = data.get("status")
    if status == "ambiguous":
        raise ChangeContextError(
            "ambiguous_symbol",
            data.get("summary") or "symbol is ambiguous",
            candidates=[
                ctx.norm.qualified(c.get("qualified_name"))
                for c in data.get("candidates") or []
            ],
        )
    if status != "ok":
        raise ChangeContextError(
            "symbol_not_found", data.get("summary") or f"no symbol {symbol}"
        )


def view_rename_preview(ctx: Ctx) -> dict[str, Any]:
    symbols = ctx.args.symbol or []
    if len(symbols) != 1 or not ctx.args.new_name:
        raise ChangeContextError(
            "bad_target", "rename-preview needs one --symbol and --new-name"
        )
    engine = ctx.need_engine()
    _, query_target = _engine_symbol(ctx.repo, symbols[0])
    data = engine.query("callers_of", query_target)
    if data.get("status") == "ok":
        data = engine.rename_preview(query_target, ctx.args.new_name, ctx.args.kind)
    _check_rename_status(ctx, symbols[0], data)
    edits = [
        {
            "file": ctx.norm.path(e.get("file")),
            "line": e.get("line"),
            "column": e.get("column"),
            "site": e.get("site"),
            "confidence": e.get("confidence"),
        }
        for e in data.get("edits") or []
    ]
    return {
        "qualified_name": ctx.norm.qualified(data.get("qualified_name")),
        "old_name": symbols[0],
        "new_name": ctx.args.new_name,
        "edits": edits,
        "edit_count": len(edits),
    }


def view_overview(ctx: Ctx) -> dict[str, Any]:
    engine = ctx.need_engine()
    data = engine.architecture(
        "standard" if ctx.args.budget == "standard" else "minimal"
    )
    status = engine.status()
    return {
        "files": status.get("files"),
        "languages": status.get("languages"),
        "modules": [
            {
                "name": c.get("name"),
                "size": c.get("size"),
                "cohesion": c.get("cohesion"),
                "language": c.get("dominant_language"),
            }
            for c in data.get("communities") or []
        ],
        "coupling": [
            {
                "from": e.get("source_community"),
                "to": e.get("target_community"),
                "edges": e.get("edge_count"),
            }
            for e in data.get("cross_community_edges") or []
        ],
        "warnings": data.get("warnings") or [],
        "truncated": bool(data.get("truncated")),
    }
