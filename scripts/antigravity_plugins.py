#!/usr/bin/env python3
"""Generate/validate Antigravity manifests derived from Claude + Cursor manifests.

Writes `.agents/plugins.json` (workspace/shared discovery manifest for GUI + CLI)
and per-plugin `.antigravity-plugin/plugin.json`.
`--check` fails when generated files are missing or stale (no writes).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess  # nosec B404
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
ANTIGRAVITY_CATALOG_REL = ".agents/plugins.json"
ANTIGRAVITY_PLUGIN_REL = ".antigravity-plugin/plugin.json"
_CLAUDE_PLUGIN_REL = ".claude-plugin/plugin.json"
_CURSOR_PLUGIN_REL = ".cursor-plugin/plugin.json"
_SCHEMA_URL = "https://antigravity.google/schemas/v1/plugin.json"
_REPO_URL = "https://github.com/rr-agentic-kit/ai-plugins"
_LOGO_REL = "assets/logo.svg"
_MULTI_TOOL_WARNING_FILES = frozenset(
    {"AGENTS.md", ".mcp.json", "mcp.json", "hooks/hooks.json"}
)
AgyRunner = Callable[[list[str]], tuple[int, str, str]]

_SUGGESTED_PROMPTS: dict[str, list[str]] = {
    "context-eng-hero": [
        "Audit our skills and AGENTS.md for context engineering issues",
        "Design a new reusable skill with tight progressive disclosure",
        "Review and optimize an existing SKILL.md for reliable triggering",
    ],
    "rrraw": [
        "Run discovery on a new product idea and draft the business case",
        "Turn our frozen discovery docs into a scoped PRD and execution slice",
        "Review my current branch changes for code quality, tests, and git readiness",
    ],
    "jobseeker": [
        "Build or refine my master resume from verified experience facts",
        "Tailor my resume for a target staff or principal role description",
        "Draft an evidence-bound cover letter for a specific job posting",
    ],
    "humanizer": [
        "Rewrite this draft so it reads naturally without AI clichés",
        "Polish this README or announcement into direct human-read prose",
        "Audit this document for AI writing tells and tighten the phrasing",
    ],
    "product-manager": [
        "Run PM discovery to validate a product problem and draft the BRD",
        "Create a PRD and product slice brief from our frozen business case",
        "Challenge our current product spec for market and viability blind spots",
    ],
}


def _load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"not a JSON object: {path}")
    return data


def _render(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _default_display_name(name: str) -> str:
    return " ".join(part.capitalize() for part in name.split("-") if part)


def build_plugin_manifest(
    claude: dict[str, Any],
    cursor: dict[str, Any] | None = None,
    *,
    has_logo: bool = False,
) -> dict[str, Any]:
    cursor = cursor or {}
    name = str(claude["name"])
    manifest: dict[str, Any] = {
        "$schema": _SCHEMA_URL,
        "name": name,
        "displayName": str(cursor.get("displayName") or _default_display_name(name)),
        "version": str(claude["version"]),
        "description": str(claude["description"]),
    }
    if has_logo:
        manifest["logo"] = _LOGO_REL
    prompts = _SUGGESTED_PROMPTS.get(name)
    if prompts:
        manifest["suggestedPrompts"] = list(prompts[:3])
    if "author" in claude:
        manifest["author"] = claude["author"]
    manifest["homepage"] = _REPO_URL
    manifest["repository"] = _REPO_URL
    if "license" in claude:
        manifest["license"] = claude["license"]
    keywords = cursor.get("keywords")
    if isinstance(keywords, list) and keywords:
        manifest["keywords"] = [str(k) for k in keywords]
    return manifest


def build_discovery_manifest(claude_catalog: dict[str, Any]) -> dict[str, Any]:
    """Build `.agents/plugins.json` for Antigravity GUI + CLI discovery."""
    include_only = [str(entry["name"]) for entry in claude_catalog["plugins"]]
    return {
        "entries": [
            {
                "path": "plugins",
                "include_only": include_only,
            }
        ]
    }


def expected_files(repo_root: Path) -> dict[Path, str]:
    """Map of path -> exact expected content."""
    catalog = _load(repo_root / ".claude-plugin" / "marketplace.json")
    files: dict[Path, str] = {
        repo_root / ANTIGRAVITY_CATALOG_REL: _render(build_discovery_manifest(catalog)),
    }
    for entry in catalog["plugins"]:
        plugin_dir = repo_root / str(entry["source"])
        claude = _load(plugin_dir / _CLAUDE_PLUGIN_REL)
        cursor_path = plugin_dir / _CURSOR_PLUGIN_REL
        cursor = _load(cursor_path) if cursor_path.is_file() else None
        has_logo = (plugin_dir / _LOGO_REL).is_file()
        files[plugin_dir / ANTIGRAVITY_PLUGIN_REL] = _render(
            build_plugin_manifest(claude, cursor, has_logo=has_logo)
        )
    return files


def stale_files(repo_root: Path) -> list[Path]:
    return [
        path
        for path, content in expected_files(repo_root).items()
        if not path.is_file() or path.read_text(encoding="utf-8") != content
    ]


def _run_agy(argv: list[str]) -> tuple[int, str, str]:
    agy = shutil.which("agy")
    if agy is None:
        raise OSError("agy not found on PATH")
    proc = subprocess.run(  # nosec B603
        [agy, *argv],
        check=False,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _is_allowed_multi_tool_warning(
    finding: dict[str, Any],
    *,
    plugin_dir: Path,
    manifest: str,
) -> bool:
    if finding.get("severity") != "warning":
        return False
    file_name = str(finding.get("file") or "")
    if file_name == "plugin.json" and manifest != "plugin.json":
        return True
    if file_name == "hooks/hooks.json":
        return (plugin_dir / "hooks.json").is_file()
    return file_name in _MULTI_TOOL_WARNING_FILES


def _finding_error(
    name: str,
    finding: object,
    *,
    plugin_dir: Path,
    manifest: str,
) -> str | None:
    if not isinstance(finding, dict):
        return None
    severity = str(finding.get("severity") or "")
    if severity == "error" or (
        severity == "warning"
        and not _is_allowed_multi_tool_warning(
            finding, plugin_dir=plugin_dir, manifest=manifest
        )
    ):
        file_name = finding.get("file") or "."
        message = finding.get("message") or ""
        return f"{name}: [{severity}] {file_name}: {message}"
    return None


def _validate_single_plugin(
    name: str,
    plugin_dir: Path,
    *,
    run: AgyRunner,
) -> list[str]:
    rc, stdout, stderr = run(["plugin", "validate", "--json", str(plugin_dir)])
    if not stdout.strip():
        return [
            f"{name}: agy plugin validate produced no JSON "
            f"(exit {rc}): {stderr.strip()}"
        ]
    try:
        report = json.loads(stdout)
    except json.JSONDecodeError as exc:
        return [f"{name}: invalid JSON from agy plugin validate: {exc}"]

    manifest = str(report.get("manifest") or "")
    errors = [
        err
        for finding in (report.get("findings") or [])
        if (
            err := _finding_error(
                name, finding, plugin_dir=plugin_dir, manifest=manifest
            )
        )
        is not None
    ]
    if rc != 0 and not errors:
        errors.append(f"{name}: agy plugin validate exited {rc}: {stderr.strip()}")
    return errors


def validate_plugins_with_agy(
    repo_root: Path,
    *,
    run: AgyRunner = _run_agy,
) -> list[str]:
    """Run `agy plugin validate --json` per plugin; reject errors/extra warnings."""
    catalog = _load(repo_root / ".claude-plugin" / "marketplace.json")
    errors: list[str] = []
    for entry in catalog["plugins"]:
        name = str(entry["name"])
        plugin_dir = repo_root / str(entry["source"])
        errors.extend(_validate_single_plugin(name, plugin_dir, run=run))
    return errors


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify only; no writes")
    parser.add_argument(
        "--validate-cli",
        action="store_true",
        help="also run `agy plugin validate --json` on every catalog plugin",
    )
    return parser


def _sync_manifests(repo_root: Path, *, check: bool) -> int:
    stale = stale_files(repo_root)
    if check:
        for path in stale:
            print(
                f"antigravity manifest stale/missing: {path.relative_to(repo_root)}",
                file=sys.stderr,
            )
        if stale:
            print("run: uv run python scripts/antigravity_plugins.py", file=sys.stderr)
            return 1
        return 0
    expected = expected_files(repo_root)
    for path in stale:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expected[path], encoding="utf-8")
        print(f"wrote {path.relative_to(repo_root)}")
    return 0


def _run_cli_validation(repo_root: Path, run: AgyRunner) -> int:
    cli_errors = validate_plugins_with_agy(repo_root, run=run)
    for err in cli_errors:
        print(f"antigravity validate: {err}", file=sys.stderr)
    if cli_errors:
        return 1
    print("All Antigravity plugin manifests validated successfully.")
    return 0


def main(
    argv: list[str] | None = None,
    repo_root: Path = REPO_ROOT,
    run: AgyRunner = _run_agy,
) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if _sync_manifests(repo_root, check=args.check) != 0:
            return 1
        if args.validate_cli:
            return _run_cli_validation(repo_root, run)
    except (OSError, KeyError, ValueError) as exc:
        print(f"antigravity_plugins: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
