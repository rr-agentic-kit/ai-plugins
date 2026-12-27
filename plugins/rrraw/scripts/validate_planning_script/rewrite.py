"""Canonical markdown rewrite and directory migrate."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from .constants import (
    ATX_HEADING_RE,
    BODY_QUOTE_RE,
    CANONICAL_KEY_ORDER,
    DOC_STEMS,
    EM_DASH,
    FRONTMATTER_KEYS,
    HEADING_RE,
    ID_RE,
    INLINE_KEY_RE,
    LIST_META_RE,
    META_SPLIT_RE,
    NATIVE_INDEX_COL,
    NULL_SENTINELS,
    PLAN_STEMS,
    SPLIT_LEAVES_NAME,
    STUB_FRONTMATTER_KEYS,
)
from .models import Issue, Item
from .parse import (
    _capture_blockquote,
    _capture_free_body,
    _consume_list_meta,
    _item_from_meta,
    _null_or_value,
    _record_meta_errors,
    _skip_blanks,
    _yaml_scalar,
    parse_inline_meta_line,
    parse_yaml_doc,
)
from .shape_migrate import migrate_planning_shapes
from .workspace import (
    find_repo_root,
    planning_doc_path,
    resolve_planning_dir,
    resolve_within_root,
)

_YAML_SUFFIX = ".yaml"
# Parse errors about content the canonical form has no place for.
_LOSSY_CODES = frozenset(
    {"DUPLICATE_KEY", "INVALID_ID", "INVALID_YAML", "MALFORMED_META", "UNKNOWN_KEY"}
)
# Top-level yaml keys that become the heading, the items or the generated index.
_RENDERED_KEYS = frozenset({"title", "items", "item_index"})
_ALLOWED_PLANNING_NAMES = frozenset(
    {f"{stem}.md" for stem in DOC_STEMS}
    | {f"{stem}{_YAML_SUFFIX}" for stem in DOC_STEMS}
    | {SPLIT_LEAVES_NAME}
)


def _planning_basename(stem: str, *, suffix: str = ".md") -> str:
    """Allowlisted filename only — basename sanitizes path-injection taint."""
    if stem not in DOC_STEMS:
        raise ValueError(f"invalid planning doc stem: {stem!r}")
    if suffix not in {".md", _YAML_SUFFIX}:
        raise ValueError(f"invalid planning doc suffix: {suffix!r}")
    name = f"{stem}{suffix}"
    if name not in _ALLOWED_PLANNING_NAMES:
        raise ValueError(f"invalid planning doc name: {name!r}")
    return name


def _write_under_dir(root: Path, filename: str, text: str) -> None:
    name = Path(filename).name
    if name != filename or name not in _ALLOWED_PLANNING_NAMES:
        raise ValueError(f"refusing non-allowlisted planning path: {filename!r}")
    repo = find_repo_root(root).resolve()
    target = (root / name).resolve()
    repo_s = str(repo)
    target_s = str(target)
    if target_s != repo_s and not target_s.startswith(f"{repo_s}{os.sep}"):
        raise ValueError(f"{target} is outside repo root {repo}")
    with open(target_s, "w", encoding="utf-8") as handle:
        handle.write(text)


def _unlink_under_dir(root: Path, filename: str) -> None:
    name = Path(filename).name
    if name != filename or name not in _ALLOWED_PLANNING_NAMES:
        raise ValueError(f"refusing non-allowlisted planning path: {filename!r}")
    repo = find_repo_root(root).resolve()
    target = (root / name).resolve()
    repo_s = str(repo)
    target_s = str(target)
    if target_s != repo_s and not target_s.startswith(f"{repo_s}{os.sep}"):
        raise ValueError(f"{target} is outside repo root {repo}")
    if target.is_file():
        target.unlink()


def _display_value(raw: str) -> str:
    if raw.strip() in NULL_SENTINELS:
        return EM_DASH
    return raw.strip()


def format_meta_line(meta: dict[str, str]) -> str:
    parts = [
        f"_{key}_: {_display_value(meta[key])}"
        for key in CANONICAL_KEY_ORDER
        if key in meta
    ]
    return " | ".join(parts)


def format_body(body: str) -> str:
    """Emit canonical plain leaf body (no `>` prefix)."""
    stripped = body.strip("\n")
    if not stripped.strip():
        return ""
    return stripped


def _meta_for_emit(item: Item) -> dict[str, str]:
    meta = dict(item.raw_meta)
    if "parent" not in meta:
        meta["parent"] = item.parent or EM_DASH
    if "kind" not in meta and item.kind:
        meta["kind"] = item.kind
    if "spec" not in meta and item.spec:
        meta["spec"] = item.spec
    if "rationale" in meta and _null_or_value(meta["rationale"]) is None:
        del meta["rationale"]
    return {key: meta[key] for key in CANONICAL_KEY_ORDER if key in meta}


def _capture_rewrite_meta_body(
    lines: list[str],
    index: int,
    item_id: str,
    issues: list[Issue],
) -> tuple[dict[str, str], str, int]:
    meta: dict[str, str] = {}
    body = ""
    i = _skip_blanks(lines, index)
    if i < len(lines) and LIST_META_RE.match(lines[i]):
        meta, i = _consume_list_meta(lines, i, item_id, issues)
        i = _skip_blanks(lines, i)
        body, i = _capture_free_body(lines, i)
        return meta, body, i
    if i < len(lines) and (
        INLINE_KEY_RE.match(lines[i].strip()) or META_SPLIT_RE.search(lines[i])
    ):
        meta, meta_errors = parse_inline_meta_line(lines[i])
        _record_meta_errors(meta_errors, item_id, issues)
        i += 1
        i = _skip_blanks(lines, i)
        if i < len(lines) and BODY_QUOTE_RE.match(lines[i]):
            body, i = _capture_blockquote(lines, i)
        elif i < len(lines) and lines[i].strip() and not ATX_HEADING_RE.match(lines[i]):
            body, i = _capture_free_body(lines, i)
    return meta, body, i


def rewrite_markdown(text: str, source_file: str) -> tuple[str, list[Issue]]:
    issues: list[Issue] = []
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        match = HEADING_RE.match(lines[i])
        if not match:
            out.append(lines[i])
            i += 1
            continue
        heading_line = lines[i]
        prefix = match.group(2)
        number = match.group(3)
        title = match.group(4).strip()
        item_id = f"{prefix}-{number}"
        i += 1
        meta, body, i = _capture_rewrite_meta_body(lines, i, item_id, issues)
        item = _item_from_meta(item_id, title, prefix, meta, source_file, issues)
        out.append(heading_line)
        out.append(format_meta_line(_meta_for_emit(item)))
        if body.strip():
            out.append("")
            out.append(format_body(body))
        if i < len(lines) and lines[i].strip():
            out.append("")
    rewritten = "\n".join(out)
    if rewritten and not rewritten.endswith("\n"):
        rewritten += "\n"
    elif not rewritten:
        rewritten = "\n" if text else ""
    return rewritten, issues


def _index_native_value(item: Item, col: str) -> str:
    if item.kind != "leaf":
        return EM_DASH
    if col == "MoSCoW":
        return item.moscow or EM_DASH
    if col == "Kano":
        return item.kano or EM_DASH
    if col == "RICE":
        if item.goal_type:
            return item.goal_type
        parts = [item.reach, item.impact, item.confidence, item.effort]
        scored = [part for part in parts if part]
        return " / ".join(scored) if scored else EM_DASH
    return EM_DASH


def _render_yaml_items(
    items: list[Item],
    bodies: dict[str, str],
    out: list[str],
) -> None:
    for item in items:
        hashes = "####" if item.is_nested else "###"
        out.append(f"{hashes} {item.id}: {item.title}")
        out.append(format_meta_line(_meta_for_emit(item)))
        body = bodies.get(item.id, "")
        if body.strip():
            out.append("")
            out.append(format_body(body))
        out.append("")


def _render_item_index(items: list[Item], stem: str, out: list[str]) -> None:
    col = NATIVE_INDEX_COL.get(stem, "MoSCoW")
    out.extend(
        [
            "## Item index",
            "",
            f"| ID | Parent | Spec | {col} |",
            "|----|--------|------|--------|",
        ]
    )
    for item in items:
        parent = item.parent or EM_DASH
        native = _index_native_value(item, col)
        out.append(f"| {item.id} | {parent} | {item.spec} | {native} |")
    out.append("")


def _yaml_front(data: dict[Any, Any], items_map: dict[Any, Any]) -> dict[Any, Any]:
    """Frontmatter for a converted doc: known keys first, then every other key."""
    front = {key: data[key] for key in FRONTMATTER_KEYS if key in data}
    skip = _RENDERED_KEYS | STUB_FRONTMATTER_KEYS
    if not isinstance(data.get("items"), dict):
        skip |= items_map.keys()
    return front | {k: v for k, v in data.items() if k not in front and k not in skip}


def rewrite_yaml_to_md(text: str, source_file: str) -> tuple[str, list[Issue]]:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return "", [Issue.error("INVALID_YAML", f"{source_file}: {exc}")]
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return "", [Issue.error("INVALID_YAML", f"{source_file} must be a mapping")]
    items, issues = parse_yaml_doc(text, source_file)
    items_map = data.get("items")
    if not isinstance(items_map, dict):
        items_map = {key: value for key, value in data.items() if ID_RE.match(str(key))}
    bodies: dict[str, str] = {}
    for raw_id, raw in items_map.items():
        if isinstance(raw, dict) and raw.get("body") is not None:
            bodies[str(raw_id)] = str(raw["body"]).strip("\n")
    front = _yaml_front(data, items_map)
    stem = Path(source_file).stem
    title = _yaml_scalar(data.get("title", "")) or stem
    out: list[str] = []
    if front:
        dumped = yaml.safe_dump(front, sort_keys=False, allow_unicode=True).rstrip()
        out.extend(["---", dumped, "---", ""])
    out.extend([f"# {title}", ""])
    _render_yaml_items(items, bodies, out)
    _render_item_index(items, stem, out)
    return "\n".join(out), issues


def _loses_content(issues: list[Issue]) -> bool:
    return any(issue.code in _LOSSY_CODES for issue in issues)


def _md_would_lose_content(text: str, source_file: str) -> bool:
    return _loses_content(rewrite_markdown(text, source_file)[1])


def _left_unchanged(name: str) -> Issue:
    return Issue.error(
        "REWRITE_SKIPPED",
        f"{name} left unchanged, a rewrite would lose content: "
        "fix its other errors, then run --rewrite again",
    )


def _rewrite_md_file(root: Path, stem: str) -> list[Issue]:
    md_name = _planning_basename(stem)
    yaml_name = _planning_basename(stem, suffix=_YAML_SUFFIX)
    md_path = resolve_within_root(root / md_name, root)
    text = md_path.read_text(encoding="utf-8")
    new_text, parse_issues = rewrite_markdown(text, md_name)
    if _loses_content(parse_issues):
        return [*parse_issues, _left_unchanged(md_name)]
    if new_text != text:
        _write_under_dir(root, md_name, new_text)
    _unlink_under_dir(root, yaml_name)
    return parse_issues


def _rewrite_yaml_file(root: Path, stem: str) -> list[Issue]:
    md_name = _planning_basename(stem)
    yaml_name = _planning_basename(stem, suffix=_YAML_SUFFIX)
    yaml_path = resolve_within_root(root / yaml_name, root)
    text = yaml_path.read_text(encoding="utf-8")
    new_text, parse_issues = rewrite_yaml_to_md(text, yaml_name)
    if _loses_content(parse_issues):
        return [*parse_issues, _left_unchanged(yaml_name)]
    _write_under_dir(root, md_name, new_text)
    _unlink_under_dir(root, yaml_name)
    return parse_issues


def _rewrite_split_leaves(root: Path, stem: str) -> list[Issue]:
    folder = root / stem
    if stem not in PLAN_STEMS or not (folder / SPLIT_LEAVES_NAME).is_file():
        return []
    path = resolve_within_root(folder / SPLIT_LEAVES_NAME, root)
    name = f"{stem}/{SPLIT_LEAVES_NAME}"
    text = path.read_text(encoding="utf-8")
    new_text, parse_issues = rewrite_markdown(text, name)
    if _loses_content(parse_issues):
        return [*parse_issues, _left_unchanged(name)]
    if new_text != text:
        _write_under_dir(folder, SPLIT_LEAVES_NAME, new_text)
    return parse_issues


def rewrite_planning_dir(planning_dir: Path, *, empty_ok: bool = False) -> list[Issue]:
    issues: list[Issue] = []
    try:
        safe_dir = resolve_planning_dir(planning_dir)
    except ValueError as exc:
        return [Issue.error("PATH_OUTSIDE_ROOT", str(exc))]
    issues.extend(migrate_planning_shapes(safe_dir, _md_would_lose_content))
    found = False
    for stem in DOC_STEMS:
        md_path = planning_doc_path(safe_dir, stem)
        yaml_path = planning_doc_path(safe_dir, stem, suffix=".yaml")
        if md_path.is_file():
            found = True
            issues.extend(_rewrite_md_file(safe_dir, stem))
        elif yaml_path.is_file():
            found = True
            issues.extend(_rewrite_yaml_file(safe_dir, stem))
        issues.extend(_rewrite_split_leaves(safe_dir, stem))
    if not found and not empty_ok:
        issues.append(Issue.error("NO_DOCS", f"no planning files in {safe_dir}"))
    return issues
