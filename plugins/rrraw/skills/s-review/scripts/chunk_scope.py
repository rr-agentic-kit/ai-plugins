#!/usr/bin/env python3
"""Emit deterministic review chunk_id + path_prefixes JSON (stdout→value).

Implements refs/chunking.md thresholds. Same repo snapshot → same chunks.

Usage (from repo under review, or pass --root):

  python3 skills/s-review/scripts/chunk_scope.py [--root .] [--allowlist path…]

Stdout: JSON object {\"chunks\": [{\"chunk_id\": str, \"path_prefixes\": [str…]}, …]}
Exit 0 on success; 1 on I/O / arg errors (stderr message).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SINGLE_ROOT_SOURCE_FILE_THRESHOLD = 80
MAX_FILES_PER_FLAT_CHUNK = 40
OVERSIZED_SUBDIR_THRESHOLD = 100

COUNTABLE_EXT = frozenset(
    {".java", ".kt", ".kts", ".ts", ".tsx", ".js", ".jsx", ".py", ".go", ".rs", ".cs"}
)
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
    }
)


def _is_countable(path: Path) -> bool:
    if path.suffix not in COUNTABLE_EXT:
        return False
    return not (path.suffix == ".go" and path.name.endswith("_test.go"))


def _iter_countable(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if _is_countable(p):
            out.append(p)
    return out


def _count_under(dir_path: Path) -> int:
    if not dir_path.is_dir():
        return 0
    return len(_iter_countable(dir_path))


def _discover_package_roots(repo: Path) -> list[Path]:
    roots: list[Path] = []
    for pom in repo.rglob("pom.xml"):
        if any(part in SKIP_DIRS for part in pom.parts):
            continue
        roots.append(pom.parent)
    for pkg in repo.rglob("package.json"):
        if any(part in SKIP_DIRS for part in pkg.parts):
            continue
        roots.append(pkg.parent)
    for gomod in repo.rglob("go.mod"):
        if any(part in SKIP_DIRS for part in gomod.parts):
            continue
        roots.append(gomod.parent)
    for cargo in repo.rglob("Cargo.toml"):
        if any(part in SKIP_DIRS for part in cargo.parts):
            continue
        roots.append(cargo.parent)
    # Dedupe, prefer deeper uniqueness, fall back to repo root
    uniq = sorted({r.resolve() for r in roots}, key=lambda p: len(p.parts))
    if not uniq:
        return [repo.resolve()]
    # Drop nested roots that sit under another discovered root
    kept: list[Path] = []
    for r in uniq:
        if any(r != k and r.is_relative_to(k) for k in kept):
            continue
        kept.append(r)
    return kept or [repo.resolve()]


def _primary_tree(root: Path) -> Path:
    candidates = [
        root / "src" / "main" / "java",
        root / "src" / "main" / "kotlin",
        root / "src",
        root / "lib",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    return root


def _rel(repo: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(repo.resolve()))
    except ValueError:
        return str(path)


class _MiscBucket:
    """Accumulates small sibling dirs/files into numbered misc-NN chunks."""

    def __init__(
        self,
        repo: Path,
        tree: Path,
        parent_id: str,
        counter: list[int],
        chunks: list[dict[str, object]],
    ) -> None:
        self._repo = repo
        self._base = parent_id if parent_id else _rel(repo, tree)
        self._counter = counter
        self._chunks = chunks
        self._items: list[Path] = []
        self._count = 0

    def add(self, items: list[Path], count: int) -> None:
        if self._count + count > MAX_FILES_PER_FLAT_CHUNK and self._items:
            self.flush()
        self._items.extend(items)
        self._count += count

    def flush(self) -> None:
        if not self._items:
            return
        self._counter[0] += 1
        nn = f"{self._counter[0]:02d}"
        cid = f"{self._base}/misc-{nn}" if self._base not in {"", "."} else f"misc-{nn}"
        prefixes = [_rel(self._repo, p) for p in self._items]
        self._chunks.append({"chunk_id": cid, "path_prefixes": prefixes})
        self._items = []
        self._count = 0


def _walk_chunks(
    repo: Path, tree: Path, parent_id: str, misc_counter: list[int]
) -> list[dict[str, object]]:
    total = _count_under(tree)
    if total < SINGLE_ROOT_SOURCE_FILE_THRESHOLD:
        cid = parent_id if parent_id else _rel(repo, tree)
        return [{"chunk_id": cid, "path_prefixes": [cid if cid != "." else "."]}]

    children = sorted(
        [p for p in tree.iterdir() if p.is_dir() and p.name not in SKIP_DIRS],
        key=lambda p: p.name,
    )
    chunks: list[dict[str, object]] = []
    misc = _MiscBucket(repo, tree, parent_id, misc_counter, chunks)

    for child in children:
        n_c = _count_under(child)
        if n_c == 0:
            continue
        child_id = _rel(repo, child)
        if n_c >= OVERSIZED_SUBDIR_THRESHOLD:
            misc.flush()
            chunks.extend(_walk_chunks(repo, child, child_id, misc_counter))
        elif n_c >= MAX_FILES_PER_FLAT_CHUNK:
            misc.flush()
            chunks.append({"chunk_id": child_id, "path_prefixes": [child_id]})
        else:
            misc.add([child], n_c)

    # Files directly under tree
    direct = [
        p
        for p in tree.iterdir()
        if p.is_file() and _is_countable(p) and p.name not in SKIP_DIRS
    ]
    if direct:
        misc.add(direct, len(direct))

    misc.flush()
    return chunks


def chunk_repo(repo: Path, allowlist: list[Path] | None = None) -> dict[str, object]:
    repo = repo.resolve()
    roots = _discover_package_roots(repo)
    if allowlist:
        # Narrow roots/prefixes to allowlisted paths when provided
        allow_set = {a.resolve() for a in allowlist}
        filtered_roots = []
        for r in roots:
            if any(
                a == r or a.is_relative_to(r) or r.is_relative_to(a) for a in allow_set
            ):
                filtered_roots.append(r)
        roots = filtered_roots or roots

    all_chunks: list[dict[str, object]] = []
    misc_counter = [0]
    if len(roots) > 1:
        for r in roots:
            tree = _primary_tree(r)
            cid = _rel(repo, r)
            n = _count_under(tree)
            if n == 0:
                continue
            if n < SINGLE_ROOT_SOURCE_FILE_THRESHOLD:
                all_chunks.append({"chunk_id": cid, "path_prefixes": [cid]})
            else:
                all_chunks.extend(_walk_chunks(repo, tree, cid, misc_counter))
    else:
        root = roots[0]
        tree = _primary_tree(root)
        cid = _rel(repo, root) if root != repo else _rel(repo, tree)
        all_chunks.extend(
            _walk_chunks(repo, tree, cid if cid != "." else "", misc_counter)
        )

    if not all_chunks:
        all_chunks = [{"chunk_id": ".", "path_prefixes": ["."]}]

    all_chunks.sort(key=lambda c: str(c["chunk_id"]))
    return {"chunks": all_chunks}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Emit review chunk JSON")
    parser.add_argument("--root", default=".", help="Repo root under review")
    parser.add_argument(
        "allowlist",
        nargs="*",
        help="Optional repo-relative path prefixes to bias discovery",
    )
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f"error: root is not a directory: {root}", file=sys.stderr)
        return 1
    allow = [root / p for p in args.allowlist] if args.allowlist else None
    try:
        payload = chunk_repo(root, allow)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
