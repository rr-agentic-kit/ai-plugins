#!/usr/bin/env python3
"""Change context for a git target, backed by a local code graph.

  python3 change_context.py ensure [--install]
  python3 change_context.py files   [--target mr|staged|worktree|range|paths|all] [--base B]
  python3 change_context.py review  [--target …] [--budget compact|standard] [--out PATH]
  python3 change_context.py callers [--symbol NAME|path::NAME|FILE …] [--target …]
  python3 change_context.py tests   [--target …]
  python3 change_context.py dead-code|hotspots [--target … | --target all] [--kind Function]
  python3 change_context.py rename-preview --symbol OLD --new-name NEW
  python3 change_context.py overview

Consumers name a view and a target; base/branch resolution and the graph engine
(code-review-graph) stay inside this script. Contract: ../refs/change-context.md.

Stdout: one JSON envelope {command, ok, result, error}. Exit 0 ok; 1 error; 2 usage.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

COMMAND = "change-context"
CRG_BIN_ENV = "RR_CRG_BIN"
CRG_NAME = "code-review-graph"
CRG_SPEC = "code-review-graph>=2.4,<3"
MIN_VERSION = (2, 4)
MAX_MAJOR = 2
EXIT_LOCKED = 75
TAIL_CHARS = 600

VIEWS = (
    "ensure",
    "files",
    "review",
    "callers",
    "tests",
    "dead-code",
    "hotspots",
    "rename-preview",
    "overview",
)
TARGETS = ("mr", "staged", "worktree", "range", "paths", "all")
TARGET_VIEWS = {"files", "review", "tests", "dead-code", "hotspots"}
BUDGETS = {"compact": 25, "standard": 100}
TESTS_MAX_FILES = 500
SCAN_LIMIT = 1000
HOTSPOT_DIRS = 20
HOTSPOT_KINDS = ("Function", "Class")

SKILLS_DIR = Path(__file__).resolve().parents[2]
RR_CI_PROJECT = SKILLS_DIR / "s-ci" / "scripts"

_TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|specs?|testing)/"
    r"|(^|/)test_[^/]+\.py$"
    r"|_test\.(py|go|rs|exs?)$"
    r"|\.(test|spec)\.[cm]?[jt]sx?$"
    r"|(Test|Tests|IT|Spec)\.(java|kt|kts|scala|cs|swift|php)$"
    r"|_spec\.rb$"
)
_VERSION = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")

Runner = Callable[[Sequence[str], Path], "subprocess.CompletedProcess[str]"]


def run_cmd(cmd: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(cmd), cwd=cwd, capture_output=True, text=True, check=False
    )


class ChangeContextError(Exception):
    def __init__(self, code: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = {k: v for k, v in extra.items() if v is not None}


def _tail(text: str) -> str:
    return text.strip()[-TAIL_CHARS:]


def is_test_path(path: str) -> bool:
    return bool(_TEST_PATH.search(path))


def _parse_json(text: str) -> Any:
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON in output")
    return json.loads(text[min(starts) :])


# --- target resolution (git; no graph) -------------------------------------


@dataclass
class Target:
    kind: str
    files: list[str]
    deleted: list[str] = field(default_factory=list)
    diff_base: str | None = None
    base_ref: str | None = None
    merge_base: str | None = None
    source: str | None = None
    notes: list[str] = field(default_factory=list)

    def describe(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "kind": self.kind,
            "base_ref": self.base_ref,
            "merge_base": self.merge_base,
            "source": self.source,
            "file_count": len(self.files),
            "deleted": self.deleted,
        }
        return {k: v for k, v in out.items() if v not in (None, [])}


def _git(runner: Runner, repo: Path, *args: str) -> str:
    res = runner(["git", *args], repo)
    if res.returncode != 0:
        raise ChangeContextError(
            "bad_target", f"git {' '.join(args)} failed: {_tail(res.stderr)}"
        )
    return res.stdout


def _name_status(out: str) -> tuple[list[str], list[str]]:
    files: list[str] = []
    deleted: list[str] = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status, path = parts[0], parts[-1]
        if status.startswith("D"):
            deleted.append(path)
            continue
        files.append(path)
        if status.startswith("R") and len(parts) == 3:
            deleted.append(parts[1])
    return files, deleted


def _resolve_mr_base(runner: Runner, repo: Path, base: str | None) -> dict[str, Any]:
    cmd = ["uv", "run", "--quiet", "--project", str(RR_CI_PROJECT), "rr-ci"]
    cmd += ["resolve-base", *(["--base", base] if base else [])]
    res = runner(cmd, repo)
    try:
        payload = _parse_json(res.stdout)
    except ValueError:
        raise ChangeContextError(
            "bad_target", f"rr-ci resolve-base gave no JSON: {_tail(res.stderr)}"
        ) from None
    if not payload.get("ok") or not (payload.get("result") or {}).get("merge_base"):
        error = payload.get("error") or {}
        raise ChangeContextError(
            "bad_target", error.get("message") or "base resolution failed"
        )
    result: dict[str, Any] = payload["result"]
    return result


def _narrow(files: list[str], prefixes: list[str]) -> list[str]:
    if not prefixes:
        return files
    clean = [p.rstrip("/") for p in prefixes]
    return [f for f in files if any(f == p or f.startswith(p + "/") for p in clean)]


def resolve_target(args: argparse.Namespace, runner: Runner, repo: Path) -> Target:
    kind: str = args.target
    paths: list[str] = args.paths or []
    if kind == "mr":
        info = _resolve_mr_base(runner, repo, args.base)
        mb = info["merge_base"]
        files, deleted = _name_status(
            _git(runner, repo, "diff", "--name-status", "-M", f"{mb}..HEAD")
        )
        target = Target(
            "mr",
            files,
            deleted,
            diff_base=mb,
            base_ref=info.get("base_ref"),
            merge_base=mb,
            source=info.get("source"),
        )
    elif kind == "staged":
        files, deleted = _name_status(
            _git(runner, repo, "diff", "--cached", "--name-status", "-M")
        )
        target = Target("staged", files, deleted, diff_base="HEAD")
    elif kind == "worktree":
        files, deleted = _name_status(
            _git(runner, repo, "diff", "--name-status", "-M", "HEAD")
        )
        untracked = _git(runner, repo, "ls-files", "--others", "--exclude-standard")
        files += [f for f in untracked.splitlines() if f and f not in files]
        target = Target("worktree", files, deleted, diff_base="HEAD")
    elif kind == "range":
        target = _resolve_range(args.range, runner, repo)
    elif kind == "paths":
        if not paths:
            raise ChangeContextError("bad_target", "--target paths needs --paths")
        missing = [p for p in paths if not (repo / p).exists()]
        if missing:
            raise ChangeContextError("bad_target", f"paths not found: {missing}")
        listed = _git(runner, repo, "ls-files", "--", *paths).splitlines()
        return Target("paths", [f for f in listed if f])
    else:
        return Target("all", [])
    target.files = _narrow(target.files, paths)
    target.deleted = _narrow(target.deleted, paths)
    return target


def _resolve_range(spec: str | None, runner: Runner, repo: Path) -> Target:
    if not spec or ".." not in spec:
        raise ChangeContextError("bad_target", "--target range needs --range A..B")
    three_dot = "..." in spec
    start, end = spec.split("..." if three_dot else "..", 1)
    end = end or "HEAD"
    base = start
    if three_dot:
        base = _git(runner, repo, "merge-base", start, end).strip()
    files, deleted = _name_status(
        _git(runner, repo, "diff", "--name-status", "-M", f"{base}..{end}")
    )
    target = Target("range", files, deleted, diff_base=base, merge_base=base)
    head = _git(runner, repo, "rev-parse", "HEAD").strip()
    if _git(runner, repo, "rev-parse", end).strip() != head:
        target.notes.append("range_end_not_head: graph reflects HEAD, not range end")
    return target


# --- graph engine (code-review-graph CLI; the only CRG-aware code) ----------


def _parse_version(text: str) -> tuple[int, int] | None:
    match = _VERSION.search(text)
    return (int(match.group(1)), int(match.group(2))) if match else None


def install_command() -> list[str] | None:
    if shutil.which("uv"):
        return ["uv", "tool", "install", CRG_SPEC]
    if shutil.which("pipx"):
        return ["pipx", "install", CRG_SPEC]
    return None


def find_binary() -> str | None:
    override = os.environ.get(CRG_BIN_ENV)
    if override:
        return override if Path(override).exists() else None
    found = shutil.which(CRG_NAME)
    if found:
        return found
    local = Path.home() / ".local" / "bin" / CRG_NAME
    return str(local) if local.exists() else None


class CrgCli:
    """Adapter over the code-review-graph CLI. Swap this class to change engines."""

    def __init__(self, runner: Runner, repo: Path, binary: str) -> None:
        self.runner = runner
        self.repo = repo
        self.binary = binary

    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return self.runner([self.binary, *args, "--repo", str(self.repo)], self.repo)

    def version(self) -> str:
        res = self.runner([self.binary, "--version"], self.repo)
        return res.stdout.strip()

    def refresh(self) -> None:
        res = self._run("update", "-q", "--wait")
        if res.returncode == EXIT_LOCKED:
            raise ChangeContextError("graph_busy", "another graph write holds the lock")
        if res.returncode != 0:
            raise ChangeContextError(
                "graph_build_failed", f"graph update failed: {_tail(res.stderr)}"
            )

    def _json(self, *args: str) -> Any:
        res = self._run(*args)
        if res.returncode != 0:
            raise ChangeContextError(
                "graph_query_failed", f"{args[0]} failed: {_tail(res.stderr)}"
            )
        try:
            return _parse_json(res.stdout)
        except ValueError:
            raise ChangeContextError(
                "graph_query_failed", f"{args[0]} gave no JSON: {_tail(res.stdout)}"
            ) from None

    def status(self) -> dict[str, Any]:
        data: dict[str, Any] = self._json("status", "--json")
        return data

    def detect_changes(self, base: str) -> dict[str, Any]:
        data: dict[str, Any] = self._json("detect-changes", "--base", base)
        return data

    def impact(
        self, *, base: str | None, files: list[str], max_files: int
    ) -> dict[str, Any]:
        args = ["impact", "--detail-level", "compact", "--max-files", str(max_files)]
        args += ["--base", base] if base else ["--files", *files]
        data: dict[str, Any] = self._json(*args)
        return data

    def query(self, pattern: str, target: str) -> dict[str, Any]:
        data: dict[str, Any] = self._json("query", pattern, target)
        return data

    def dead_code(self, kind: str | None) -> list[dict[str, Any]]:
        args = ["dead-code", "--json", "--limit", "0"]
        data: list[dict[str, Any]] = self._json(
            *args, *(["--kind", kind] if kind else [])
        )
        return data

    def large_functions(
        self, min_lines: int, kind: str | None, path: str | None
    ) -> dict[str, Any]:
        args = ["large-functions", "--min-lines", str(min_lines)]
        args += ["--limit", str(SCAN_LIMIT), *(["--kind", kind] if kind else [])]
        data: dict[str, Any] = self._json(*args, *(["--path", path] if path else []))
        return data

    def rename_preview(self, old: str, new: str, kind: str | None) -> dict[str, Any]:
        args = ["refactor", "rename", "--old-name", old, "--new-name", new]
        data: dict[str, Any] = self._json(*args, *(["--kind", kind] if kind else []))
        return data

    def architecture(self, detail: str) -> dict[str, Any]:
        data: dict[str, Any] = self._json("architecture", "--detail-level", detail)
        return data


def ensure_engine(
    runner: Runner, repo: Path, *, install: bool
) -> tuple[CrgCli, dict[str, Any]]:
    binary = find_binary()
    installed_now = False
    if binary is None:
        cmd = install_command()
        if not install:
            raise ChangeContextError(
                "crg_missing",
                f"{CRG_NAME} is not installed; ask the user, then rerun with --install",
                install_command=shlex.join(cmd) if cmd else None,
            )
        if cmd is None:
            raise ChangeContextError("install_failed", "neither uv nor pipx is on PATH")
        res = runner(cmd, repo)
        if res.returncode != 0:
            raise ChangeContextError(
                "install_failed", f"{shlex.join(cmd)} failed: {_tail(res.stderr)}"
            )
        binary = find_binary()
        if binary is None:
            raise ChangeContextError(
                "install_failed", f"installed but {CRG_NAME} is not on PATH"
            )
        installed_now = True
    engine = CrgCli(runner, repo, binary)
    raw = engine.version()
    version = _parse_version(raw)
    if version is None or version < MIN_VERSION or version[0] > MAX_MAJOR:
        raise ChangeContextError(
            "unsupported_version",
            f"need {CRG_SPEC}, found {raw or 'unknown'}",
            install_command=shlex.join(["uv", "tool", "install", "--force", CRG_SPEC]),
        )
    engine.refresh()
    return engine, {"version": raw.split()[-1], "installed_now": installed_now}


# --- normalization (engine output -> our keys) ------------------------------


class Normalizer:
    def __init__(self, repo: Path) -> None:
        self.roots = sorted({str(repo), str(repo.resolve())}, key=len, reverse=True)

    def path(self, value: Any) -> str | None:
        if not isinstance(value, str) or not value:
            return None
        for root in self.roots:
            if value == root:
                return "."
            if value.startswith(root + "/"):
                return value[len(root) + 1 :]
        return value

    def qualified(self, value: Any) -> str | None:
        if not isinstance(value, str):
            return None
        head, sep, tail = value.partition("::")
        return f"{self.path(head)}{sep}{tail}"

    def symbol(self, node: dict[str, Any]) -> dict[str, Any]:
        out = {
            "name": node.get("name"),
            "qualified_name": self.qualified(node.get("qualified_name")),
            "kind": node.get("kind"),
            "file": self.path(
                node.get("relative_path") or node.get("file_path") or node.get("file")
            ),
            "line_start": node.get("line_start") or node.get("line"),
            "line_end": node.get("line_end"),
            "risk": node.get("risk_score"),
            "coverage": node.get("coverage"),
            "line_count": node.get("line_count"),
        }
        return {k: v for k, v in out.items() if v is not None}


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


# --- views ------------------------------------------------------------------


@dataclass
class Ctx:
    args: argparse.Namespace
    runner: Runner
    repo: Path
    norm: Normalizer
    engine: CrgCli | None = None
    engine_info: dict[str, Any] = field(default_factory=dict)
    target: Target | None = None

    @property
    def cap(self) -> int:
        return BUDGETS[self.args.budget]

    def need_engine(self) -> CrgCli:
        assert self.engine is not None  # nosec B101 - set by run() for graph views
        return self.engine

    def need_target(self, *, allow_empty: bool = False) -> Target:
        assert self.target is not None  # nosec B101 - set by run() for target views
        if not allow_empty and not (self.target.files or self.target.deleted):
            raise ChangeContextError("empty_target", "no changed files for target")
        return self.target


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


def view_rename_preview(ctx: Ctx) -> dict[str, Any]:
    symbols = ctx.args.symbol or []
    if len(symbols) != 1 or not ctx.args.new_name:
        raise ChangeContextError(
            "bad_target", "rename-preview needs one --symbol and --new-name"
        )
    engine = ctx.need_engine()
    _, query_target = _engine_symbol(ctx.repo, symbols[0])
    probe = engine.query("callers_of", query_target)
    data = probe
    if probe.get("status") == "ok":
        data = engine.rename_preview(query_target, ctx.args.new_name, ctx.args.kind)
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
            "symbol_not_found", data.get("summary") or f"no symbol {symbols[0]}"
        )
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


HANDLERS: dict[str, Callable[[Ctx], dict[str, Any]]] = {
    "ensure": view_ensure,
    "files": view_files,
    "review": view_review,
    "callers": view_callers,
    "tests": view_tests,
    "dead-code": view_dead_code,
    "hotspots": view_hotspots,
    "rename-preview": view_rename_preview,
    "overview": view_overview,
}


# --- CLI --------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="change_context.py", description="Change context for a git target"
    )
    parser.add_argument("view", choices=VIEWS)
    parser.add_argument("--target", choices=TARGETS, default="mr")
    parser.add_argument("--base", help="Explicit base branch for --target mr")
    parser.add_argument("--range", help="A..B or A...B for --target range")
    parser.add_argument(
        "--paths", nargs="+", default=[], help="Target set or path narrowers"
    )
    parser.add_argument("--symbol", nargs="+", help="Symbol, path::symbol, or file")
    parser.add_argument("--new-name", help="New name for rename-preview")
    parser.add_argument("--kind", choices=("Function", "Class"))
    parser.add_argument("--min-lines", type=int, default=80)
    parser.add_argument("--budget", choices=tuple(BUDGETS), default="compact")
    parser.add_argument("--out", type=Path, help="Write the result JSON here")
    parser.add_argument(
        "--install", action="store_true", help="Install the engine (user-approved)"
    )
    parser.add_argument("--repo", type=Path, help="Repository root (default: cwd)")
    return parser


def _repo_root(runner: Runner, candidate: Path | None) -> Path:
    cwd = candidate or Path.cwd()
    res = runner(["git", "rev-parse", "--show-toplevel"], cwd)
    if res.returncode != 0:
        raise ChangeContextError("bad_target", f"not a git work tree: {cwd}")
    return Path(res.stdout.strip())


def _write_out(path: Path, result: dict[str, Any]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    counts = {k: len(v) for k, v in result.items() if isinstance(v, list)}
    return {"out": str(path), "counts": counts}


def run(args: argparse.Namespace, runner: Runner = run_cmd) -> dict[str, Any]:
    repo = _repo_root(runner, args.repo)
    ctx = Ctx(args, runner, repo, Normalizer(repo))
    if args.view in TARGET_VIEWS:
        ctx.target = resolve_target(args, runner, repo)
    if args.view != "files":
        ctx.engine, ctx.engine_info = ensure_engine(runner, repo, install=args.install)
    result = HANDLERS[args.view](ctx)
    return _write_out(args.out, result) if args.out else result


def main(argv: list[str] | None = None, runner: Runner = run_cmd) -> int:
    args = build_parser().parse_args(argv)
    command = f"{COMMAND} {args.view}"
    try:
        result = run(args, runner)
    except ChangeContextError as exc:
        error = {"code": exc.code, "message": exc.message, **exc.extra}
        payload = {"command": command, "ok": False, "result": None, "error": error}
        print(json.dumps(payload))
        return 1
    print(json.dumps({"command": command, "ok": True, "result": result, "error": None}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
