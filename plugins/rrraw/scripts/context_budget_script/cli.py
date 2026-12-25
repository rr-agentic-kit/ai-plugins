"""argparse CLI for context_budget --file / --plan-dir / --pack / --hook.

Exit 1 says one thing: measured, and over the hard threshold. What could not be
measured ends with exit 2, a message on stderr and nothing on stdout. ``--file``
with a file that is not markdown measures nothing and prints an empty list.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from .constants import tier_for
from .pack import PackError, measure_pack
from .tokenize import TokenizerError, count_tokens
from .walk import OnError, collect_plan_and_linked

_EXIT_HARD = 1
_EXIT_NOT_MEASURED = 2
_EXIT_MISSING_RUNTIME = 127


def require_python() -> None:
    if sys.version_info < (3, 14):  # noqa: UP036
        print(
            "context_budget: need CPython 3.14+ with tiktoken "
            "(uv sync --all-groups from monorepo root)",
            file=sys.stderr,
        )
        raise SystemExit(_EXIT_MISSING_RUNTIME)


def _report_file(path: Path) -> dict[str, Any] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"context_budget: cannot read {path}: {exc}", file=sys.stderr)
        return None
    tokens = count_tokens(text)
    return {
        "path": str(path.resolve()),
        "tokens": tokens,
        "tier": tier_for(tokens),
    }


def measure_file(path: Path) -> list[dict[str, Any]] | None:
    """In-process file measure. None = not a file / unreadable (CLI exit 2)."""
    if not path.is_file():
        return None
    if path.suffix.lower() != ".md":
        return []
    report = _report_file(path)
    if report is None:
        return None
    return [report]


def _plan_dir_reports(
    plan_dir: Path, on_error: OnError | None = None
) -> list[dict[str, Any] | None]:
    """One entry per markdown file; None = it cannot be read."""
    paths = collect_plan_and_linked(plan_dir, on_error)
    return [_report_file(path) for path in paths if path.suffix.lower() == ".md"]


def measure_plan_dir(plan_dir: Path) -> list[dict[str, Any]] | None:
    """In-process plan-dir measure, without what cannot be read.

    None = not a directory.
    """
    if not plan_dir.is_dir():
        return None
    return [report for report in _plan_dir_reports(plan_dir) if report is not None]


def _print_json(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, indent=2) + "\n")


def _exit_code(tiers: Iterable[str]) -> int:
    return _EXIT_HARD if "hard" in tiers else 0


def _emit(reports: list[dict[str, Any]]) -> int:
    _print_json({"files": reports})
    return _exit_code(report["tier"] for report in reports)


def run_file(path: Path) -> int:
    if not path.is_file():
        print(f"context_budget: not a file: {path}", file=sys.stderr)
        return _EXIT_NOT_MEASURED
    reports = measure_file(path)
    if reports is None:
        return _EXIT_NOT_MEASURED
    return _emit(reports)


def _raise(error: OSError) -> None:
    raise error


def run_plan_dir(plan_dir: Path) -> int:
    if not plan_dir.is_dir():
        print(f"context_budget: not a directory: {plan_dir}", file=sys.stderr)
        return _EXIT_NOT_MEASURED
    reports = _plan_dir_reports(plan_dir, _raise)
    measured = [report for report in reports if report is not None]
    if len(measured) < len(reports):
        return _EXIT_NOT_MEASURED
    return _emit(measured)


def run_pack(items: Sequence[str]) -> int:
    """Measure files and sections as one pack."""
    try:
        pack = measure_pack(items)
    except PackError as exc:
        for line in str(exc).splitlines():
            print(f"context_budget: {line}", file=sys.stderr)
        return _EXIT_NOT_MEASURED
    _print_json(pack)
    return _exit_code([pack["tier"]])


def run_hook_mode(runtime: str) -> int:
    """Read host JSON from stdin; print inject JSON or stay silent. Always exit 0."""
    from .hook import run_hook, silent_output

    try:
        with contextlib.redirect_stderr(io.StringIO()):
            out = run_hook(runtime=runtime, stdin_text=sys.stdin.read())
    except Exception:
        out = silent_output(runtime)
    if out:
        sys.stdout.write(out)
        if not out.endswith("\n"):
            sys.stdout.write("\n")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="context_budget",
        description="tiktoken token tiers for rr-requirements plan docs",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--file",
        type=Path,
        metavar="PATH",
        help="Measure a single markdown path",
    )
    group.add_argument(
        "--plan-dir",
        type=Path,
        metavar="DIR",
        help="Audit the requirements/ and solution/ markdown of a track, plus "
        "linked docs. DIR is the track or one of its areas",
    )
    group.add_argument(
        "--hook",
        action="store_true",
        help="Dual-runtime hook adapter (stdin = host JSON)",
    )
    group.add_argument(
        "--pack",
        nargs="+",
        metavar="ITEM",
        help="Measure files and sections together. ITEM is a path, or path#anchor "
        "for one markdown section",
    )
    parser.add_argument(
        "--runtime",
        choices=("cursor", "claude", "antigravity"),
        help="Required with --hook: emit cursor, claude, or antigravity inject shape",
    )
    return parser


def _measure(args: argparse.Namespace) -> int:
    if args.pack is not None:
        return run_pack(args.pack)
    if args.file is not None:
        return run_file(args.file.resolve())
    return run_plan_dir(args.plan_dir.resolve())


def main(argv: list[str] | None = None) -> int:
    require_python()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.hook:
        if args.runtime is None:
            parser.error("--hook requires --runtime cursor|claude|antigravity")
        return run_hook_mode(args.runtime)
    try:
        return _measure(args)
    except (OSError, TokenizerError) as exc:
        print(f"context_budget: {exc}", file=sys.stderr)
        return _EXIT_NOT_MEASURED
