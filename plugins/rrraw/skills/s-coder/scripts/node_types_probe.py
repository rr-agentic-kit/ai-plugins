#!/usr/bin/env python3
"""Deterministic Node types probe for TypeScript process/Buffer misses.

  python3 node_types_probe.py --cwd <pkg-root> [--file <ts-path>] [--tsconfig <path>]

Stdout: JSON envelope. Exit 0 always when probe completes; 2 = usage.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

# A string is matched first, so that "src/**/*" is not read as a comment.
_JSONC_COMMENT_RE = re.compile(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', re.DOTALL)
_JSONC_TRAILING_COMMA_RE = re.compile(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])')
_MAJOR_RE = re.compile(r"\d+")
# From this major version on, TypeScript loads no @types when "types" is omitted.
_EMPTY_TYPES_DEFAULT_MAJOR = 6


@dataclass(frozen=True)
class _Config:
    """The tsconfig fields the probe needs, with `extends` applied."""

    types: list[str] | None = None
    include: list[str] | None = None  # absolute patterns
    unresolved_extends: bool = False


def _load_jsonc(path: Path) -> dict[str, Any] | None:
    """Parse JSON with comments and trailing commas; None if it is not an object."""
    text = _JSONC_COMMENT_RE.sub(
        lambda m: m.group(1) or " ", path.read_text(encoding="utf-8-sig")
    )
    text = _JSONC_TRAILING_COMMA_RE.sub(lambda m: m.group(1) or "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _string_list(value: object) -> list[str] | None:
    if not isinstance(value, list):
        return None
    return [item for item in value if isinstance(item, str)]


def _find_package_root(start: Path) -> Path | None:
    cur = start if start.is_dir() else start.parent
    for candidate in [cur, *cur.parents]:
        if (candidate / "package.json").is_file():
            return candidate
    return None


def _load_package(pkg_root: Path) -> dict[str, Any]:
    pkg: dict[str, Any] = json.loads(
        (pkg_root / "package.json").read_text(encoding="utf-8")
    )
    return pkg


def _has_types_node(pkg: dict[str, Any]) -> bool:
    for key in ("dependencies", "devDependencies", "optionalDependencies"):
        deps = pkg.get(key) or {}
        if isinstance(deps, dict) and "@types/node" in deps:
            return True
    return False


def _resolve_tsconfig(pkg_root: Path, explicit: Path | None) -> Path | None:
    if explicit is not None:
        return explicit if explicit.is_file() else None
    for name in ("tsconfig.json", "tsconfig.app.json", "tsconfig.node.json"):
        path = pkg_root / name
        if path.is_file():
            return path
    return None


def _resolve_extends(spec: str, from_dir: Path) -> Path | None:
    if spec.startswith((".", "/")):
        bases = [from_dir / spec]
    else:
        bases = [d / "node_modules" / spec for d in (from_dir, *from_dir.parents)]
    for base in bases:
        for path in (base, Path(f"{base}.json"), base / "tsconfig.json"):
            if path.is_file():
                return path
    return None


def _merge_bases(
    extends: object, from_dir: Path, root_dir: Path, seen: frozenset[Path]
) -> _Config:
    """Merge the extended configs; a later one wins over an earlier one."""
    merged = _Config()
    specs = [extends] if isinstance(extends, str) else _string_list(extends) or []
    for spec in specs:
        path = _resolve_extends(spec, from_dir)
        base = _load_config(path, root_dir, seen) if path is not None else None
        if base is None:
            merged = replace(merged, unresolved_extends=True)
            continue
        merged = _Config(
            types=base.types if base.types is not None else merged.types,
            include=base.include if base.include is not None else merged.include,
            unresolved_extends=merged.unresolved_extends or base.unresolved_extends,
        )
    return merged


def _load_config(
    path: Path, root_dir: Path, seen: frozenset[Path] = frozenset()
) -> _Config | None:
    """Read a tsconfig with its bases; None if it is invalid or extends itself."""
    path = path.resolve()
    raw = _load_jsonc(path) if path not in seen else None
    if raw is None:
        return None
    base = _merge_bases(raw.get("extends"), path.parent, root_dir, seen | {path})
    options = raw.get("compilerOptions")
    types = _string_list(options.get("types")) if isinstance(options, dict) else None
    include = _string_list(raw.get("include"))
    if include is not None:
        # Patterns are relative to the config that declares them.
        include = [
            os.path.normpath(
                path.parent / pattern.replace("${configDir}", str(root_dir))
            )
            for pattern in include
        ]
    return replace(
        base,
        types=types if types is not None else base.types,
        include=include if include is not None else base.include,
    )


def _major(version: object) -> int | None:
    match = _MAJOR_RE.search(version) if isinstance(version, str) else None
    return int(match.group()) if match else None


def _typescript_major(pkg_root: Path, pkg: dict[str, Any]) -> int | None:
    """Major version of the installed TypeScript, else of the declared range."""
    for directory in (pkg_root, *pkg_root.parents):
        manifest = directory / "node_modules" / "typescript" / "package.json"
        if manifest.is_file():
            return _major((_load_jsonc(manifest) or {}).get("version"))
    for key in ("dependencies", "devDependencies"):
        deps = pkg.get(key)
        if isinstance(deps, dict) and "typescript" in deps:
            return _major(deps["typescript"])
    return None


def _types_includes_node(config: _Config, ts_major: int | None) -> bool | None:
    """Whether Node types are loaded; None if an unresolved base may decide it."""
    if config.types is not None:
        return "node" in config.types or "*" in config.types
    if config.unresolved_extends:
        return None
    # An unknown version counts as a current one.
    return ts_major is not None and ts_major < _EMPTY_TYPES_DEFAULT_MAJOR


def _include_regex(pattern: str) -> re.Pattern[str]:
    """Translate an absolute tsconfig include pattern."""
    segments = Path(pattern).as_posix().split("/")
    if segments[-1] == "**":
        segments.append("*")
    elif not re.search(r"[.*?]", segments[-1]):
        segments += ["**", "*"]  # a plain directory covers its subtree
    regex = ""
    for segment in segments[:-1]:
        regex += "(?:[^/]+/)*" if segment == "**" else f"{_segment_regex(segment)}/"
    return re.compile(regex + _segment_regex(segments[-1]))


def _segment_regex(segment: str) -> str:
    return re.escape(segment).replace(r"\*", "[^/]*").replace(r"\?", "[^/]")


def _file_covered(file_path: Path, config: _Config) -> bool | None:
    """Whether `include` covers the file; None if an unresolved base may decide it."""
    if config.include is None:
        # No include key: tsc takes all files of the project.
        return None if config.unresolved_extends else True
    target = file_path.resolve().as_posix()
    return any(_include_regex(p).fullmatch(target) for p in config.include)


def _result(
    verdict: str,
    next_action: str,
    *,
    has_dep: bool,
    types_node: bool | None = None,
    file_in: bool | None = None,
    pkg_root: Path | None = None,
    tsconfig: Path | None = None,
) -> dict[str, Any]:
    return {
        "verdict": verdict,
        "next_action": next_action,
        "has_types_node_dep": has_dep,
        "types_includes_node": types_node,
        "file_in_include": file_in,
        "package_root": str(pkg_root) if pkg_root is not None else None,
        "tsconfig": str(tsconfig) if tsconfig is not None else None,
    }


def _decide(
    has_dep: bool, types_node: bool | None, file_in: bool | None, unresolved: bool
) -> tuple[str, str]:
    if not has_dep:
        return "missing_dep", "add_types_node_dep"
    if types_node is False:
        return "missing_types", "set_types_node"
    if file_in is False:
        return "file_outside_include", "extend_include_or_node_process_import"
    if unresolved:
        return "unresolved_extends", "check_types_and_include_by_hand"
    return "ready", "none"


def probe(
    cwd: Path,
    file_path: Path | None = None,
    tsconfig_path: Path | None = None,
) -> dict[str, Any]:
    pkg_root = _find_package_root((cwd if cwd.is_dir() else cwd.parent).resolve())
    if pkg_root is None:
        return _result("no_package_json", "resolve_package_root", has_dep=False)

    pkg = _load_package(pkg_root)
    has_dep = _has_types_node(pkg)
    tsconfig = _resolve_tsconfig(pkg_root, tsconfig_path)
    if tsconfig is None:
        return _result(
            "no_tsconfig", "resolve_tsconfig", has_dep=has_dep, pkg_root=pkg_root
        )
    config = _load_config(tsconfig, tsconfig.resolve().parent)
    if config is None:
        return _result(
            "invalid_tsconfig",
            "fix_tsconfig_syntax",
            has_dep=has_dep,
            pkg_root=pkg_root,
            tsconfig=tsconfig,
        )

    types_node = _types_includes_node(config, _typescript_major(pkg_root, pkg))
    file_in = _file_covered(file_path, config) if file_path is not None else None
    unresolved = types_node is None or (file_path is not None and file_in is None)
    verdict, next_action = _decide(has_dep, types_node, file_in, unresolved)
    return _result(
        verdict,
        next_action,
        has_dep=has_dep,
        types_node=types_node,
        file_in=file_in,
        pkg_root=pkg_root,
        tsconfig=tsconfig,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Node types probe for TS process/Buffer misses"
    )
    parser.add_argument(
        "--cwd", type=Path, default=Path.cwd(), help="Package / app root to search"
    )
    parser.add_argument("--file", type=Path, default=None, help="Failing .ts/.tsx path")
    parser.add_argument(
        "--tsconfig", type=Path, default=None, help="Explicit tsconfig path"
    )
    args = parser.parse_args(argv)

    if not args.cwd.exists():
        print(
            json.dumps(
                {
                    "command": "node-types-probe",
                    "ok": False,
                    "result": None,
                    "error": f"cwd does not exist: {args.cwd}",
                }
            )
        )
        return 2

    result = probe(args.cwd, args.file, args.tsconfig)
    print(
        json.dumps(
            {
                "command": "node-types-probe",
                "ok": True,
                "result": result,
                "error": None,
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
