"""What a task file has to say for its kind, KPIs, risk and decisions."""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .constants import DECISIONS_NAME, HORIZONS_BY_POSTURE
from .decisions import load_decisions
from .delivery_findings import (
    BrokenRule,
    DeliveryCode,
    Finding,
    Stopped,
    shown_path,
    why_unreadable,
)
from .delivery_task_file import TaskFile
from .delivery_tasks import Task
from .markdown_text import (
    has_names,
    is_filled,
    labelled_bullets,
    not_applicable_reason,
    plain_text,
    row_cells,
    tables_with,
    top_bullets,
)

RISKY = ("medium", "high")

_EXPERIENCE_LABELS = ("Flow", "Screens", "States", "Copy")
_MAY_BE_NONE = "Copy"
_FLAG_LABELS = ("Flag", "Kill switch")  # may be `none: <reason>`
_GUARDRAIL_LABELS = (*_FLAG_LABELS, "Alert", "Rollback")
_EMITS_COLUMNS = ("event", "where", "kpi")
_FLOW_FILE = "ux-flow.md"
_FLOW_AC_RE = re.compile(r"#eac-\w")
# A state can be called "none selected", and `none` can be one of several.
_NO_NAMES_RE = re.compile(
    r"none(?:`?\s*:.*|\s+(?:yet|needed)\b.*|`?\.?)", re.IGNORECASE | re.DOTALL
)
_CODE_RE = re.compile(r"`([^`]+)`")
_FILE_EXTENSION_RE = re.compile(r"\.[a-z]\w*$")
_STORY_PLACEHOLDER = ["Level", "Component", "State"]
# "None of the orders change" and "none-blocking" say something else.
_NONE_RE = re.compile(
    r"none`?(?![\w-])(?!\s+of\b)(?:\s*:(?P<reason>.*))?", re.IGNORECASE | re.DOTALL
)


@dataclass(frozen=True)
class Backlog:
    """``decisions.yaml``, or why it cannot be used."""

    entries: tuple[Mapping[str, Any], ...] = ()
    postures: Mapping[str, str] | None = None
    problem: str | None = None


def read_backlog(rr: Path) -> Backlog:
    data, issues = load_decisions(rr)
    if issues:
        return Backlog(problem=issues[0].message)
    if data is None:
        path = rr / DECISIONS_NAME
        problem = why_unreadable(path) or f"{shown_path(path)} does not exist"
        return Backlog(problem=problem)
    return Backlog(tuple(data["decisions"]), data["postures"])


def _none_reason(value: str) -> str | None:
    """The reason of a ``none: <reason>`` value, "" without one; None: not none."""
    match = _NONE_RE.match(plain_text(value))
    if match is None:
        return None
    reason = match["reason"] or ""
    return reason if is_filled(reason) else ""


def _section_gap(file: TaskFile, name: str) -> str | None:
    """Why there is nothing to read in a section, or None when there is."""
    if name not in file.sections:
        return f"has no section {name}"
    text = file.sections[name]
    if not_applicable_reason(text) is not None:
        return f"section {name} is n/a"
    return None if is_filled(text) else f"section {name} is empty"


def _ui_files(tasks: Sequence[Task]) -> Iterator[tuple[int, TaskFile]]:
    return ((t.id, t.file) for t in tasks if t.file and t.file.kind == "ui")


def _experience_gap(file: TaskFile) -> str | None:
    gap = _section_gap(file, "Experience")
    if gap is not None:
        return f"{gap}, and a ui task needs it"
    filled = labelled_bullets(file.sections["Experience"], _EXPERIENCE_LABELS)
    missing = [
        label
        for label in _EXPERIENCE_LABELS
        if not has_names(filled.get(label, ""))
        or (label != _MAY_BE_NONE and _NO_NAMES_RE.fullmatch(plain_text(filled[label])))
    ]
    gaps = [f"lacks {', '.join(missing)}"] if missing else []
    flow = filled.get("Flow", "")
    if _FLOW_FILE in flow and _FLOW_AC_RE.search(flow) is None:
        gaps.append(f"cites {_FLOW_FILE} without an #eac- anchor")
    return f"section Experience {' and '.join(gaps)}" if gaps else None


def check_experience(tasks: Sequence[Task]) -> Iterator[BrokenRule]:
    for task_id, file in _ui_files(tasks):
        gap = _experience_gap(file)
        if gap is not None:
            yield BrokenRule(task_id, DeliveryCode.UI_TASK_MISSING_EXPERIENCE, gap)


def _is_story_name(code: str) -> bool:
    """``Level/Component/State``; a file path or the placeholder itself is none."""
    parts = [part.strip() for part in code.split("/")]
    if len(parts) != 3 or not all(parts):
        return False
    if _FILE_EXTENSION_RE.search(parts[-1]):
        return False
    return [part.strip("<>") for part in parts] != _STORY_PLACEHOLDER


def _stories_gap(file: TaskFile) -> str | None:
    text = file.sections.get("Stories")
    if text is None:
        return "has no section Stories"
    reason = not_applicable_reason(text)
    if reason is not None:
        return None if reason else "section Stories is n/a without a reason"
    stories = top_bullets(text)
    if not stories:
        return "section Stories lists no story"
    unnamed = [
        story
        for story in stories
        if not any(_is_story_name(code) for code in _CODE_RE.findall(story))
    ]
    if unnamed:
        return (
            f"section Stories has {len(unnamed)} bullet(s) without a "
            "`Level/Component/State` name"
        )
    return None


def check_stories(tasks: Sequence[Task]) -> Iterator[BrokenRule]:
    for task_id, file in _ui_files(tasks):
        gap = _stories_gap(file)
        if gap is not None:
            yield BrokenRule(task_id, DeliveryCode.UI_TASK_MISSING_STORIES, gap)


def _emitted_kpis(section: str) -> set[str]:
    """KPI ids of the rows that name an event, or ``none``, and where it is sent."""
    found: set[str] = set()
    for table in tables_with(section, _EMITS_COLUMNS):
        for row in table.rows:
            cells = row_cells(table, row)
            if cells is None or not has_names(cells["event"]):
                continue
            if is_filled(cells["where"]) and _none_reason(cells["where"]) is None:
                found.update(kpi.strip(" `") for kpi in cells["kpi"].split(","))
    return found


def check_emits(tasks: Sequence[Task]) -> Iterator[BrokenRule]:
    for task in tasks:
        if task.file is None or not task.file.kpi_ids:
            continue
        emitted = _emitted_kpis(task.file.sections.get("Emits", ""))
        missing = [k for k in dict.fromkeys(task.file.kpi_ids) if k not in emitted]
        if missing:
            yield BrokenRule(
                task.id,
                DeliveryCode.KPI_TASK_MISSING_EMITS,
                f"section Emits has no complete row for {', '.join(missing)}",
            )


def _guardrail_gap(label: str, value: str) -> str | None:
    if not is_filled(value):
        return label
    reason = _none_reason(value)
    if reason is None:
        return None
    if label not in _FLAG_LABELS:
        return f"{label} (it cannot be none)"
    return None if reason else f"{label} (none needs a reason)"


def check_guardrails(tasks: Sequence[Task]) -> Iterator[BrokenRule]:
    """For a brownfield slice only: the caller knows the posture."""
    for task in tasks:
        if task.file is None or task.file.risk not in RISKY:
            continue
        gap = _section_gap(task.file, "Guardrails")
        if gap is None:
            section = task.file.sections["Guardrails"]
            found = labelled_bullets(section, _GUARDRAIL_LABELS)
            gaps = [_guardrail_gap(n, found.get(n, "")) for n in _GUARDRAIL_LABELS]
            missing = ", ".join(entry for entry in gaps if entry)
            gap = f"section Guardrails lacks {missing}" if missing else None
        if gap is not None:
            message = f"risk {task.file.risk} on brownfield: {gap}"
            yield BrokenRule(task.id, DeliveryCode.GUARDRAILS_MISSING, message)


def _is_due(due: str, horizon: str) -> bool | None:
    """Whether ``due`` is at or before ``horizon``; None: not of one set."""
    for horizons in HORIZONS_BY_POSTURE.values():
        if due in horizons and horizon in horizons:
            return horizons.index(due) <= horizons.index(horizon)
    return None


def _open_decision(
    task_id: int, horizon: str | None, entry: Mapping[str, Any]
) -> Finding | None:
    decision, due = entry["id"], entry["due"]
    if horizon is None:
        message = f"{decision} is open, and the task has no horizon to compare with"
        return Stopped(task_id, message)
    is_due = _is_due(due, horizon)
    if is_due is None:
        message = (
            f"{decision} is open and due {due}, which cannot be compared with the "
            f"task's horizon {horizon}"
        )
        return Stopped(task_id, message)
    if not is_due:
        return None
    return BrokenRule(
        task_id,
        DeliveryCode.DECISION_OPEN_BEFORE_DUE,
        f"{decision} is open and due {due}; the task has horizon {horizon}",
    )


def _task_decisions(
    task_id: int, file: TaskFile, backlog: Backlog
) -> Iterator[Finding]:
    known = {entry["id"] for entry in backlog.entries}
    for decision in dict.fromkeys(file.decision_ids):
        if decision not in known:
            yield Stopped(task_id, f"{decision} is not in {DECISIONS_NAME}")
    for entry in backlog.entries:
        if entry["status"] == "open" and entry["id"] in file.decision_ids:
            finding = _open_decision(task_id, file.horizon, entry)
            if finding is not None:
                yield finding


def check_open_decisions(tasks: Sequence[Task], backlog: Backlog) -> Iterator[Finding]:
    """A started task has already made its choice, so only the others wait."""
    citing = [
        (task.id, task.file)
        for task in tasks
        if task.file and task.file.decision_ids and not task.is_started
    ]
    if citing and backlog.problem is not None:
        ids = ", ".join(str(task_id) for task_id, _ in citing)
        message = f"the decision_ids of tasks {ids} cannot be checked"
        yield Stopped(None, f"{message}: {backlog.problem}")
        return
    for task_id, file in citing:
        yield from _task_decisions(task_id, file, backlog)
