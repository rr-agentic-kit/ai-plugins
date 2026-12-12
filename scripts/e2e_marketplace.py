#!/usr/bin/env python3
"""Per-runtime marketplace e2e: register -> list -> install -> list.

Usage: e2e_marketplace.py {claude|cursor|codex} [--repo PATH]

claude/codex run against a throwaway config dir (CLAUDE_CONFIG_DIR / CODEX_HOME), so
user state is untouched. cursor-agent has no plugin install/list CLI and registers
marketplaces on the *account* (git URL only), so registration runs only when
E2E_CURSOR_MARKETPLACE_URL is set (add -> list -> remove); otherwise the target is
the offline manifest validation + agent-compatibility scan.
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
from typing import Any

from install_claude_local import load_catalog, parse_list_payload, plugin_is_installed

REPO_ROOT = Path(__file__).resolve().parents[1]
EXIT_SKIP = 0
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


def _json_entries(raw: str, *keys: str) -> list[dict[str, Any]]:
    return parse_list_payload(raw, *keys)


def e2e_claude(repo: Path, run: Runner, config_dir: Path) -> None:
    name, plugins = load_catalog(repo)
    env = {"CLAUDE_CONFIG_DIR": str(config_dir)}
    claude = ["claude", "plugin"]
    run([*claude, "marketplace", "add", str(repo), "--scope", "user"], env)
    listed = _json_entries(
        run([*claude, "marketplace", "list", "--json"], env), "marketplaces"
    )
    _require(
        any(e.get("name") == name for e in listed), f"marketplace {name} not listed"
    )
    for plugin in plugins:
        run([*claude, "install", f"{plugin}@{name}", "--scope", "user", "--yes"], env)
    installed = _json_entries(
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


def e2e_cursor(repo: Path, run: Runner, home: Path, url: str | None) -> None:
    del home
    cursor = ["cursor-agent", "plugin", "marketplace"]
    name, _ = load_catalog(repo)
    if not url:
        print(
            "cursor: marketplace registration skipped (account-scoped, git URL only); "
            "set E2E_CURSOR_MARKETPLACE_URL (+ CURSOR_API_KEY) to enable"
        )
        return
    run([*cursor, "add", url], {})
    try:
        _require(name in run([*cursor, "list"], {}), f"marketplace {name} not listed")
    finally:
        run([*cursor, "remove", url], {})
    print(f"cursor: {name} registered and listed via {url}")


def _need(binary: str) -> None:
    if shutil.which(binary) is None:
        raise E2EError(f"{binary} not found on PATH")


def main(argv: list[str] | None = None, run: Runner = run_cmd) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", choices=("claude", "cursor", "codex"))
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
                e2e_cursor(
                    repo, run, home, os.environ.get("E2E_CURSOR_MARKETPLACE_URL")
                )
    except E2EError as exc:
        print(f"e2e {args.runtime}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
