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
import shlex
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from change_context_core import (
    _TEST_PATH as _TEST_PATH,
)
from change_context_core import (
    BUDGETS as BUDGETS,
)
from change_context_core import (
    CRG_BIN_ENV as CRG_BIN_ENV,
)
from change_context_core import (
    CRG_NAME as CRG_NAME,
)
from change_context_core import (
    CRG_SPEC as CRG_SPEC,
)
from change_context_core import (
    EXIT_LOCKED as EXIT_LOCKED,
)
from change_context_core import (
    HOTSPOT_DIRS as HOTSPOT_DIRS,
)
from change_context_core import (
    HOTSPOT_KINDS as HOTSPOT_KINDS,
)
from change_context_core import (
    MAX_MAJOR as MAX_MAJOR,
)
from change_context_core import (
    MIN_VERSION as MIN_VERSION,
)
from change_context_core import (
    RR_CI_PROJECT as RR_CI_PROJECT,
)
from change_context_core import (
    SCAN_LIMIT as SCAN_LIMIT,
)
from change_context_core import (
    SKILLS_DIR as SKILLS_DIR,
)
from change_context_core import (
    TAIL_CHARS as TAIL_CHARS,
)
from change_context_core import (
    TESTS_MAX_FILES as TESTS_MAX_FILES,
)
from change_context_core import (
    ChangeContextError as ChangeContextError,
)
from change_context_core import (
    Runner as Runner,
)
from change_context_core import (
    _parse_json as _parse_json,
)
from change_context_core import (
    _tail as _tail,
)
from change_context_core import (
    is_test_path as is_test_path,
)
from change_context_core import (
    run_cmd as run_cmd,
)
from change_context_engine import _VERSION as _VERSION
from change_context_engine import CrgCli as CrgCli
from change_context_engine import _install_crg_binary as _install_crg_binary
from change_context_engine import _parse_version as _parse_version
from change_context_engine import install_command as install_command
from change_context_target import Target as Target
from change_context_target import _git as _git
from change_context_target import _name_status as _name_status
from change_context_target import _narrow as _narrow
from change_context_target import _resolve_mr_base as _resolve_mr_base
from change_context_target import _resolve_mr_target as _resolve_mr_target
from change_context_target import _resolve_paths_target as _resolve_paths_target
from change_context_target import _resolve_range as _resolve_range
from change_context_target import resolve_target as resolve_target
from change_context_views import (
    _caller_entry as _caller_entry,
)
from change_context_views import (
    _check_rename_status as _check_rename_status,
)
from change_context_views import (
    _engine_symbol as _engine_symbol,
)
from change_context_views import (
    _hotspot_filters as _hotspot_filters,
)
from change_context_views import (
    _scope_filter as _scope_filter,
)
from change_context_views import (
    _symbols as _symbols,
)
from change_context_views import (
    view_callers as view_callers,
)
from change_context_views import (
    view_dead_code as view_dead_code,
)
from change_context_views import (
    view_ensure as view_ensure,
)
from change_context_views import (
    view_files as view_files,
)
from change_context_views import (
    view_hotspots as view_hotspots,
)
from change_context_views import (
    view_overview as view_overview,
)
from change_context_views import (
    view_rename_preview as view_rename_preview,
)
from change_context_views import (
    view_review as view_review,
)
from change_context_views import (
    view_tests as view_tests,
)

COMMAND = "change-context"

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


# --- target resolution (git; no graph) -------------------------------------


def find_binary() -> str | None:
    override = os.environ.get(CRG_BIN_ENV)
    if override:
        return override if Path(override).exists() else None
    found = shutil.which(CRG_NAME)
    if found:
        return found
    local = Path.home() / ".local" / "bin" / CRG_NAME
    return str(local) if local.exists() else None


def ensure_engine(
    runner: Runner, repo: Path, *, install: bool
) -> tuple[CrgCli, dict[str, Any]]:
    binary = find_binary()
    installed_now = False
    if binary is None:
        if not install:
            cmd = install_command()
            raise ChangeContextError(
                "crg_missing",
                f"{CRG_NAME} is not installed; ask the user, then rerun with --install",
                install_command=shlex.join(cmd) if cmd else None,
            )
        binary = _install_crg_binary(runner, repo, find_binary_fn=find_binary)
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
