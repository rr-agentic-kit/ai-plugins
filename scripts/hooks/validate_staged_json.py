#!/usr/bin/env python3
"""Validate staged JSON files (lefthook / check:staged-json task)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from hook_paths import relative_to_cwd


def main(argv: list[str]) -> int:
    errors = 0
    for path_str in argv[1:]:
        try:
            path = Path(relative_to_cwd(path_str))
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"{path_str}: {exc}")
            errors += 1
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
