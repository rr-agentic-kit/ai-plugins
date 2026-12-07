#!/usr/bin/env bash
# Filter hook path args for Black: keep flags + *.py only; exit 0 if no .py.
# pyproject.toml (and similar) may appear as lint triggers from lefthook globs.
set -euo pipefail
args=()
py=()
for arg in "$@"; do
  if [[ "$arg" == -* ]]; then
    args+=("$arg")
  elif [[ "$arg" == *.py ]]; then
    py+=("$arg")
  fi
done
if [[ -z "${py[*]}" ]]; then
  exit 0
fi
exec uv run black "${args[@]}" "${py[@]}"
