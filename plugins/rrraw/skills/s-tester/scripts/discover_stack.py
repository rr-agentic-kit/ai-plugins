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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repo root")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        return _fail(f"root not a directory: {root}")

    languages: set[str] = set()
    frameworks: set[str] = set()
    runners: set[str] = set()
    build_tools: set[str] = set()
    evidence: list[str] = []
    test_dirs: set[str] = set()
    coverage_tooling: list[str] = []

    for path in root.rglob("*"):
        if not path.is_file() or _should_skip(path):
            continue
        name = path.name
        rel = path.relative_to(root).as_posix()
        for marker, (lang, tool) in BUILD_MARKERS.items():
            if marker.startswith("*"):
                if name.endswith(marker[1:]):
                    languages.add(lang)
                    build_tools.add(tool)
                    evidence.append(rel)
            elif name == marker:
                languages.add(lang)
                build_tools.add(tool)
                evidence.append(rel)

        lower_text = ""
        if name in {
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
        }:
            try:
                lower_text = path.read_text(encoding="utf-8", errors="ignore").lower()
            except OSError:
                lower_text = ""
            for hint, runner in RUNNER_HINTS.items():
                if hint in lower_text or hint in name.lower():
                    runners.add(runner)
            if (
                "coverage" in lower_text
                or "jacoco" in lower_text
                or "istanbul" in lower_text
            ):
                if "jacoco" in lower_text:
                    coverage_tooling.append("jacoco")
                if (
                    "istanbul" in lower_text
                    or "vitest" in lower_text
                    or "jest" in lower_text
                ):
                    coverage_tooling.append("istanbul/v8")
                if "pytest-cov" in lower_text or "tool.coverage" in lower_text:
                    coverage_tooling.append("pytest-cov")
                if "sonar" in lower_text:
                    coverage_tooling.append("sonar")

    for candidate in ("src/test", "tests", "test", "__tests__", "spec"):
        if (root / candidate).is_dir():
            test_dirs.add(candidate)

    # naming heuristic
    naming = ""
    if "java" in languages:
        naming = "*Test.java / *IT.java"
    elif "python" in languages:
        naming = "test_*.py / *_test.py"
    elif "javascript" in languages or "typescript" in languages:
        naming = "*.test.ts / *.spec.ts"
    elif "go" in languages:
        naming = "*_test.go"

    # typescript from package when js present
    if "javascript" in languages:
        # check for tsconfig
        if (root / "tsconfig.json").is_file():
            languages.add("typescript")
            evidence.append("tsconfig.json")

    payload = {
        "stack": {
            "languages": sorted(languages),
            "frameworks": sorted(frameworks),
            "runners": sorted(runners),
            "build_tools": sorted(build_tools),
        },
        "conventions": {
            "test_dirs": sorted(test_dirs),
            "naming": naming,
            "patterns": [],
        },
        "coverage_tooling": sorted(set(coverage_tooling)),
        "evidence": sorted(set(evidence))[:40],
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
