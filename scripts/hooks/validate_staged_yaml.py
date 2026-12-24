#!/usr/bin/env python3
"""Validate staged YAML files (lefthook / check:staged-yaml task)."""

from __future__ import annotations

import sys
from pathlib import Path

import yaml
from hook_paths import relative_to_cwd


def main(argv: list[str]) -> int:
    errors = 0
    for path_str in argv[1:]:
        try:
            path = Path(relative_to_cwd(path_str))
            yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, yaml.YAMLError) as exc:
            print(f"{path_str}: {exc}")
            errors += 1
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
