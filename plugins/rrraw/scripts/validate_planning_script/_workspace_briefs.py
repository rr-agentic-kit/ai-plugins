"""Business-case, slice, and plan-entry checks for validate_planning_script."""

from __future__ import annotations

from pathlib import Path
from typing import Any, TypeGuard

from ._workspace_baselines import _levels_for_dir, _load_frozen_levels
from ._workspace_challenge import is_frozen_rev
from ._workspace_paths import (
    discovery_dir_for,
    find_phase_status_path,
    load_status,
    phase_name,
    phase_root,
    scalar_text,
    track_for_phase,
)
from .constants import (
    ALL_HORIZONS,
    BUSINESS_CASE_NAME,
    BUSINESS_CASE_REQUIRED_FIELDS,
    EXECUTE_SLICE_NAME,
    EXECUTE_SLICE_REQUIRED_FIELDS,
    HORIZONS_BY_POSTURE,
    REQUIREMENTS_DIR,
    SLICE_NAME,
    SLICE_SCOPE_PINS,
    SLICES_DIR,
    SOLUTION_DIR,
)
from .models import Issue
from .schema_check import show_value
from .yaml_file import read_yaml

_PINS_DELTA_PATHS = "pins.delta_paths"


def _empty_field_issues(
    payload: dict[str, Any], keys: tuple[str, ...], *, code: str, label: str
) -> list[Issue]:
    """Errors for present-but-blank string/None fields among keys."""
    issues: list[Issue] = []
    for key in keys:
        value = payload.get(key)
        if key in payload and (
            value is None or (isinstance(value, str) and not value.strip())
        ):
            issues.append(
                Issue.error(code, f"{label} field '{key}' must be non-empty", key)
            )
    return issues


def _business_case_path(planning_dir: Path) -> Path:
    path = planning_dir / BUSINESS_CASE_NAME
    if not path.is_file():
        discovery = discovery_dir_for(planning_dir)
        if discovery is not None:
            path = discovery / BUSINESS_CASE_NAME
    return path


def load_business_case(
    planning_dir: Path,
) -> tuple[dict[str, Any] | None, list[Issue]]:
    """Parse the track's business case; a non-empty issue list means load failed."""
    path = _business_case_path(planning_dir)
    if not path.is_file():
        return None, [
            Issue.error("MISSING_BUSINESS_CASE", f"{BUSINESS_CASE_NAME} is required")
        ]
    payload, problem = read_yaml(path)
    if problem is not None:
        message = f"{BUSINESS_CASE_NAME} is not valid YAML: {problem}"
        return None, [Issue.error("BUSINESS_CASE_PARSE", message)]
    if not isinstance(payload, dict):
        return None, [
            Issue.error(
                "BUSINESS_CASE_SHAPE", f"{BUSINESS_CASE_NAME} must be a mapping"
            )
        ]
    return payload, []


def check_business_case(planning_dir: Path) -> list[Issue]:
    """Validate business-case.yaml shape when the file is present."""
    payload, load_issues = load_business_case(planning_dir)
    if payload is None:
        return load_issues
    issues: list[Issue] = []
    missing = sorted(BUSINESS_CASE_REQUIRED_FIELDS - set(payload))
    if missing:
        issues.append(
            Issue.error(
                "BUSINESS_CASE_FIELDS",
                f"{BUSINESS_CASE_NAME} missing required fields: {', '.join(missing)}",
            )
        )
    issues.extend(
        _empty_field_issues(
            payload,
            ("vision", "problem", "north_star", "viability_verdict"),
            code="BUSINESS_CASE_EMPTY",
            label=BUSINESS_CASE_NAME,
        )
    )
    return issues


def _check_slice_delta_paths(
    delta_paths: list[Any], delta_root: Path, label: str
) -> list[Issue]:
    issues: list[Issue] = []
    root = delta_root.resolve()

    def add(message: str, ref: str) -> None:
        issues.append(
            Issue.error("EXECUTE_SLICE_DELTA_PATH", f"{label} {message}", ref)
        )

    for raw in delta_paths:
        if not isinstance(raw, str) or not raw.strip():
            add(
                f"{_PINS_DELTA_PATHS} entry must be a non-empty string",
                _PINS_DELTA_PATHS,
            )
            continue
        rel = Path(raw)
        if rel.is_absolute() or ".." in rel.parts:
            add(f"delta path must be relative under {delta_root.name}/: {raw}", raw)
            continue
        candidate = (delta_root / rel).resolve()
        if not candidate.is_relative_to(root):
            add(f"delta path escapes {delta_root.name}/: {raw}", raw)
        elif not candidate.is_file():
            add(f"delta path does not exist: {raw}", raw)
    return issues


def _check_slice_pins(
    payload: dict[str, Any], delta_root: Path, label: str
) -> list[Issue]:
    if "pins" not in payload:
        return []
    pins = payload["pins"]
    if not isinstance(pins, dict):
        return [
            Issue.error("EXECUTE_SLICE_PINS", f"{label} pins must be a mapping", "pins")
        ]
    return [
        *_check_slice_delta_pin(pins, delta_root, label),
        *_check_slice_scope_pins(pins, label),
    ]


def _check_slice_delta_pin(
    pins: dict[str, Any], delta_root: Path, label: str
) -> list[Issue]:
    delta_paths = pins.get("delta_paths")
    if delta_paths is None:
        problem = "is required"
    elif not isinstance(delta_paths, list):
        problem = "must be a list"
    else:
        return _check_slice_delta_paths(delta_paths, delta_root, label)
    return [
        Issue.error(
            "EXECUTE_SLICE_PINS",
            f"{label} {_PINS_DELTA_PATHS} {problem}",
            _PINS_DELTA_PATHS,
        )
    ]


def _check_slice_scope_pins(pins: dict[str, Any], label: str) -> list[Issue]:
    """``horizon``, ``posture`` and ``metrics``: all three, or none on old kernels."""
    if not any(key in pins for key in SLICE_SCOPE_PINS):
        names = ", ".join(SLICE_SCOPE_PINS)
        message = f"{label} was frozen before the pins {names}; a new freeze adds them"
        return [Issue.warn("EXECUTE_SLICE_LEGACY_PINS", message, "pins")]
    return [
        Issue.error(
            "EXECUTE_SLICE_PINS", f"{label} pins.{key} {problem}", f"pins.{key}"
        )
        for key, problem in _scope_pin_problems(pins)
    ]


def _scope_pin_problems(pins: dict[str, Any]) -> list[tuple[str, str]]:
    problems = [(key, "is required") for key in SLICE_SCOPE_PINS if key not in pins]
    posture = pins.get("posture")
    if isinstance(posture, str) and posture in HORIZONS_BY_POSTURE:
        horizons = HORIZONS_BY_POSTURE[posture]
        expected = f"{'|'.join(horizons)} on {posture}"
    else:
        horizons = ALL_HORIZONS
        expected = "|".join(horizons)
        if "posture" in pins:
            allowed = "|".join(HORIZONS_BY_POSTURE)
            problems.append(
                ("posture", f"must be {allowed}, got {show_value(posture)}")
            )
    if "horizon" in pins and pins["horizon"] not in horizons:
        shown = show_value(pins["horizon"])
        problems.append(("horizon", f"must be {expected}, got {shown}"))
    if "metrics" in pins and not is_name_list(pins["metrics"]):
        problems.append(("metrics", "must be a list of metric names"))
    return problems


def is_name_list(value: object) -> TypeGuard[list[str]]:
    return isinstance(value, list) and all(
        isinstance(name, str) and name.strip() for name in value
    )


def load_slice(path: Path, label: str) -> tuple[dict[str, Any] | None, list[Issue]]:
    """Parse one slice kernel; a non-empty issue list means load failed."""
    payload, problem = read_yaml(path)
    if problem is not None:
        message = f"{label} is not valid YAML: {problem}"
        return None, [Issue.error("EXECUTE_SLICE_PARSE", message)]
    if not isinstance(payload, dict):
        return None, [Issue.error("EXECUTE_SLICE_SHAPE", f"{label} must be a mapping")]
    return payload, []


def _check_slice_payload(
    payload: dict[str, Any], delta_root: Path, label: str
) -> list[Issue]:
    issues: list[Issue] = []
    missing = sorted(EXECUTE_SLICE_REQUIRED_FIELDS - set(payload))
    if missing:
        issues.append(
            Issue.error(
                "EXECUTE_SLICE_FIELDS",
                f"{label} missing required fields: {', '.join(missing)}",
            )
        )
    issues.extend(
        _empty_field_issues(
            payload,
            ("why", "success_signal", "slice_id"),
            code="EXECUTE_SLICE_EMPTY",
            label=label,
        )
    )
    issues.extend(_check_slice_pins(payload, delta_root, label))
    return issues


def _check_track_slices(area_root: Path, track: str) -> list[Issue]:
    """Validate ``docs/rr/slices/*/slice.yaml`` that belong to ``track``.

    A file that names no readable track cannot be attributed to another one, so
    it is reported from every requirements area instead of being skipped.
    """
    issues: list[Issue] = []
    track_dir = area_root.parent
    for path in sorted((track_dir.parent / SLICES_DIR).glob(f"*/{SLICE_NAME}")):
        label = f"{SLICES_DIR}/{path.parent.name}/{SLICE_NAME}"
        payload, load_issues = load_slice(path, label)
        issues.extend(load_issues)
        if payload is None:
            continue
        slice_track = scalar_text(payload.get("track"))
        if slice_track is not None and slice_track != track:
            continue
        issues.extend(_check_slice_payload(payload, track_dir / SOLUTION_DIR, label))
        slice_id = payload.get("slice_id")
        if slice_id is not None and slice_id != path.parent.name:
            issues.append(
                Issue.error(
                    "EXECUTE_SLICE_FIELDS",
                    f"{label} slice_id {scalar_text(slice_id)!r} must equal its "
                    "directory name",
                    "slice_id",
                )
            )
    return issues


def check_execute_slice(planning_dir: Path) -> list[Issue]:
    """Validate frozen slice kernels: required fields, pins, delta files exist.

    On a requirements area this covers every global slice of the same track. An
    unmigrated ``plan/`` dir may still hold one ``execute-slice.yaml``, whose
    deltas sit next to it. No slice at all is OK. Judgment owns smell/WWAS.
    """
    issues: list[Issue] = []
    legacy = planning_dir / EXECUTE_SLICE_NAME
    if legacy.is_file():
        payload, load_issues = load_slice(legacy, EXECUTE_SLICE_NAME)
        issues.extend(load_issues)
        if payload is not None:
            issues.extend(
                _check_slice_payload(payload, planning_dir, EXECUTE_SLICE_NAME)
            )
    track = track_for_phase(planning_dir)
    if track is not None and phase_name(planning_dir) == REQUIREMENTS_DIR:
        issues.extend(_check_track_slices(phase_root(planning_dir), track))
    return issues


def _discovery_brd_frozen(discovery: Path) -> bool:
    status_path = find_phase_status_path(discovery)
    if status_path is None:
        return False
    status, _ = load_status(status_path)
    if status is None:
        return False
    levels = _levels_for_dir(status, discovery)
    brd_row = levels.get("brd")
    return isinstance(brd_row, dict) and is_frozen_rev(brd_row.get("rev"))


def check_plan_entry(planning_dir: Path) -> list[Issue]:
    """Plan entry gate: frozen BRD + valid business-case.yaml.

    Call when composing/changing PRD or when validating a dir that already
    has ``prd.md``. Discovery-only dirs (ES+MRD+BRD, no PRD) skip this.
    Looks in the sibling ``business/`` when ``planning_dir`` is ``requirements/``.
    """
    issues: list[Issue] = []
    frozen = _load_frozen_levels(planning_dir)
    discovery = discovery_dir_for(planning_dir)
    if frozen is None and discovery is not None:
        frozen = _load_frozen_levels(discovery)
    brd_ok = frozen is not None and "brd" in frozen
    if not brd_ok and discovery is not None:
        brd_ok = _discovery_brd_frozen(discovery)
    if not brd_ok:
        issues.append(
            Issue.error(
                "PLAN_ENTRY_BRD",
                "Plan entry requires brd in session_state.frozen_levels "
                "(run rr-discovery freeze first)",
            )
        )
    issues.extend(check_business_case(planning_dir))
    return issues


def has_prd_doc(planning_dir: Path) -> bool:
    return (planning_dir / "prd.md").is_file() or (planning_dir / "prd.yaml").is_file()
