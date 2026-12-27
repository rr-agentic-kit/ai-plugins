"""--setup, agent.plan.md, root SoT load line, version-first docs/rr/ layout."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .constants import (
    AGENT_CONFIG_PATH,
    AGENT_PLAN_NAME,
    AGENT_PLAN_TEMPLATE_PATH,
    AREA_DIRS,
    DEFAULT_TRACK,
    INJECTION_FENCE_RE,
    ROOT_SOT_FILENAMES,
    SETUP_SECTIONS,
    SPLIT_LEAVES_NAME,
    STATUS_NAME,
    SUMMARY_SECTION,
)
from .layout_migrate import migrate_layout
from .layout_model import WHY_TRACK, LayoutPlan, MigrationResult
from .layout_plan import plan_migration
from .models import Issue, has_errors
from .parse import parse_planning_dir
from .rewrite import rewrite_planning_dir
from .workspace import (
    _levels_for_dir,
    _merged_levels_for_pins,
    area_owner,
    compute_mint_hash,
    default_rrr_status,
    default_unfrozen_status,
    ensure_doc_frontmatter,
    fill_rrr_status_missing,
    fill_status_missing,
    find_repo_root,
    find_rrr_status_path,
    find_status_path,
    has_cascade_docs,
    is_track,
    load_status,
    resolve_within_root,
    rr_root,
    rrr_status_path,
    state_path,
    stems_for_dir,
    tasks_dir,
    track_phase_dir,
    write_status_yaml,
)

_MSG_NO_CASCADE_DOCS = "no cascade docs"
_MSG_ALREADY_CANONICAL = "already canonical"
_MSG_NOT_MINTED = "not minted: an unresolved layout conflict may own this file"
_SECTION_MIGRATE = "layout migrate"


def parse_agent_config(text: str | None = None) -> tuple[int, str, str]:
    raw = text if text is not None else AGENT_CONFIG_PATH.read_text(encoding="utf-8")
    fence = INJECTION_FENCE_RE.search(raw)
    if fence is None:
        raise ValueError("agent-config.md missing injection yaml fence")
    payload = yaml.safe_load(fence.group(1))
    if not isinstance(payload, dict) or "injection" not in payload:
        raise ValueError("agent-config.md injection fence must contain injection:")
    injection = payload["injection"]
    if not isinstance(injection, dict):
        raise ValueError("injection must be a mapping")
    version = injection.get("version")
    load_line = injection.get("load_line")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError("injection.version must be a positive int")
    if not isinstance(load_line, str) or not load_line.strip():
        raise ValueError("injection.load_line must be a non-empty string")
    try:
        body = AGENT_PLAN_TEMPLATE_PATH.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"missing agent.plan.md template: {exc}") from exc
    if not body.strip():
        raise ValueError("agent.plan.md template is empty")
    return version, load_line.strip(), body


def emit_agent_plan(
    docs: Path, *, body: str | None = None, repo_root: Path | None = None
) -> Path:
    """Write ``agent.plan.md`` under ``docs/rr/`` (``docs`` may be docs root or rr)."""
    parking = docs if docs.name == "rr" else rr_root(docs)
    root = repo_root or find_repo_root(docs)
    safe_dir = resolve_within_root(parking, root)
    safe_dir.mkdir(parents=True, exist_ok=True)
    text = body if body is not None else parse_agent_config()[2]
    path = resolve_within_root(safe_dir / AGENT_PLAN_NAME, root)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")
    return path


def sync_root_sot(repo_root: Path, load_line: str | None = None) -> list[Path]:
    line = load_line if load_line is not None else parse_agent_config()[1]
    needle = line.strip()
    updated: list[Path] = []
    for name in sorted(ROOT_SOT_FILENAMES):
        path = repo_root / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if needle in text:
            continue
        if text and not text.endswith("\n"):
            text += "\n"
        path.write_text(text + needle + "\n", encoding="utf-8")
        updated.append(path)
    return updated


def _bump_summary_config_version(status_path: Path, version: int) -> list[Issue]:
    data, load_issues = load_status(status_path)
    if data is not None and data.get("claude_config_version") != version:
        data["claude_config_version"] = version
        write_status_yaml(status_path, data)
    return load_issues


def sync_agent_injection(
    docs: Path,
    repo_root: Path,
    *,
    force: bool = False,
) -> list[Issue]:
    """Emit docs/rr/agent.plan.md and bump the summary claude_config_version."""
    parking = rr_root(docs) if docs.name != "rr" else docs
    docs_root_path = parking.parent if parking.name == "rr" else docs
    status_path = find_rrr_status_path(docs_root_path)
    if (
        not force
        and status_path is None
        and not (parking / AGENT_PLAN_NAME).is_file()
        and not (docs_root_path / AGENT_PLAN_NAME).is_file()
    ):
        return []
    try:
        version, load_line, body = parse_agent_config()
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return [Issue.error("HAND_BUMP", f"agent-config.md: {exc}")]
    try:
        if status_path is not None:
            resolve_within_root(status_path, repo_root)
        emit_agent_plan(docs_root_path, body=body, repo_root=repo_root)
    except ValueError as exc:
        return [Issue.error("PATH_OUTSIDE_ROOT", str(exc))]
    sync_root_sot(repo_root, load_line)
    if status_path is None:
        return []
    return _bump_summary_config_version(status_path, version)


def setup_mkdir(path: Path, repo_root: Path) -> tuple[str, str]:
    if path.is_file():
        return "failed", f"{path} is a file"
    try:
        safe = resolve_within_root(path, repo_root)
        if safe.is_dir():
            return "ok", "exists"
        safe.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as exc:
        return "failed", str(exc)
    return "created", "mkdir"


def setup_plans_directory(plans_dir: Path, repo_root: Path) -> tuple[str, str]:
    """Legacy alias — prefer :func:`setup_mkdir`."""
    return setup_mkdir(plans_dir, repo_root)


def setup_root_sot(repo_root: Path, load_line: str) -> tuple[str, str]:
    existing = [
        repo_root / name
        for name in sorted(ROOT_SOT_FILENAMES)
        if (repo_root / name).is_file()
    ]
    if not existing:
        return "ok", "no root SoT files"
    updated = sync_root_sot(repo_root, load_line)
    if updated:
        names = ", ".join(path.name for path in updated)
        return "fixed", f"appended load line on {names}"
    return "ok", "already present"


def setup_agent_plan(
    docs: Path, body: str, repo_root: Path | None = None
) -> tuple[str, str]:
    parking = rr_root(docs)
    path = parking / AGENT_PLAN_NAME
    expected = body if body.endswith("\n") else body + "\n"
    if not path.is_file():
        try:
            emit_agent_plan(docs, body=body, repo_root=repo_root)
        except (OSError, ValueError) as exc:
            return "failed", str(exc)
        return "created", "wrote template"
    current = path.read_text(encoding="utf-8")
    if current == expected:
        return "ok", "matches template"
    try:
        emit_agent_plan(docs, body=body, repo_root=repo_root)
    except (OSError, ValueError) as exc:
        return "failed", str(exc)
    return "fixed", "overwrote to template"


def _outside(path: Path, root: Path) -> str | None:
    """Why ``path`` may not be written: a symlink takes it out of ``root``."""
    try:
        resolve_within_root(path, root)
    except ValueError as exc:
        return str(exc)
    return None


def _load_problem(path: Path, issues: list[Issue]) -> str:
    return issues[0].message if issues else f"invalid {path.name}"


def _fill_summary(path: Path, version: int, track: str) -> tuple[str, str]:
    data, issues = load_status(path)
    if data is None:
        return "failed", _load_problem(path, issues)
    filled_track = not data.get("track")
    if filled_track:
        data["track"] = track
    elif not is_track(data["track"]):
        return "failed", f"`track` in {path} must look like 0.1"
    if fill_rrr_status_missing(data, version) or filled_track:
        write_status_yaml(path, data)
        return "fixed", "filled missing keys"
    return "ok", "complete"


def setup_rrr_status(
    docs: Path,
    injection_version: int,
    *,
    track: str = DEFAULT_TRACK,
    migration: MigrationResult | None = None,
    repo_root: Path | None = None,
) -> tuple[str, str]:
    if migration is not None and migration.track is None:
        return "failed", WHY_TRACK
    found = find_rrr_status_path(docs)
    path = found or rrr_status_path(docs)
    problem = _outside(path, repo_root or find_repo_root(docs))
    if problem is not None:
        return "failed", problem
    if found is None:
        if migration is not None and migration.blocks(path):
            return "failed", _MSG_NOT_MINTED
        try:
            rr_root(docs).mkdir(parents=True, exist_ok=True)
            write_status_yaml(
                path, {**default_rrr_status(injection_version), "track": track}
            )
        except OSError as exc:
            return "failed", str(exc)
        return "created", "minted summary defaults"
    return _fill_summary(path, injection_version, track)


def _mint_phase_status(
    path: Path,
    injection_version: int,
    level_stems: tuple[str, ...],
    owner: str | None,
    migration: MigrationResult | None,
) -> tuple[str, str]:
    if migration is not None and migration.blocks(path):
        return "failed", _MSG_NOT_MINTED
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_status_yaml(
            path,
            default_unfrozen_status(injection_version, stems=level_stems, owner=owner),
        )
    except OSError as exc:
        return "failed", str(exc)
    return "created", "minted unfrozen 0.1.0?"


def setup_status(
    phase_dir: Path,
    injection_version: int,
    *,
    stems: tuple[str, ...] | None = None,
    migration: MigrationResult | None = None,
    repo_root: Path | None = None,
) -> tuple[str, str]:
    path = state_path(phase_dir, STATUS_NAME)
    problem = _outside(path, repo_root or find_repo_root(phase_dir))
    if problem is not None:
        return "failed", problem
    level_stems = stems if stems is not None else stems_for_dir(phase_dir)
    owner = area_owner(phase_dir)
    if not path.is_file():
        return _mint_phase_status(
            path, injection_version, level_stems, owner, migration
        )
    data, issues = load_status(path)
    if data is None:
        return "failed", _load_problem(path, issues)
    payload_changed, meta_changed = fill_status_missing(
        data, injection_version, stems=level_stems, owner=owner
    )
    hash_missing = "mint_hash" not in data
    if payload_changed or hash_missing:
        data["mint_hash"] = compute_mint_hash(data)
    if payload_changed or meta_changed or hash_missing:
        write_status_yaml(path, data)
        return "fixed", "filled missing keys"
    return "ok", "complete + mint_hash"


def _blockquote_stale_issues(phase_dir: Path) -> list[Issue]:
    """Probe: `>` leaf bodies must be gone after rewrite (plain prose SoT)."""
    _, issues = parse_planning_dir(phase_dir)
    return [
        issue
        for issue in issues
        if issue.code == "STALE_FORMAT" and "blockquote" in issue.message
    ]


def _cascade_bytes(phase_dir: Path, stems: tuple[str, ...]) -> dict[str, bytes]:
    paths = [p for p in phase_dir.iterdir() if p.suffix in {".md", ".yaml"}]
    paths += [phase_dir / stem / SPLIT_LEAVES_NAME for stem in stems]
    return {
        str(path): path.read_bytes()
        for path in paths
        if path.is_file() and (path.stem in stems or path.name == SPLIT_LEAVES_NAME)
    }


def setup_cascade_format(phase_dir: Path) -> tuple[str, str]:
    if not phase_dir.is_dir():
        return "failed", f"{phase_dir} is not a directory"
    stems = stems_for_dir(phase_dir)
    if not has_cascade_docs(phase_dir, stems=stems):
        return "ok", _MSG_NO_CASCADE_DOCS
    before = _cascade_bytes(phase_dir, stems)
    issues = rewrite_planning_dir(phase_dir, empty_ok=True)
    if has_errors(issues):
        return "failed", "; ".join(
            issue.message for issue in issues if issue.severity == "error"
        )
    stale = _blockquote_stale_issues(phase_dir)
    if stale:
        sample = "; ".join(issue.format() for issue in stale[:3])
        return "failed", f"blockquote leaf bodies remain after rewrite: {sample}"
    if before != _cascade_bytes(phase_dir, stems):
        return "fixed", "rewrote list-meta/yaml/> bodies to canonical md"
    return "ok", _MSG_ALREADY_CANONICAL


def setup_cascade_versioning(phase_dir: Path) -> tuple[str, str]:
    if not phase_dir.is_dir():
        return "failed", f"{phase_dir} is not a directory"
    stems = stems_for_dir(phase_dir)
    md_paths = [
        phase_dir / f"{stem}.md"
        for stem in stems
        if (phase_dir / f"{stem}.md").is_file()
    ]
    if not md_paths:
        return "ok", _MSG_NO_CASCADE_DOCS
    status: dict[str, Any] | None = None
    status_path = find_status_path(phase_dir)
    if status_path is not None:
        status, _ = load_status(status_path)
    if status is not None:
        # The PRD pins the BRD, whose level is in the business area status.
        levels = _levels_for_dir(status, phase_dir)
        status = {**status, "levels": _merged_levels_for_pins(phase_dir, levels)}
    outcomes: list[str] = []
    messages: list[str] = []
    for path in md_paths:
        try:
            text = path.read_text(encoding="utf-8")
            new_text, outcome = ensure_doc_frontmatter(text, path.stem, status)
            if outcome != "ok":
                path.write_text(new_text, encoding="utf-8")
            outcomes.append(outcome)
        except (OSError, yaml.YAMLError) as exc:
            outcomes.append("failed")
            messages.append(f"{path.name}: {exc}")
    if "failed" in outcomes:
        return "failed", "; ".join(messages) or "frontmatter backfill failed"
    if "fixed" in outcomes:
        return "fixed", "dropped stub version / aligned with status"
    if "created" in outcomes:
        return "created", "inserted track/doc_rev/pins/created"
    return "ok", _MSG_ALREADY_CANONICAL


def _merge_cascade_outcomes(
    outcomes: list[tuple[str, str]],
) -> tuple[str, str]:
    if any(status == "failed" for status, _ in outcomes):
        messages = [msg for status, msg in outcomes if status == "failed"]
        return "failed", "; ".join(messages)
    if any(status == "fixed" for status, _ in outcomes):
        return "fixed", "rewrote or aligned cascade docs"
    if any(status == "created" for status, _ in outcomes):
        return "created", "inserted track/doc_rev/pins/created"
    if all(msg == _MSG_NO_CASCADE_DOCS for _, msg in outcomes):
        return "ok", _MSG_NO_CASCADE_DOCS
    return "ok", _MSG_ALREADY_CANONICAL


def _config_results(
    safe_docs: Path,
    repo_root: Path,
    areas: dict[str, Path],
    track: str,
    migration: MigrationResult,
) -> list[tuple[str, str, str]]:
    """Setup steps that depend on the agent config; all fail together on error."""
    try:
        version, load_line, body = parse_agent_config()
    except (OSError, ValueError, yaml.YAMLError) as exc:
        names = [
            "root SoT load line",
            AGENT_PLAN_NAME,
            SUMMARY_SECTION,
            *(f"{area} {STATUS_NAME}" for area in areas),
        ]
        return [(name, "failed", str(exc)) for name in names]
    summary = setup_rrr_status(
        safe_docs, version, track=track, migration=migration, repo_root=repo_root
    )
    return [
        ("root SoT load line", *setup_root_sot(repo_root, load_line)),
        (AGENT_PLAN_NAME, *setup_agent_plan(safe_docs, body, repo_root)),
        (SUMMARY_SECTION, *summary),
        *(
            (
                f"{area} {STATUS_NAME}",
                *setup_status(path, version, migration=migration, repo_root=repo_root),
            )
            for area, path in areas.items()
        ),
    ]


def _print_results(results: list[tuple[str, str, str]]) -> int:
    by_name = {name: (status, message) for name, status, message in results}
    failed = False
    for name in SETUP_SECTIONS:
        if name not in by_name:  # setup stopped before this section
            continue
        status, message = by_name[name]
        print(f"{name}\t{status}\t{message}")
        if status == "failed":
            failed = True
    return 1 if failed else 0


def _print_plan(plan: LayoutPlan) -> int:
    """Dry-run report: one line per move, conflict, and file left alone."""
    for move in plan.moves:
        print(f"would move\t{move.src}\t{move.dest}")
    if not plan.moves:
        for root in plan.empty_roots:
            print(f"would remove\t{root}\tempty directory")
    for conflict in plan.conflicts:
        print(f"conflict\t{conflict.src}\t{conflict.dest}\t{conflict.reason}")
    for path, reason in plan.left:
        print(f"left\t{path}\t{reason}")
    summary = f"dry run: {len(plan.moves)} move(s), {len(plan.conflicts)} conflict(s)"
    status = "failed" if plan.conflicts else "ok"
    print(f"{_SECTION_MIGRATE}\t{status}\t{summary}, nothing written")
    return 1 if plan.conflicts else 0


def run_migrate(docs: Path, repo_root: Path, *, dry_run: bool = False) -> int:
    """Layout migration only: no directories, statuses or config minted."""
    try:
        safe_docs = resolve_within_root(docs, repo_root)
        if dry_run:
            return _print_plan(plan_migration(safe_docs))
    except (OSError, ValueError) as exc:
        print(f"{_SECTION_MIGRATE}\tfailed\t{exc}")
        return 1
    result = migrate_layout(safe_docs)
    print(f"{_SECTION_MIGRATE}\t{result.status}\t{result.message}")
    return 1 if result.status == "failed" else 0


def run_setup(docs: Path, repo_root: Path) -> int:
    """Framework setup: layout migration, area dirs, summary and area statuses."""
    try:
        safe_docs = resolve_within_root(docs, repo_root)
    except ValueError as exc:
        print(f"docs root\tfailed\t{exc}")
        return 1
    results: list[tuple[str, str, str]] = []
    results.append(("docs root", *setup_mkdir(safe_docs, repo_root)))
    rr = rr_root(safe_docs)
    results.append(("rr directory", *setup_mkdir(rr, repo_root)))
    migration = migrate_layout(safe_docs)
    results.append((_SECTION_MIGRATE, migration.status, migration.message))
    if migration.interrupted:
        # A default minted now would occupy the place of a file still to be moved.
        return _print_results(results)
    results.append(("tasks directory", *setup_mkdir(tasks_dir(safe_docs), repo_root)))
    track = migration.track or DEFAULT_TRACK
    # Nothing is written for a guessed track: it would settle it for the next run.
    areas = {
        area: track_phase_dir(safe_docs, track, area)
        for area in AREA_DIRS
        if migration.track is not None
    }
    for area, path in tuple(areas.items()):
        status, message = setup_mkdir(path, repo_root)
        results.append((f"{area} directory", status, message))
        if status == "failed":  # nothing may be written through such a path
            del areas[area]
    results.extend(_config_results(safe_docs, repo_root, areas, track, migration))
    format_outcomes = [setup_cascade_format(path) for path in areas.values()]
    version_outcomes = [setup_cascade_versioning(path) for path in areas.values()]
    results.append(("cascade format", *_merge_cascade_outcomes(format_outcomes)))
    results.append(("cascade versioning", *_merge_cascade_outcomes(version_outcomes)))
    return _print_results(results)
