#!/usr/bin/env python3
"""Expand s-tester scope to sorted production/test file lists (stdout JSON).

Implements refs/determinism.md § Stable scope ordering steps 2-4 (file sort;
symbol sort is left to phase agents when enumerating within a file).

  python3 skills/s-tester/scripts/expand_scope.py --root . --scope diff
  python3 skills/s-tester/scripts/expand_scope.py --root . --scope paths --paths a.py,b.py

Stdout: { production_files, test_files, all_files } — each lexicographically sorted.
Exit 0 success; 1 I/O/arg/git error.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = frozenset(
    {
        "node_modules",
        "dist",
        "build",
        "coverage",
        ".git",
        "target",
        "__pycache__",
        ".venv",
        "vendor",
        "bin",
        "obj",
        ".ai",
    }
)

COUNTABLE_EXT = frozenset(
    {
        ".java",
        ".kt",
        ".kts",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".py",
        ".go",
        ".rs",
        ".cs",
        ".vue",
    }
)

TEST_MARKERS = (
    "/test/",
    "/tests/",
    "/__tests__/",
    "_test.",
    ".test.",
    ".spec.",
    "Test.java",
    "Tests.java",
    "IT.java",
)


def _fail(msg: str) -> int:
    print(msg, file=sys.stderr)
    return 1


def _run_git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=False,
        capture_output=True,
        text=True,
    )


def _is_countable(rel: str) -> bool:
    p = Path(rel)
    if any(part in SKIP_DIRS for part in p.parts):
        return False
    return p.suffix in COUNTABLE_EXT


def _is_test(rel: str) -> bool:
    norm = rel.replace("\\", "/")
    name = Path(norm).name
    if name.endswith("_test.go") or name.startswith("test_"):
        return True
    return any(m in norm for m in TEST_MARKERS)


def _from_git_names(root: Path, names: list[str]) -> list[str]:
    out: list[str] = []
    for raw in names:
        rel = raw.strip()
        if not rel or rel.endswith("/"):
            continue
        if not _is_countable(rel):
            continue
        full = root / rel
        if full.is_file():
            out.append(rel.replace("\\", "/"))
    return sorted(set(out))


def _expand_diff(root: Path) -> list[str]:
    proc = _run_git(root, "diff", "--name-only", "--diff-filter=ACMR", "HEAD")
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "git diff failed")
    return _from_git_names(root, proc.stdout.splitlines())


def _expand_uncommitted(root: Path) -> list[str]:
    tracked = _run_git(root, "diff", "--name-only", "--diff-filter=ACMR")
    staged = _run_git(root, "diff", "--name-only", "--cached", "--diff-filter=ACMR")
    untracked = _run_git(root, "ls-files", "--others", "--exclude-standard")
    if tracked.returncode or staged.returncode or untracked.returncode:
        raise RuntimeError("git uncommitted listing failed")
    names = (
        tracked.stdout.splitlines()
        + staged.stdout.splitlines()
        + untracked.stdout.splitlines()
    )
    return _from_git_names(root, names)


def _expand_repo(root: Path) -> list[str]:
    out: list[str] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        try:
            rel = p.relative_to(root).as_posix()
        except ValueError:
            continue
        if not _is_countable(rel):
            continue
        out.append(rel)
    return sorted(set(out))


def _split(files: list[str]) -> tuple[list[str], list[str]]:
    production: list[str] = []
    tests: list[str] = []
    for f in files:
        (tests if _is_test(f) else production).append(f)
    return production, tests


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repo root")
    parser.add_argument(
        "--scope",
        required=True,
        choices=["diff", "uncommitted", "repo", "paths"],
    )
    parser.add_argument(
        "--paths",
        default="",
        help="comma-separated paths when --scope paths",
    )
    return parser


def _resolve_scope_files(
    root: Path, scope: str, raw_paths: str
) -> tuple[list[str] | None, str | None]:
    if scope == "diff":
        return _expand_diff(root), None
    if scope == "uncommitted":
        return _expand_uncommitted(root), None
    if scope == "repo":
        return _expand_repo(root), None
    raw = [p.strip() for p in raw_paths.split(",") if p.strip()]
    if not raw:
        return None, "empty --paths for scope paths"
    files = _from_git_names(root, raw)
    missing = [p for p in raw if not (root / p).exists()]
    if missing:
        return None, f"missing paths: {', '.join(missing)}"
    return files, None


def main() -> int:
    args = _build_parser().parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        return _fail(f"root not a directory: {root}")
    try:
        files, err = _resolve_scope_files(root, args.scope, args.paths)
    except RuntimeError as exc:
        return _fail(str(exc))
    if err is not None or files is None:
        return _fail(err or "failed to resolve scope")
    production, tests = _split(files)
    payload = {
        "scope": args.scope,
        "production_files": production,
        "test_files": tests,
        "all_files": sorted(set(production + tests)),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
