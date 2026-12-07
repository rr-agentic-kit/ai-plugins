#!/usr/bin/env python3
"""Validate Cursor marketplace/plugin manifests.

Mirrors cursor/plugins validate-plugins.mjs.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft7Validator

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = Path(__file__).resolve().parent / "schemas" / "cursor"

CURSOR_MARKETPLACE = REPO_ROOT / ".cursor-plugin" / "marketplace.json"
CLAUDE_MARKETPLACE = REPO_ROOT / ".claude-plugin" / "marketplace.json"

_MANIFEST_VERSION_PATHS = (
    ".cursor-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    "plugin.json",
)

_REF_SKILL_BASENAME = "skill.md"


def _load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _validator(schema_name: str) -> Draft7Validator:
    schema = _load_json(SCHEMA_DIR / schema_name)
    return Draft7Validator(schema)


def _format_errors(validator: Draft7Validator, instance: object) -> list[str]:
    lines: list[str] = []
    for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.path)):
        path = "/" + "/".join(str(p) for p in err.path)
        if err.validator == "additionalProperties":
            extra = err.validator_value
            prop = err.message.split("'")[1] if "'" in err.message else err.message
            if isinstance(extra, (list, tuple)) and prop in extra:
                detail = f'additional property "{prop}" is not allowed'
            else:
                detail = err.message
        else:
            detail = err.message
        lines.append(f"{path or '/'}: {detail}")
    return lines


def _forbidden_ref_skill_paths(repo_root: Path) -> list[str]:
    plugins = repo_root / "plugins"
    if not plugins.is_dir():
        return []
    offenders: list[str] = []
    for skill_md in plugins.glob("*/skills/**/SKILL.md"):
        skill_dir = skill_md.parent
        for ref_name in ("refs", "references"):
            ref_root = skill_dir / ref_name
            if not ref_root.is_dir():
                continue
            for path in ref_root.rglob("*"):
                if path.is_file() and path.name.lower() == _REF_SKILL_BASENAME:
                    offenders.append(path.relative_to(repo_root).as_posix())
    return sorted(offenders)


def validate(repo_root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []
    marketplace_v = _validator("marketplace.schema.json")
    plugin_v = _validator("plugin.schema.json")

    if not CURSOR_MARKETPLACE.is_file():
        errors.append(".cursor-plugin/marketplace.json not found")
        return errors

    marketplace = _load_json(CURSOR_MARKETPLACE)
    if not marketplace_v.is_valid(marketplace):
        errors.append("marketplace.json schema validation failed:")
        errors.extend(
            f"  {line}" for line in _format_errors(marketplace_v, marketplace)
        )

    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list):
        errors.append("marketplace.json: plugins must be an array")
        plugins = []

    for entry in plugins:
        if not isinstance(entry, dict):
            errors.append("marketplace plugin entry must be an object")
            continue
        name = entry.get("name", "<unknown>")
        source = entry.get("source")
        if not isinstance(source, str) or not source.strip():
            errors.append(f'Plugin "{name}": missing source')
            continue
        plugin_dir = (repo_root / source).resolve()
        try:
            plugin_dir.relative_to(repo_root.resolve())
        except ValueError:
            errors.append(f'Plugin "{name}": source escapes repo: {source}')
            continue
        if not plugin_dir.is_dir():
            errors.append(
                f'Plugin "{name}": source directory "{source}" does not exist'
            )
            continue
        plugin_json_path = plugin_dir / ".cursor-plugin" / "plugin.json"
        if not plugin_json_path.is_file():
            errors.append(
                f'Plugin "{name}": missing .cursor-plugin/plugin.json in "{source}"'
            )
            continue
        plugin_json = _load_json(plugin_json_path)
        if not plugin_v.is_valid(plugin_json):
            rel = plugin_json_path.relative_to(repo_root).as_posix()
            errors.append(
                f'Plugin "{name}": plugin.json schema validation failed ({rel}):'
            )
            errors.extend(f"  {line}" for line in _format_errors(plugin_v, plugin_json))
        plugin_name = plugin_json.get("name") if isinstance(plugin_json, dict) else None
        if isinstance(plugin_name, str) and plugin_name != name:
            errors.append(
                f'Plugin "{name}": marketplace name does not match '
                f'plugin.json name "{plugin_name}"'
            )

    claude_marketplace: dict = {}
    if CLAUDE_MARKETPLACE.is_file():
        loaded = _load_json(CLAUDE_MARKETPLACE)
        if isinstance(loaded, dict):
            claude_marketplace = loaded

    claude_plugins = claude_marketplace.get("plugins", [])
    if not isinstance(claude_plugins, list):
        claude_plugins = []

    sources: dict[Path, str] = {}
    for entry in [*plugins, *claude_plugins]:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name")
        source = entry.get("source")
        if isinstance(name, str) and isinstance(source, str):
            sources[(repo_root / source).resolve()] = name

    for entry in claude_plugins:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name", "<unknown>")
        source = entry.get("source")
        if not isinstance(source, str):
            continue
        plugin_json_path = (repo_root / source) / ".claude-plugin" / "plugin.json"
        if not plugin_json_path.is_file():
            errors.append(
                f'Plugin "{name}": missing .claude-plugin/plugin.json in "{source}"'
            )
            continue
        plugin_json = _load_json(plugin_json_path)
        if (
            isinstance(plugin_json, dict)
            and isinstance(plugin_json.get("name"), str)
            and plugin_json["name"] != name
        ):
            errors.append(
                f'Plugin "{name}": Claude marketplace name does not match '
                f'.claude-plugin/plugin.json name "{plugin_json["name"]}"'
            )

    for plugin_dir, name in sources.items():
        versions: list[tuple[str, str]] = []
        for rel in _MANIFEST_VERSION_PATHS:
            path = plugin_dir / rel
            if not path.is_file():
                continue
            data = _load_json(path)
            if isinstance(data, dict) and isinstance(data.get("version"), str):
                versions.append(
                    (path.relative_to(repo_root).as_posix(), data["version"])
                )
        unique = {v for _, v in versions}
        if len(unique) > 1:
            errors.append(f'Plugin "{name}": manifest versions differ:')
            for rel_path, version in versions:
                errors.append(f"  {rel_path}: {version}")

    offenders = _forbidden_ref_skill_paths(repo_root)
    if offenders:
        errors.append(
            "forbidden refs/**/skill.md under plugin skills "
            f"(Claude nested-skill collision): {', '.join(offenders)}"
        )

    return errors


def main() -> int:
    errors = validate()
    if errors:
        for line in errors:
            print(line, file=sys.stderr)
        print(f"\nValidation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1
    print("All Cursor plugin manifests validated successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
