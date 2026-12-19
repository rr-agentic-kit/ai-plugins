#!/usr/bin/env python3
"""Choose pytest argv from hook file lists (lefthook staged/push files).

unit — pre-commit: touched tests only when test-only; else full unit tree.
full — pre-push/CI: always full suite (+ coverage); skip job on doc-only pushes.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from hook_paths import relative_to_cwd

CONFIG_NAMES = frozenset({"pyproject.toml", "uv.lock"})
EXIT_USAGE = 2
UNIT_BASE = ["tests/", "-q", "-n", "auto"]
COV_BASE = [*UNIT_BASE, "--cov"]
FULL_BASE = [*COV_BASE, "--cov-fail-under=80"]
COVERAGE_EXPORT = [*COV_BASE, "--cov-report=xml"]


def _norm(path: str) -> str:
    return path.replace("\\", "/")


def is_test_file(path: str) -> bool:
    p = _norm(path)
    return p.startswith("tests/") and p.endswith(".py")


def is_productive_python(path: str) -> bool:
    p = _norm(path)
    if not p.endswith(".py"):
        return False
    if is_test_file(p):
        return False
    if p.startswith("scripts/"):
        return True
    return p.startswith("plugins/") and "/scripts/" in p


def is_config_touch(path: str) -> bool:
    return Path(path).name in CONFIG_NAMES


def resolve_unit_argv(paths: list[str]) -> list[str]:
    if not paths:
        return list(UNIT_BASE)
    tests = [p for p in paths if is_test_file(p)]
    needs_full = any(is_productive_python(p) or is_config_touch(p) for p in paths)
    if needs_full:
        return list(UNIT_BASE)
    if tests:
        return [*tests, "-q"]
    return list(UNIT_BASE)


def resolve_full_argv(paths: list[str], *, coverage_export: bool = False) -> list[str]:
    del paths  # glob already decided the job runs; always full suite
    if coverage_export:
        return list(COVERAGE_EXPORT)
    return list(FULL_BASE)


def run_pytest(argv: list[str]) -> int:
    return subprocess.call(["uv", "run", "pytest", *argv])


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: pytest_scope.py <unit|full|coverage> [paths...]", file=sys.stderr)
        return EXIT_USAGE
    mode = sys.argv[1]
    try:
        paths = [relative_to_cwd(p) for p in sys.argv[2:] if p]
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return EXIT_USAGE
    if mode == "unit":
        return run_pytest(resolve_unit_argv(paths))
    if mode == "full":
        return run_pytest(resolve_full_argv(paths))
    if mode == "coverage":
        return run_pytest(resolve_full_argv(paths, coverage_export=True))
    print(f"unknown mode: {mode}", file=sys.stderr)
    return EXIT_USAGE


if __name__ == "__main__":
    raise SystemExit(main())
