#!/usr/bin/env python3
"""Install or update catalog plugins into Antigravity (~/.gemini/config/plugins/).

Installs clean staged copies via `agy plugin install` so local `.venv` symlinks
never fail copying, and plugins sync automatically across Antigravity GUI
(App / IDE) and Antigravity CLI (`agy`).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess  # nosec B404
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from e2e_marketplace import stage_plugin_dir  # noqa: E402
from install_claude_local import load_catalog  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
Runner = Callable[[list[str]], str]


class AgyCommandError(Exception):
    def __init__(self, args: list[str], returncode: int, stderr: str) -> None:
        self.args = args
        self.returncode = returncode
        self.stderr = stderr
        super().__init__(
            f"agy {' '.join(args)} failed (exit {returncode}): {stderr.strip()}"
        )


def run_agy(args: list[str]) -> str:
    agy = shutil.which("agy")
    if agy is None:
        raise SystemExit("agy not found on PATH (run `mise install` or install agy)")
    result = subprocess.run(  # nosec B603
        [agy, *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise AgyCommandError(args, result.returncode, result.stderr or result.stdout)
    return result.stdout


def installed_plugin_names(run: Runner) -> set[str]:
    raw = run(["plugin", "list", "--json"]).strip()
    if not raw:
        return set()
    data = json.loads(raw)
    if not isinstance(data, list):
        return set()
    return {
        str(entry["name"])
        for entry in data
        if isinstance(entry, dict) and isinstance(entry.get("name"), str)
    }


def sync_plugins(
    *,
    repo_root: Path,
    plugin_names: list[str],
    run: Runner,
) -> list[str]:
    existing = installed_plugin_names(run)
    failed: list[str] = []
    with tempfile.TemporaryDirectory(prefix="agy-install-") as tmp:
        stage_root = Path(tmp)
        for plugin_name in plugin_names:
            src = repo_root / "plugins" / plugin_name
            if not src.is_dir():
                print(f"plugin {plugin_name}: missing directory {src}", file=sys.stderr)
                failed.append(plugin_name)
                continue
            action = "update" if plugin_name in existing else "install"
            print(f"plugin {plugin_name}: {action}")
            staged = stage_plugin_dir(src, stage_root / plugin_name)
            try:
                run(["plugin", "install", str(staged)])
            except AgyCommandError as exc:
                print(f"plugin {plugin_name}: {exc}", file=sys.stderr)
                failed.append(plugin_name)
    return failed


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plugin",
        action="append",
        dest="plugins",
        help="Install/update only the named catalog plugin (repeatable)",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=REPO_ROOT,
        help="Repository root (default: parent of scripts/)",
    )
    return parser.parse_args(argv)


def main(
    argv: list[str] | None = None,
    repo_root: Path | None = None,
    run: Runner = run_agy,
) -> int:
    args = parse_args(argv)
    root = (repo_root or args.repo).resolve()
    try:
        _name, catalog_plugins = load_catalog(root)
    except json.JSONDecodeError as exc:
        print(f"install_antigravity_local: {exc}", file=sys.stderr)
        return 1

    if args.plugins:
        unknown = [p for p in args.plugins if p not in catalog_plugins]
        if unknown:
            print(
                f"install_antigravity_local: unknown plugin(s): {', '.join(unknown)}",
                file=sys.stderr,
            )
            return 1
        selected = args.plugins
    else:
        selected = catalog_plugins

    try:
        failed = sync_plugins(repo_root=root, plugin_names=selected, run=run)
    except (AgyCommandError, json.JSONDecodeError) as exc:
        print(f"install_antigravity_local: {exc}", file=sys.stderr)
        return 1

    if failed:
        print(
            "install_antigravity_local: failed plugins: " + ", ".join(failed),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
