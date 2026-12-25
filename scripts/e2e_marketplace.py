#!/usr/bin/env python3
"""Per-runtime marketplace e2e: register -> list -> install -> list.

Usage: e2e_marketplace.py {claude|codex|antigravity} [--repo PATH]

claude/codex/antigravity run against a throwaway home/config dir
(CLAUDE_CONFIG_DIR / CODEX_HOME / HOME), so user state is untouched. Cursor has
no equivalent: cursor-agent has no plugin install/list CLI and its marketplace
commands need an account API key, so the cursor target is offline manifest
validation only (`just e2e-cursor` = validate-cursor).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess  # nosec B404
import sys
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path

from install_claude_local import load_catalog, parse_list_payload, plugin_is_installed

REPO_ROOT = Path(__file__).resolve().parents[1]
Runner = Callable[[list[str], Mapping[str, str]], str]


class E2EError(Exception):
    pass


def run_cmd(argv: list[str], env: Mapping[str, str]) -> str:
    result = subprocess.run(  # nosec B603
        argv,
        check=False,
        capture_output=True,
        text=True,
        env={**os.environ, **env},
    )
    if result.returncode != 0:
        raise E2EError(
            f"{' '.join(argv)} failed (exit {result.returncode}): "
            f"{(result.stderr or result.stdout).strip()}"
        )
    return result.stdout


def _require(cond: bool, msg: str) -> None:
    if not cond:
        raise E2EError(msg)


def e2e_claude(repo: Path, run: Runner, config_dir: Path) -> None:
    name, plugins = load_catalog(repo)
    env = {"CLAUDE_CONFIG_DIR": str(config_dir)}
    claude = ["claude", "plugin"]
    run([*claude, "marketplace", "add", str(repo), "--scope", "user"], env)
    listed = parse_list_payload(
        run([*claude, "marketplace", "list", "--json"], env), "marketplaces"
    )
    _require(
        any(e.get("name") == name for e in listed), f"marketplace {name} not listed"
    )
    for plugin in plugins:
        run([*claude, "install", f"{plugin}@{name}", "--scope", "user", "--yes"], env)
    installed = parse_list_payload(
        run([*claude, "list", "--json"], env), "plugins", "installed"
    )
    missing = [p for p in plugins if not plugin_is_installed(installed, p, name)]
    _require(not missing, f"not installed after install: {', '.join(missing)}")
    print(
        f"claude: {name} registered; "
        f"installed {len(plugins)} plugins: {', '.join(plugins)}"
    )


def e2e_codex(repo: Path, run: Runner, codex_home: Path) -> None:
    name, plugins = load_catalog(repo)
    env = {"CODEX_HOME": str(codex_home)}
    codex = ["codex", "plugin"]
    run([*codex, "marketplace", "add", str(repo)], env)
    _require(
        name in run([*codex, "marketplace", "list"], env),
        f"marketplace {name} not listed",
    )
    for plugin in plugins:
        run([*codex, "add", f"{plugin}@{name}", "--json"], env)
    data = json.loads(run([*codex, "list", "--json"], env))
    installed = {
        e.get("pluginId") for e in data.get("installed", []) if e.get("installed")
    }
    missing = [p for p in plugins if f"{p}@{name}" not in installed]
    _require(not missing, f"not installed after add: {', '.join(missing)}")
    print(
        f"codex: {name} registered; "
        f"installed {len(plugins)} plugins: {', '.join(plugins)}"
    )


_STAGE_IGNORE = shutil.ignore_patterns(
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".git",
    ".ai",
    ".DS_Store",
)


def stage_plugin_dir(src: Path, dst: Path) -> Path:
    """Copy a plugin tree without local dev artifacts (e.g. .venv symlinks)."""
    shutil.copytree(src, dst, ignore=_STAGE_IGNORE, symlinks=True)
    return dst


def _assert_antigravity_installed(
    repo: Path, plugins: list[str], raw_list: str
) -> None:
    data = json.loads(raw_list)
    _require(isinstance(data, list), "agy plugin list --json did not return a list")
    by_name = {
        str(e.get("name")): e for e in data if isinstance(e, dict) and e.get("name")
    }
    missing = [p for p in plugins if p not in by_name]
    _require(not missing, f"not installed after install: {', '.join(missing)}")
    for plugin in plugins:
        entry = by_name[plugin]
        _require(bool(entry.get("enabled")), f"plugin {plugin} installed disabled")
        _require(
            len(entry.get("skills") or []) > 0,
            f"plugin {plugin} installed with 0 skills",
        )
        if (repo / "plugins" / plugin / "hooks.json").is_file():
            _require(
                len(entry.get("hooks") or []) > 0,
                f"plugin {plugin} installed with 0 hooks",
            )


def e2e_antigravity(
    repo: Path,
    run: Runner,
    agy_home: Path,
    *,
    agy_bin: str = "agy",
) -> None:
    name, plugins = load_catalog(repo)
    env = {"HOME": str(agy_home)}
    stage_root = agy_home / "_staged"
    stage_root.mkdir(parents=True, exist_ok=True)
    for plugin in plugins:
        staged = stage_plugin_dir(repo / "plugins" / plugin, stage_root / plugin)
        run([agy_bin, "plugin", "install", str(staged)], env)
    raw = run([agy_bin, "plugin", "list", "--json"], env)
    _assert_antigravity_installed(repo, plugins, raw)
    print(
        f"antigravity: {name} staged; "
        f"installed {len(plugins)} plugins: {', '.join(plugins)}"
    )


def _need(binary: str) -> str:
    resolved = shutil.which(binary)
    if resolved is None:
        raise E2EError(f"{binary} not found on PATH")
    return resolved


def main(argv: list[str] | None = None, run: Runner = run_cmd) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", choices=("claude", "codex", "antigravity"))
    parser.add_argument("--repo", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    repo = args.repo.resolve()
    try:
        with tempfile.TemporaryDirectory(prefix=f"e2e-{args.runtime}-") as tmp:
            home = Path(tmp)
            if args.runtime == "claude":
                _need("claude")
                e2e_claude(repo, run, home)
            elif args.runtime == "codex":
                _need("codex")
                e2e_codex(repo, run, home)
            else:
                agy_bin = _need("agy")
                e2e_antigravity(repo, run, home, agy_bin=agy_bin)
    except E2EError as exc:
        print(f"e2e {args.runtime}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
