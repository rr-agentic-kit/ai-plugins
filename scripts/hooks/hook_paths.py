"""Path guard for hook scripts that receive file paths via argv."""

from __future__ import annotations

import os


def relative_to_cwd(raw: str) -> str:
    """Return ``raw`` resolved relative to cwd; reject escapes and option-like input."""
    if raw.startswith("-"):
        raise ValueError(f"path {raw!r} looks like an option")
    base = os.path.realpath(os.getcwd())
    resolved = os.path.realpath(raw)
    if resolved != base and not resolved.startswith(base + os.sep):
        raise ValueError(f"path {raw!r} is outside the working directory")
    return os.path.relpath(resolved, base)
