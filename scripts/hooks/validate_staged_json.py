#!/usr/bin/env python3
"""Validate staged JSON files (lefthook / check:staged-json task)."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    errors = 0
    for path_str in argv[1:]:
        path = Path(path_str)
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"{path}: {exc}")
            errors += 1
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
