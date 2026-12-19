#!/usr/bin/env python3
"""Discover test stack + conventions from build/runner files (stdout JSON).

Feeds refs/executors/init-discovery.md data fields; judgment (questions /
philosophy / CLAUDE.md patch) stays with the agent.

  python3 skills/s-tester/scripts/discover_stack.py --root .

Stdout: { stack, conventions, coverage_tooling, evidence[] }.
Exit 0 success; 1 I/O/arg error.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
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
    }
)

BUILD_MARKERS = {
    "pom.xml": ("java", "maven"),
    "build.gradle": ("java", "gradle"),
    "build.gradle.kts": ("kotlin", "gradle"),
    "package.json": ("javascript", "npm"),
    "Cargo.toml": ("rust", "cargo"),
    "go.mod": ("go", "go"),
    "pyproject.toml": ("python", "uv/pip"),
    "setup.cfg": ("python", "pip"),
    "requirements.txt": ("python", "pip"),
    "*.csproj": ("csharp", "dotnet"),
}

RUNNER_HINTS = {
    "vitest": "vitest",
    "jest": "jest",
    "pytest": "pytest",
    "junit": "junit",
    "playwright": "playwright",
    "mocha": "mocha",
}


def _fail(msg: str) -> int:
    print(msg, file=sys.stderr)
    return 1


def _should_skip(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


_CONFIG_NAMES = frozenset(
    {
        "package.json",
        "pyproject.toml",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "vitest.config.ts",
        "vitest.config.js",
        "jest.config.js",
        "jest.config.ts",
        "playwright.config.ts",
    }
)
_TEST_DIR_CANDIDATES = ("src/test", "tests", "test", "__tests__", "spec")
_MAX_EVIDENCE = 40


@dataclass
class _Discovery:
    languages: set[str] = field(default_factory=set)
    runners: set[str] = field(default_factory=set)
    build_tools: set[str] = field(default_factory=set)
    evidence: list[str] = field(default_factory=list)
    coverage_tooling: list[str] = field(default_factory=list)


def _scan_build_markers(name: str, rel: str, found: _Discovery) -> None:
    for marker, (lang, tool) in BUILD_MARKERS.items():
        matches = (
            name.endswith(marker[1:]) if marker.startswith("*") else name == marker
        )
        if matches:
            found.languages.add(lang)
            found.build_tools.add(tool)
            found.evidence.append(rel)


def _coverage_hints(lower_text: str) -> list[str]:
    if not (
        "coverage" in lower_text or "jacoco" in lower_text or "istanbul" in lower_text
    ):
        return []
    hints: list[str] = []
    if "jacoco" in lower_text:
        hints.append("jacoco")
    if "istanbul" in lower_text or "vitest" in lower_text or "jest" in lower_text:
        hints.append("istanbul/v8")
    if "pytest-cov" in lower_text or "tool.coverage" in lower_text:
        hints.append("pytest-cov")
    if "sonar" in lower_text:
        hints.append("sonar")
    return hints


def _scan_config(path: Path, found: _Discovery) -> None:
    try:
        lower_text = path.read_text(encoding="utf-8", errors="ignore").lower()
    except OSError:
        lower_text = ""
    for hint, runner in RUNNER_HINTS.items():
        if hint in lower_text or hint in path.name.lower():
            found.runners.add(runner)
    found.coverage_tooling.extend(_coverage_hints(lower_text))


def _naming_heuristic(languages: set[str]) -> str:
    if "java" in languages:
        return "*Test.java / *IT.java"
    if "python" in languages:
        return "test_*.py / *_test.py"
    if "javascript" in languages or "typescript" in languages:
        return "*.test.ts / *.spec.ts"
    if "go" in languages:
        return "*_test.go"
    return ""


def _discover(root: Path) -> _Discovery:
    found = _Discovery()
    for path in root.rglob("*"):
        if not path.is_file() or _should_skip(path):
            continue
        _scan_build_markers(path.name, path.relative_to(root).as_posix(), found)
        if path.name in _CONFIG_NAMES:
            _scan_config(path, found)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repo root")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        return _fail(f"root not a directory: {root}")

    found = _discover(root)
    test_dirs = {c for c in _TEST_DIR_CANDIDATES if (root / c).is_dir()}
    naming = _naming_heuristic(found.languages)

    # typescript from package when js present
    if "javascript" in found.languages and (root / "tsconfig.json").is_file():
        found.languages.add("typescript")
        found.evidence.append("tsconfig.json")

    payload = {
        "stack": {
            "languages": sorted(found.languages),
            "frameworks": [],
            "runners": sorted(found.runners),
            "build_tools": sorted(found.build_tools),
        },
        "conventions": {
            "test_dirs": sorted(test_dirs),
            "naming": naming,
            "patterns": [],
        },
        "coverage_tooling": sorted(set(found.coverage_tooling)),
        "evidence": sorted(set(found.evidence))[:_MAX_EVIDENCE],
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
