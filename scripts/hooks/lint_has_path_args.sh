#!/usr/bin/env bash
# True when "$@" contains a non-flag token (hook-passed file paths).
set -euo pipefail
for arg in "$@"; do
  if [[ "$arg" != -* ]]; then
    exit 0
  fi
done
exit 1