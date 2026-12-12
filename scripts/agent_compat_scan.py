#!/usr/bin/env python3
"""Run cursor/plugins `agent-compatibility` on the repo and enforce a minimum score.

Source: cursor/plugins agent-compatibility (npm CLI pinned via mise).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess  # nosec B404
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MIN_SCORE = 70


def scan(repo: Path) -> dict[str, object]:
    exe = shutil.which("agent-compatibility")
    if exe is None:
        raise SystemExit("agent-compatibility not on PATH (pinned in mise.toml)")
    result = subprocess.run(  # nosec B603
        [exe, "--json", str(repo)],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"agent-compatibility failed: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    if not isinstance(data, dict):
        raise SystemExit("agent-compatibility: unexpected JSON shape")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-score", type=int, default=DEFAULT_MIN_SCORE)
    parser.add_argument("--repo", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    report = scan(args.repo)
    score = report.get("overallScore")
    if not isinstance(score, int | float):
        print("agent-compatibility: missing overallScore", file=sys.stderr)
        return 1
    print(
        f"agent-compatibility: {score}/100 ({report.get('maturity')}), "
        f"min {args.min_score}"
    )
    for rec in report.get("recommendations") or []:
        print(f"  - {rec if isinstance(rec, str) else json.dumps(rec)[:160]}")
    return 0 if score >= args.min_score else 1


if __name__ == "__main__":
    raise SystemExit(main())
