"""One task file, ``{NNNN}.md``.

Contract: ``skills/s-prepare/refs/task-template.md``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .constants import (
    ALL_HORIZONS,
    BUILDER_STAGES,
    FRONTMATTER_RE,
    TASK_KINDS,
    TASK_RISKS,
)
from .delivery_summary import MAX_TASK_ID, Ids, Names
from .markdown_text import is_filled, sections
from .schema_check import show_value
from .workspace import is_name_list, scalar_text
from .yaml_file import parse_yaml, read_text

_NEW_KEYS = ("kind", "horizon", "risk", "kpi_ids", "decision_ids", "unlocks")
# `unlocks` may be left out: it changes no rule.
_REQUIRED_KEYS = (
    "kind",
    "horizon",
    "risk",
    "kpi_ids",
    "decision_ids",
    "depends_on",
    "requirement_ids",
)
_NEW_SECTIONS = ("Experience", "Emits", "Stories", "Guardrails")
_WRITTEN_SECTIONS = ("Steps", "Verify / done")


@dataclass(frozen=True)
class TaskFile:
    """A task file. A field is None when it is missing or cannot be used."""

    kind: str | None
    risk: str | None
    horizon: str | None
    pr_group: str  # "" for none
    depends_on: Ids | None
    requirement_ids: Names | None
    kpi_ids: Names
    decision_ids: Names
    is_started: bool
    is_old_format: bool
    sections: Mapping[str, str]
    problems: Mapping[str, str]  # field -> why it cannot be used

    @property
    def is_written(self) -> bool:
        return all(is_filled(self.sections.get(name, "")) for name in _WRITTEN_SECTIONS)


class _Fields:
    """Reads typed frontmatter fields and remembers what is wrong with them."""

    def __init__(self, data: Mapping[object, object]) -> None:
        self._data = data
        self.problems: dict[str, str] = {}

    def has(self, name: str) -> bool:
        return name in self._data

    def fail(self, name: str, problem: str) -> None:
        self.problems[name] = f"{name} {problem}"

    def require(self, names: tuple[str, ...]) -> None:
        for name in names:
            if not self.has(name):
                self.fail(name, "is missing")

    def expect_id(self, task_id: int) -> None:
        value = self._data.get("id")
        if not _is_task_id(value) or value != task_id:
            shown = show_value(value)
            self.fail("id", f"must be {task_id} like the file name, got {shown}")

    def choice(
        self, name: str, allowed: tuple[str, ...], *, nullable: bool = False
    ) -> str | None:
        value = self._data.get(name)
        if not self.has(name) or (nullable and value is None):
            return None
        if isinstance(value, str) and value in allowed:
            return value
        self.fail(
            name, f"must be {'|'.join(filter(None, allowed))}, got {show_value(value)}"
        )
        return None

    def names(self, name: str) -> Names | None:
        value = self._data.get(name)
        if not self.has(name):
            return None
        if is_name_list(value):
            return tuple(item.strip() for item in value)
        self.fail(name, "must be a list of ids")
        return None

    def task_ids(self, name: str) -> Ids | None:
        value = self._data.get(name)
        if not self.has(name):
            return None
        if isinstance(value, list) and all(_is_task_id(item) for item in value):
            return tuple(value)
        self.fail(name, "must be a list of task ids")
        return None

    def flag(self, name: str) -> bool:
        value = self._data.get(name)
        if value is not None and not isinstance(value, bool):
            self.fail(name, f"must be true or false, got {show_value(value)}")
        return value is True

    def text(self, name: str) -> str:
        value = self._data.get(name)
        text = scalar_text(value)
        if value is not None and text is None:
            self.fail(name, f"must be text, got {show_value(value)}")
        return text or ""


def _is_task_id(value: object) -> bool:
    if not isinstance(value, int) or isinstance(value, bool):
        return False
    return 0 < value <= MAX_TASK_ID


def _split(text: str) -> tuple[dict[object, object], dict[str, str]] | str:
    """Frontmatter and sections, or why the frontmatter cannot be read."""
    match = FRONTMATTER_RE.match(text)
    if match is None:
        return "has no frontmatter"
    data, problem = parse_yaml(match[1])
    if problem is not None:
        return f"frontmatter is not valid YAML: {problem}"
    if not isinstance(data, dict):
        return "frontmatter must be a mapping"
    return data, sections(text[match.end() :])


def _is_old_format(fields: _Fields, body: Mapping[str, str]) -> bool:
    return not any(fields.has(key) for key in _NEW_KEYS) and not any(
        name in body for name in _NEW_SECTIONS
    )


def _is_started(fields: _Fields) -> bool:
    """Whether the builder has planned a step or done more than that."""
    # Read all three, so that each one that is wrong is reported.
    has_plan = fields.flag("step_plan_done")
    stage = fields.choice("builder_stage", ("", *BUILDER_STAGES), nullable=True)
    is_done = fields.text("status") == "done"
    return has_plan or stage not in (None, "", "prepare") or is_done


def _parse_task_file(text: str, task_id: int) -> TaskFile | str:
    """The task, or why its frontmatter cannot be read."""
    parts = _split(text)
    if isinstance(parts, str):
        return parts
    data, body = parts
    fields = _Fields(data)
    is_old_format = _is_old_format(fields, body)
    if not is_old_format:
        fields.require(_REQUIRED_KEYS)
    fields.expect_id(task_id)
    fields.names("unlocks")  # covers no requirement, so only its type matters
    return TaskFile(
        kind=fields.choice("kind", TASK_KINDS),
        risk=fields.choice("risk", TASK_RISKS),
        horizon=fields.choice("horizon", ALL_HORIZONS, nullable=True),
        pr_group=fields.text("pr_group"),
        depends_on=fields.task_ids("depends_on"),
        requirement_ids=fields.names("requirement_ids"),
        kpi_ids=fields.names("kpi_ids") or (),
        decision_ids=fields.names("decision_ids") or (),
        is_started=_is_started(fields),
        is_old_format=is_old_format,
        sections=body,
        problems=fields.problems,
    )


def read_task_file(path: Path, task_id: int) -> TaskFile | str:
    text, problem = read_text(path)
    if problem is not None:
        return f"cannot be read: {problem}"
    return _parse_task_file(text, task_id)
