#!/usr/bin/env python3
"""Sync local ai-plugins catalog into Antigravity (~/.gemini/config/) without copying.

Default mode (live-sync):
  1. Adds `<repo>/.agents/plugins.json` to `~/.gemini/config/plugins.json` `inherits`
     (so newly added catalog plugins are also discovered automatically).
  2. Symlinks each selected `plugins/<name>` into `~/.gemini/config/plugins/<name>`
     (so edits and `git pull` stay live in both Antigravity GUI and `agy` CLI).

Pass `--copy` to instead stage clean copies (without `.venv`) via `agy plugin install`.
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
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from e2e_marketplace import stage_plugin_dir  # noqa: E402
from install_claude_local import load_catalog  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GEMINI_CONFIG = Path.home() / ".gemini" / "config"
Runner = Callable[[list[str]], str]


class AgyCommandError(Exception):
    def __init__(self, args: list[str], returncode: int, stderr: str) -> None:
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


def _upsert_inherits_entry(
    data: dict[str, Any], target_str: str, selected: list[str] | None
) -> list[dict[str, Any]]:
    inherits_raw = data.get("inherits")
    inherits: list[dict[str, Any]] = (
        [e for e in inherits_raw if isinstance(e, dict)]
        if isinstance(inherits_raw, list)
        else []
    )
    entry: dict[str, Any] = {"path": target_str}
    if selected is not None:
        entry["include_only"] = list(selected)
    for idx, existing in enumerate(inherits):
        if existing.get("path") == target_str:
            inherits[idx] = entry
            return inherits
    inherits.append(entry)
    return inherits


def ensure_plugins_json_inherits(
    *,
    repo_root: Path,
    gemini_config: Path,
    selected: list[str] | None = None,
) -> Path:
    """Idempotently register `<repo>/.agents/plugins.json` in `plugins.json`."""
    manifest_path = (repo_root / ".agents" / "plugins.json").resolve()
    if not manifest_path.is_file():
        raise FileNotFoundError(f"missing Antigravity catalog: {manifest_path}")

    config_path = gemini_config / "plugins.json"
    config_path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, Any] = {}
    if config_path.is_file():
        loaded = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError(f"not a JSON object: {config_path}")
        data = loaded

    data["inherits"] = _upsert_inherits_entry(data, str(manifest_path), selected)
    config_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return config_path


def _link_single_plugin(repo_root: Path, plugins_root: Path, plugin_name: str) -> bool:
    src = (repo_root / "plugins" / plugin_name).resolve()
    if not src.is_dir():
        print(f"plugin {plugin_name}: missing directory {src}", file=sys.stderr)
        return False
    dst = plugins_root / plugin_name
    if dst.is_symlink():
        if dst.resolve() == src:
            print(f"plugin {plugin_name}: already linked -> {src}")
            return True
        dst.unlink()
    elif dst.exists():
        shutil.rmtree(dst) if dst.is_dir() else dst.unlink()
    dst.symlink_to(src, target_is_directory=True)
    print(f"plugin {plugin_name}: linked -> {src}")
    return True


def link_plugins(
    *,
    repo_root: Path,
    plugin_names: list[str],
    gemini_config: Path,
    subset: bool = False,
) -> list[str]:
    """Wire live-sync via `plugins.json` `inherits` + symlinks (no file copies)."""
    ensure_plugins_json_inherits(
        repo_root=repo_root,
        gemini_config=gemini_config,
        selected=plugin_names if subset else None,
    )
    plugins_root = gemini_config / "plugins"
    plugins_root.mkdir(parents=True, exist_ok=True)
    return [
        name
        for name in plugin_names
        if not _link_single_plugin(repo_root, plugins_root, name)
    ]


def sync_plugins_copy(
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
        help="Install/link only the named catalog plugin (repeatable)",
    )
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Stage and copy plugins via `agy plugin install` instead of symlinks",
    )
    parser.add_argument(
        "--gemini-config",
        type=Path,
        default=DEFAULT_GEMINI_CONFIG,
        help="Antigravity global config dir (default: ~/.gemini/config)",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=REPO_ROOT,
        help="Repository root (default: parent of scripts/)",
    )
    return parser.parse_args(argv)


def _select_plugins(
    requested: list[str] | None, catalog_plugins: list[str]
) -> list[str] | None:
    if not requested:
        return catalog_plugins
    unknown = [p for p in requested if p not in catalog_plugins]
    if unknown:
        print(
            f"install_antigravity_local: unknown plugin(s): {', '.join(unknown)}",
            file=sys.stderr,
        )
        return None
    return requested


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

    selected = _select_plugins(args.plugins, catalog_plugins)
    if selected is None:
        return 1

    try:
        failed = (
            sync_plugins_copy(repo_root=root, plugin_names=selected, run=run)
            if args.copy
            else link_plugins(
                repo_root=root,
                plugin_names=selected,
                gemini_config=args.gemini_config.expanduser().resolve(),
                subset=bool(args.plugins),
            )
        )
    except (AgyCommandError, OSError, ValueError) as exc:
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
