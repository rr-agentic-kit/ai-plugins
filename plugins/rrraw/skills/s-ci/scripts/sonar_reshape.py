"""Pure SonarQube issue parsing, normalization, reshaping, and properties discovery."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_PROJECT_KEY_RE = re.compile(r"^[a-zA-Z0-9_\-\.:]+$")
_PROPS_NAME = "sonar-project.properties"
_PROPS_GLOB_DEPTH = ("*", "*/*", "*/*/*")


class SonarError(Exception):
    def __init__(self, message: str, *, code: str = "sonar_error") -> None:
        super().__init__(message)
        self.code = code


def lean_reshape(result: dict[str, Any]) -> dict[str, Any]:
    """Collapse full issues[] into by_file lean rows (no message dump)."""
    by_file: dict[str, list[dict[str, Any]]] = {}
    for issue in result.get("issues") or []:
        if not isinstance(issue, dict):
            continue
        path = str(issue.get("file") or "")
        row = {
            "key": issue.get("key"),
            "rule": issue.get("rule"),
            "severity": issue.get("severity"),
            "type": issue.get("type"),
            "line": issue.get("line"),
        }
        by_file.setdefault(path, []).append(row)
    lean: dict[str, Any] = {
        "project": result.get("project"),
        "total": result.get("total"),
        "by_file": by_file,
    }
    if result.get("pull_request") is not None:
        lean["pull_request"] = result["pull_request"]
    if result.get("branch") is not None:
        lean["branch"] = result["branch"]
    for field in ("scope", "source", "organization"):
        if result.get(field) is not None:
            lean[field] = result[field]
    return lean


def _property(props: Path, name: str) -> str | None:
    prefix = f"{name}="
    for line in props.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith(prefix):
            return stripped.split("=", 1)[1].strip()
    return None


def _project_key_from_properties(props: Path) -> str | None:
    key = _property(props, "sonar.projectKey")
    if key is None:
        return None
    if _PROJECT_KEY_RE.fullmatch(key):
        return key
    raise SonarError(
        f"invalid project key in properties: {key!r}", code="invalid_project"
    )


def _discover_properties_files(root: Path) -> list[Path]:
    found: list[Path] = []
    root_props = root / _PROPS_NAME
    if root_props.is_file():
        found.append(root_props)
    for pattern in _PROPS_GLOB_DEPTH:
        for path in sorted(root.glob(f"{pattern}/{_PROPS_NAME}")):
            if path.is_file() and path not in found:
                found.append(path)
    return found


def _component_file(component: str, project: str) -> str:
    prefix = f"{project}:"
    return component[len(prefix) :] if component.startswith(prefix) else component


def _normalize_issue(raw: dict[str, Any], project: str) -> dict[str, Any]:
    component = str(raw.get("component") or "")
    return {
        "key": raw.get("key"),
        "rule": raw.get("rule"),
        "severity": raw.get("severity"),
        "type": raw.get("type"),
        "file": _component_file(component, project),
        "line": raw.get("line"),
        "message": raw.get("message"),
        "status": raw.get("status") or raw.get("issueStatus"),
    }


def _parse_issues_payload(
    stdout: str, project: str
) -> tuple[list[dict[str, Any]], int]:
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise SonarError(
            f"sonar stdout not JSON: {exc}", code="sonar_parse_error"
        ) from exc

    raw_issues = payload.get("issues") if isinstance(payload, dict) else None
    if not isinstance(raw_issues, list):
        raise SonarError("sonar JSON missing issues[]", code="sonar_parse_error")

    issues = [
        _normalize_issue(item, project) for item in raw_issues if isinstance(item, dict)
    ]
    total = (
        payload.get("paging", {}).get("total") if isinstance(payload, dict) else None
    )
    if not isinstance(total, int):
        total = len(issues)
    return issues, total
