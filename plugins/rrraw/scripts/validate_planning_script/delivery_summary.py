"""The task table of ``task-summary.md``.

Contract: ``skills/s-prepare/refs/summary-template.md``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .constants import ALL_HORIZONS, TASK_KINDS
from .delivery_findings import (
    PREPARE_HINT,
    Stopped,
    is_other_than_file,
    no_file,
)
from .markdown_text import Cells, Table, row_cells, tables_with
from .schema_check import show_value
from .yaml_file import read_text

_COLUMNS = ("id", "depends_on", "requirement_ids", "status")
_STATUSES = ("outlined", "detailed", "done")
_TASK_ID_RE = re.compile(r"0*[1-9][0-9]{0,8}")
MAX_TASK_ID = 999_999_999
_LIST_CELL_RE = re.compile(r"\[(?P<items>.*)\]")

type Ids = tuple[int, ...]
type Names = tuple[str, ...]


@dataclass(frozen=True)
class Row:
    id: int
    status: str
    depends_on: Ids
    requirement_ids: Names
    kind: str  # "" when the summary does not say
    horizon: str  # "" when the summary does not say
    pr_group: str | None  # "" for no group, None when there is no such column


@dataclass(frozen=True)
class Summary:
    rows: tuple[Row, ...] = ()
    bad_ids: frozenset[int] = frozenset()  # their row exists and cannot be used
    findings: tuple[Stopped, ...] = ()
    lost_ids: bool = False


def _cell_items(cell: str) -> Names | None:
    """The items of a ``[a, b]`` cell; an empty cell is an empty list."""
    match = _LIST_CELL_RE.fullmatch(cell or "[]")
    if match is None:
        return None
    if not match["items"].strip():
        return ()
    items = tuple(item.strip(" `'\"") for item in match["items"].split(","))
    return items if all(items) else None


def _to_ids(items: Names | None) -> Ids | None:
    if items is None or not all(_TASK_ID_RE.fullmatch(item) for item in items):
        return None
    return tuple(int(item, 10) for item in items)


def _enum_problem(name: str, value: str, allowed: tuple[str, ...]) -> str | None:
    if value in allowed:
        return None
    return f"{name} must be {'|'.join(filter(None, allowed))}, got {show_value(value)}"


def _parse_row(cells: Mapping[str, str], task_id: int) -> Row | str:
    """The row, or what is wrong with it."""
    depends_on = _to_ids(_cell_items(cells["depends_on"]))
    requirement_ids = _cell_items(cells["requirement_ids"])
    status = cells["status"].strip("`")
    kind = cells.get("kind", "").strip("`")
    horizon = cells.get("horizon", "").strip("`")
    problems = [
        problem
        for problem in (
            _enum_problem("status", status, _STATUSES),
            _enum_problem("kind", kind, ("", *TASK_KINDS)),
            _enum_problem("horizon", horizon, ("", *ALL_HORIZONS, "null")),
        )
        if problem
    ]
    if depends_on is None:
        problems.append("depends_on must be a list of task ids like [1, 2]")
    if requirement_ids is None:
        problems.append("requirement_ids must be a list like [PRD-3.1]")
    if problems or depends_on is None or requirement_ids is None:
        return "; ".join(problems)
    pr_group = cells.get("pr_group")
    if pr_group is not None:
        pr_group = pr_group.strip("` ")
        pr_group = "" if pr_group == "null" else pr_group
    return Row(task_id, status, depends_on, requirement_ids, kind, horizon, pr_group)


def _row_id(row: Cells, cells: Mapping[str, str] | None, table: Table) -> int | str:
    """The task id of a row, or what is wrong with it."""
    if cells is None:
        return f"has {len(row)} cells instead of {len(table.header)}"
    id_cell = cells["id"].strip("`")
    if _TASK_ID_RE.fullmatch(id_cell) is None:
        return f"has no task id, got {show_value(id_cell)}"
    return int(id_cell, 10)


def _read_rows(table: Table, file_name: str) -> Summary:
    rows: dict[int, Row] = {}
    bad_ids: set[int] = set()
    findings: list[Stopped] = []
    lost_ids = False
    for position, row in enumerate(table.rows, start=1):
        cells = row_cells(table, row)
        task_id = _row_id(row, cells, table)
        if cells is None or isinstance(task_id, str):
            lost_ids = True
            message = f"row {position} of {file_name} {task_id}"
            findings.append(Stopped(None, message))
            continue
        parsed = _parse_row(cells, task_id)
        if task_id in rows or task_id in bad_ids:
            bad_ids.add(task_id)
            findings.append(Stopped(task_id, f"has more than one row in {file_name}"))
        elif isinstance(parsed, str):
            bad_ids.add(task_id)
            findings.append(Stopped(task_id, f"row in {file_name}: {parsed}"))
        else:
            rows[task_id] = parsed
    return Summary(tuple(rows.values()), frozenset(bad_ids), tuple(findings), lost_ids)


def read_summary(path: Path) -> Summary:
    """The rows of the task table; no table, or no row in it, is a finding."""
    if not path.is_file():
        return Summary(
            findings=(no_file(path, PREPARE_HINT),), lost_ids=is_other_than_file(path)
        )
    text, problem = read_text(path)
    if problem is not None:
        unread = Stopped(None, f"{path.name} cannot be read: {problem}")
        return Summary(findings=(unread,), lost_ids=True)
    found = tables_with(text, _COLUMNS)
    if len(found) > 1:
        many = Stopped(None, f"{path.name} has {len(found)} task tables, expected one")
        return Summary(findings=(many,), lost_ids=True)
    if not found or not found[0].rows:
        empty = Stopped(
            None, f"{path.name} has no task table with rows: {PREPARE_HINT}"
        )
        return Summary(findings=(empty,), lost_ids=True)
    return _read_rows(found[0], path.name)
