#!/usr/bin/env python3
"""Generate/validate Codex manifests derived from the Claude plugin manifests.

Writes `.agents/plugins/marketplace.json` and per-plugin `.codex-plugin/plugin.json`.
`--check` fails when generated files are missing or stale (no writes).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
CODEX_MARKETPLACE_REL = ".agents/plugins/marketplace.json"
CODEX_PLUGIN_REL = ".codex-plugin/plugin.json"
_CLAUDE_PLUGIN_REL = ".claude-plugin/plugin.json"
_COPIED_KEYS = ("name", "version", "description", "license", "author")


def _load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"not a JSON object: {path}")
    return data


def _render(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def build_plugin_manifest(claude: dict[str, Any]) -> dict[str, Any]:
    manifest = {k: claude[k] for k in _COPIED_KEYS if k in claude}
    manifest["skills"] = "./skills/"
    return manifest


def build_marketplace(claude_catalog: dict[str, Any]) -> dict[str, Any]:
    plugins = []
    for entry in claude_catalog["plugins"]:
        source = str(entry["source"])
        plugins.append(
            {
                "name": entry["name"],
                "source": {"source": "local", "path": source},
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Developer Tools",
            }
        )
    return {
        "name": claude_catalog["name"],
        "interface": {"displayName": claude_catalog["name"]},
        "plugins": plugins,
    }


def expected_files(repo_root: Path) -> dict[Path, str]:
    """Map of path -> exact expected content."""
    catalog = _load(repo_root / ".claude-plugin" / "marketplace.json")
    files: dict[Path, str] = {
        repo_root / CODEX_MARKETPLACE_REL: _render(build_marketplace(catalog))
    }
    for entry in catalog["plugins"]:
        plugin_dir = repo_root / str(entry["source"])
        claude = _load(plugin_dir / _CLAUDE_PLUGIN_REL)
        files[plugin_dir / CODEX_PLUGIN_REL] = _render(build_plugin_manifest(claude))
    return files


def stale_files(repo_root: Path) -> list[Path]:
    return [
        path
        for path, content in expected_files(repo_root).items()
        if not path.is_file() or path.read_text(encoding="utf-8") != content
    ]


def main(argv: list[str] | None = None, repo_root: Path = REPO_ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify only; no writes")
    args = parser.parse_args(argv)
    try:
        stale = stale_files(repo_root)
        if args.check:
            for path in stale:
                print(
                    f"codex manifest stale/missing: {path.relative_to(repo_root)}",
                    file=sys.stderr,
                )
            if stale:
                print("run: uv run python scripts/codex_plugins.py", file=sys.stderr)
            return 1 if stale else 0
        expected = expected_files(repo_root)
    except (OSError, KeyError, ValueError) as exc:
        print(f"codex_plugins: {exc}", file=sys.stderr)
        return 1
    for path in stale:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expected[path], encoding="utf-8")
        print(f"wrote {path.relative_to(repo_root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
