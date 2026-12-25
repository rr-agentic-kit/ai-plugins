#!/usr/bin/env python3
"""Open a document for the user before a gate asks them to judge it.

Tries the editor that hosts the session, then the default app of the system.

Usage (from the user-project root; the path is confined to the cwd):

  python3 <plugin_root>/scripts/open_doc.py <file>

Stdout: `opened <absolute path>` or `not-opened <absolute path>`. Exit 0 in both
cases, since the path alone is a valid fallback; exit 2 when the file is missing,
outside the cwd or not a document (.md, .markdown, .txt, .html, .htm).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess  # nosec B404
import sys
from collections.abc import Mapping
from pathlib import Path

_TIMEOUT_SECONDS = 10
# Default apps run some file types (.command, .desktop) instead of showing them.
_DOCUMENT_SUFFIXES = frozenset({".md", ".markdown", ".txt", ".html", ".htm"})


def _safe_cli_path(path: Path) -> Path:
    """Canonicalize the CLI path; accept only documents inside the process cwd."""
    resolved = Path(os.path.realpath(path))
    if not resolved.is_relative_to(os.path.realpath(os.getcwd())):
        raise ValueError(f"path {str(path)!r} is outside the allowed directory")
    if not resolved.is_file():
        raise FileNotFoundError(f"{path} is not a file")
    if resolved.suffix.lower() not in _DOCUMENT_SUFFIXES:
        raise ValueError(f"{str(path)!r} is not a document")
    return resolved


def open_commands(platform: str, env: Mapping[str, str]) -> list[list[str]]:
    """Return the commands to try, in order, without the file argument."""
    commands: list[list[str]] = []
    # VS Code and its forks set VSCODE_* for every process they start.
    in_editor = any(name.startswith("VSCODE_") for name in env)
    bundle_id = env.get("__CFBundleIdentifier")
    if in_editor and platform == "darwin" and bundle_id:
        commands.append(["open", "-b", bundle_id])
    if in_editor:
        commands.append(["code", "--reuse-window"])
    if env.get("SSH_CONNECTION") or env.get("CI"):
        return commands  # a desktop app would open where the user cannot see it
    if platform == "darwin":
        commands.append(["open"])
    elif env.get("DISPLAY") or env.get("WAYLAND_DISPLAY"):
        commands.append(["xdg-open"])
    return commands


def open_document(path: Path, commands: list[list[str]]) -> bool:
    """Run the commands until one succeeds."""
    for command in commands:
        executable = shutil.which(command[0])
        if executable is None:
            continue
        try:
            done = subprocess.run(  # nosec B603
                [executable, *command[1:], str(path)],
                capture_output=True,
                check=False,
                timeout=_TIMEOUT_SECONDS,
            )
        except OSError, subprocess.TimeoutExpired:
            continue
        if done.returncode == 0:
            return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Document to open")
    args = parser.parse_args()
    try:
        path = _safe_cli_path(args.path)
    except (OSError, ValueError) as exc:
        print(f"open_doc error: {exc}", file=sys.stderr)
        return 2
    opened = open_document(path, open_commands(sys.platform, os.environ))
    print(f"{'opened' if opened else 'not-opened'} {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
