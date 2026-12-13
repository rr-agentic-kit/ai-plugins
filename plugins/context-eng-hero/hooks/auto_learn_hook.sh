#!/bin/sh
# Multi-runtime adapter: Cursor + Claude Code + Antigravity → auto_learn --hook → inject JSON.
# Usage: auto_learn_hook.sh --runtime cursor|claude|antigravity
# Fail-open: missing deps / parse errors → exit 0 silent (or `{}` on antigravity).
set -eu

RUNTIME=
while [ "$#" -gt 0 ]; do
  case "$1" in
    --runtime)
      RUNTIME=${2:-}
      shift
      [ "$#" -gt 0 ] && shift || :
      ;;
    --runtime=*)
      RUNTIME=${1#--runtime=}
      shift
      ;;
    *)
      shift
      ;;
  esac
done

case "$RUNTIME" in
  cursor|claude|antigravity) ;;
  *)
    exit 0
    ;;
esac

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
RESOLVED_ROOT=$(CDPATH= cd -- "$HERE/.." && pwd)
CLI="$RESOLVED_ROOT/scripts/auto_learn.sh"

if [ -n "${CLAUDE_PLUGIN_ROOT:-}" ] && [ -f "$CLAUDE_PLUGIN_ROOT/scripts/auto_learn.sh" ]; then
  CLI="$CLAUDE_PLUGIN_ROOT/scripts/auto_learn.sh"
elif [ -n "${PLUGIN_ROOT:-}" ] && [ -f "$PLUGIN_ROOT/scripts/auto_learn.sh" ]; then
  CLI="$PLUGIN_ROOT/scripts/auto_learn.sh"
fi

if [ ! -x "$CLI" ] && [ -f "$CLI" ]; then
  chmod +x "$CLI" 2>/dev/null || true
fi
if [ ! -f "$CLI" ]; then
  [ "$RUNTIME" = "antigravity" ] && printf '{}\n'
  exit 0
fi

"$CLI" --hook --runtime "$RUNTIME" || {
  [ "$RUNTIME" = "antigravity" ] && printf '{}\n'
  exit 0
}
