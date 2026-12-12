#!/bin/sh
# Thin launcher for pm_session_state.py (stdlib only).
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$HERE/pm_session_state.py" "$@"
