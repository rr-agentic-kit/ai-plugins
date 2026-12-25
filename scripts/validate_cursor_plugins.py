#!/usr/bin/env python3
"""Validate Cursor marketplace/plugin manifests.

Mirrors cursor/plugins validate-plugins.mjs.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft7Validator

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = Path(__file__).resolve().parent / "schemas" / "cursor"

_CURSOR_PLUGIN_JSON = ".cursor-plugin/plugin.json"
_CLAUDE_PLUGIN_JSON = ".claude-plugin/plugin.json"
_ROOT_PLUGIN_JSON = "plugin.json"
_MARKETPLACE_JSON = "marketplace.json"

_MANIFEST_VERSION_PATHS = (
    _CURSOR_PLUGIN_JSON,
    _CLAUDE_PLUGIN_JSON,
    _ROOT_PLUGIN_JSON,
)

_REF_SKILL_BASENAME = "skill.md"
_REF_DIR_NAMES = ("refs", "references")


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


def _skill_ref_offenders(skill_dir: Path, repo_root: Path) -> list[str]:
    offenders: list[str] = []
    for ref_name in _REF_DIR_NAMES:
        ref_root = skill_dir / ref_name
        if not ref_root.is_dir():
            continue
        for path in ref_root.rglob("*"):
            if path.is_file() and path.name.lower() == _REF_SKILL_BASENAME:
                offenders.append(path.relative_to(repo_root).as_posix())
    return offenders


def _forbidden_ref_skill_paths(repo_root: Path) -> list[str]:
    plugins = repo_root / "plugins"
    if not plugins.is_dir():
        return []
    offenders: list[str] = []
    for skill_md in plugins.glob("*/skills/**/SKILL.md"):
        offenders.extend(_skill_ref_offenders(skill_md.parent, repo_root))
    return sorted(offenders)


def _schema_error_block(
    header: str, validator: Draft7Validator, instance: object
) -> list[str]:
    return [header, *(f"  {line}" for line in _format_errors(validator, instance))]


def _as_plugin_list(value: object) -> list[Any]:
    return value if isinstance(value, list) else []


def _resolve_plugin_dir(
    repo_root: Path, name: object, source: object
) -> tuple[Path | None, str]:
    """Return (plugin_dir, error); plugin_dir is None when the source is bad."""
    if not isinstance(source, str) or not source.strip():
        return None, f'Plugin "{name}": missing source'
    plugin_dir = (repo_root / source).resolve()
    try:
        plugin_dir.relative_to(repo_root.resolve())
    except ValueError:
        return None, f'Plugin "{name}": source escapes repo: {source}'
    if not plugin_dir.is_dir():
        return None, f'Plugin "{name}": source directory "{source}" does not exist'
    return plugin_dir, ""


def _check_plugin_manifest(
    repo_root: Path,
    name: object,
    plugin_json_path: Path,
    plugin_v: Draft7Validator,
) -> list[str]:
    errors: list[str] = []
    plugin_json = _load_json(plugin_json_path)
    if not plugin_v.is_valid(plugin_json):
        rel = plugin_json_path.relative_to(repo_root).as_posix()
        errors.extend(
            _schema_error_block(
                f'Plugin "{name}": plugin.json schema validation failed ({rel}):',
                plugin_v,
                plugin_json,
            )
        )
    plugin_name = plugin_json.get("name") if isinstance(plugin_json, dict) else None
    if isinstance(plugin_name, str) and plugin_name != name:
        errors.append(
            f'Plugin "{name}": marketplace name does not match '
            f'plugin.json name "{plugin_name}"'
        )
    return errors


def _validate_cursor_plugin_entry(
    *,
    repo_root: Path,
    entry: object,
    plugin_v: Draft7Validator,
) -> list[str]:
    if not isinstance(entry, dict):
        return ["marketplace plugin entry must be an object"]
    name = entry.get("name", "<unknown>")
    source = entry.get("source")
    plugin_dir, source_error = _resolve_plugin_dir(repo_root, name, source)
    if plugin_dir is None:
        return [source_error]
    plugin_json_path = plugin_dir / _CURSOR_PLUGIN_JSON
    if not plugin_json_path.is_file():
        return [f'Plugin "{name}": missing {_CURSOR_PLUGIN_JSON} in "{source}"']
    return _check_plugin_manifest(repo_root, name, plugin_json_path, plugin_v)


def _collect_sources(repo_root: Path, *plugin_lists: list[Any]) -> dict[Path, str]:
    sources: dict[Path, str] = {}
    for plugins in plugin_lists:
        for entry in plugins:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            source = entry.get("source")
            if isinstance(name, str) and isinstance(source, str):
                sources[(repo_root / source).resolve()] = name
    return sources


def _validate_claude_name_parity(
    repo_root: Path, claude_plugins: list[Any]
) -> list[str]:
    errors: list[str] = []
    for entry in claude_plugins:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name", "<unknown>")
        source = entry.get("source")
        if not isinstance(source, str):
            continue
        plugin_json_path = repo_root / source / _CLAUDE_PLUGIN_JSON
        if not plugin_json_path.is_file():
            errors.append(
                f'Plugin "{name}": missing {_CLAUDE_PLUGIN_JSON} in "{source}"'
            )
            continue
        plugin_json = _load_json(plugin_json_path)
        if not isinstance(plugin_json, dict):
            continue
        plugin_name = plugin_json.get("name")
        if isinstance(plugin_name, str) and plugin_name != name:
            errors.append(
                f'Plugin "{name}": Claude marketplace name does not match '
                f'{_CLAUDE_PLUGIN_JSON} name "{plugin_name}"'
            )
    return errors


def _manifest_versions(plugin_dir: Path, repo_root: Path) -> list[tuple[str, str]]:
    versions: list[tuple[str, str]] = []
    for rel in _MANIFEST_VERSION_PATHS:
        path = plugin_dir / rel
        if not path.is_file():
            continue
        data = _load_json(path)
        version = data.get("version") if isinstance(data, dict) else None
        if isinstance(version, str):
            versions.append((path.relative_to(repo_root).as_posix(), version))
    return versions


def _validate_manifest_versions(repo_root: Path, sources: dict[Path, str]) -> list[str]:
    errors: list[str] = []
    for plugin_dir, name in sources.items():
        versions = _manifest_versions(plugin_dir, repo_root)
        if len({v for _, v in versions}) > 1:
            errors.append(f'Plugin "{name}": manifest versions differ:')
            errors.extend(f"  {rel_path}: {version}" for rel_path, version in versions)
    return errors


def _load_claude_plugins(repo_root: Path) -> list[Any]:
    path = repo_root / ".claude-plugin" / _MARKETPLACE_JSON
    marketplace: dict[str, Any] = {}
    if path.is_file():
        loaded = _load_json(path)
        if isinstance(loaded, dict):
            marketplace = loaded
    return _as_plugin_list(marketplace.get("plugins", []))


def _load_cursor_marketplace(
    repo_root: Path, marketplace_v: Draft7Validator
) -> tuple[list[Any], list[str]]:
    path = repo_root / ".cursor-plugin" / _MARKETPLACE_JSON
    if not path.is_file():
        return [], [".cursor-plugin/marketplace.json not found"]
    errors: list[str] = []
    marketplace = _load_json(path)
    if not marketplace_v.is_valid(marketplace):
        errors.extend(
            _schema_error_block(
                "marketplace.json schema validation failed:",
                marketplace_v,
                marketplace,
            )
        )
    plugins_raw = marketplace.get("plugins") if isinstance(marketplace, dict) else None
    if not isinstance(plugins_raw, list):
        errors.append("marketplace.json: plugins must be an array")
        return [], errors
    return plugins_raw, errors


def validate(repo_root: Path = REPO_ROOT) -> list[str]:
    marketplace_v = _validator("marketplace.schema.json")
    plugin_v = _validator("plugin.schema.json")
    plugins, errors = _load_cursor_marketplace(repo_root, marketplace_v)
    if errors == [".cursor-plugin/marketplace.json not found"]:
        return errors

    for entry in plugins:
        errors.extend(
            _validate_cursor_plugin_entry(
                repo_root=repo_root, entry=entry, plugin_v=plugin_v
            )
        )
    claude_plugins = _load_claude_plugins(repo_root)
    sources = _collect_sources(repo_root, plugins, claude_plugins)
    errors.extend(_validate_claude_name_parity(repo_root, claude_plugins))
    errors.extend(_validate_manifest_versions(repo_root, sources))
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
