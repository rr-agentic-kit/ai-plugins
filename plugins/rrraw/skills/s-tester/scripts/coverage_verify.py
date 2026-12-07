#!/usr/bin/env python3
"""Verify excluded production paths are absent from coverage reports.

Implements refs/coverage-exclusions.md § Verify step without dumping listings
into agent context.

  python3 skills/s-tester/scripts/coverage_verify.py \\
    --excluded path/a.py,path/b.py --lcov coverage/lcov.info

  python3 skills/s-tester/scripts/coverage_verify.py \\
    --excluded-file excluded.txt --html-dir coverage/html

Stdout: coverage_verify JSON { passed, paths_confirmed[], failures[] }.
Exit 0 always when JSON emitted (passed may be false); 1 on I/O/arg error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SF_RE = re.compile(r"^SF:(.+)$")


def _fail(msg: str) -> int:
    print(msg, file=sys.stderr)
    return 1


def _normalize(p: str) -> str:
    return p.strip().replace("\\", "/")


def _parse_excluded(blob: str, path: Path | None) -> list[str]:
    items: list[str] = []
    if blob:
        items.extend(_normalize(x) for x in blob.split(",") if x.strip())
    if path is not None:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                items.append(_normalize(line))
    return sorted(set(items))


def _files_from_lcov(lcov: Path) -> set[str]:
    found: set[str] = set()
    for line in lcov.read_text(encoding="utf-8", errors="replace").splitlines():
        m = SF_RE.match(line)
        if m:
            found.add(_normalize(m.group(1)))
    return found


def _files_from_html(html_dir: Path) -> set[str]:
    found: set[str] = set()
    for p in html_dir.rglob("*.html"):
        # index / file pages often encode path in filename or title — collect relative stems
        rel = p.relative_to(html_dir).as_posix()
        found.add(rel)
        found.add(p.stem.replace("_", "/"))
    return found


def _path_present(excluded: str, report_files: set[str]) -> bool:
    ex = excluded
    for rf in report_files:
        if (
            rf == ex
            or rf.endswith("/" + ex)
            or ex.endswith("/" + rf)
            or ex in rf
            or rf in ex
        ):
            return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--excluded", default="", help="comma-separated paths")
    parser.add_argument("--excluded-file", type=Path, help="newline-separated paths")
    parser.add_argument("--lcov", type=Path, help="lcov.info path")
    parser.add_argument("--html-dir", type=Path, help="coverage HTML directory")
    args = parser.parse_args()

    try:
        excluded = _parse_excluded(args.excluded, args.excluded_file)
    except OSError as exc:
        return _fail(str(exc))

    if not excluded:
        return _fail("no excluded paths provided")

    report_files: set[str] = set()
    try:
        if args.lcov is not None:
            if not args.lcov.is_file():
                return _fail(f"lcov not found: {args.lcov}")
            report_files |= _files_from_lcov(args.lcov)
        if args.html_dir is not None:
            if not args.html_dir.is_dir():
                return _fail(f"html-dir not found: {args.html_dir}")
            report_files |= _files_from_html(args.html_dir)
    except OSError as exc:
        return _fail(str(exc))

    if args.lcov is None and args.html_dir is None:
        payload = {
            "passed": None,
            "skipped": True,
            "note": "no coverage runner configured",
            "paths_confirmed": [],
            "failures": [],
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0

    confirmed: list[str] = []
    failures: list[dict[str, str]] = []
    for path in excluded:
        if _path_present(path, report_files):
            failures.append(
                {"path": path, "reason": "still present in coverage report"}
            )
        else:
            confirmed.append(path)

    payload = {
        "passed": len(failures) == 0,
        "skipped": False,
        "paths_confirmed": confirmed,
        "failures": failures,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
