"""The tasks of one slice: the rows of its summary together with its task files.

Whatever cannot be read becomes a finding; nothing is skipped without one.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from .constants import TASK_SUMMARY_NAME
from .delivery_findings import (
    PREPARE_HINT,
    Finding,
    Stopped,
    Unchecked,
    shown_path,
)
from .delivery_summary import Ids, Names, Row, read_summary
from .delivery_task_file import TaskFile, read_task_file

_TASK_FILE_RE = re.compile(r"(?P<id>\d{4,9})\.md", re.ASCII)


@dataclass(frozen=True)
class Task:
    """A task that counts for the plan: a row, a file, or both."""

    id: int
    row: Row | None
    file: TaskFile | None

    @property
    def kind(self) -> str | None:
        return (self.file and self.file.kind) or (self.row and self.row.kind) or None

    @property
    def requirement_ids(self) -> Names:
        source = self.row or self.file
        return (source and source.requirement_ids) or ()

    @property
    def is_started(self) -> bool:
        is_done = self.row is not None and self.row.status == "done"
        return is_done or (self.file is not None and self.file.is_started)


@dataclass(frozen=True)
class SliceTasks:
    """What is known about the tasks of one slice.

    A summary without a usable row gives no ``tasks``: there is no plan to check.
    """

    tasks: tuple[Task, ...] = ()  # rows in build order, then files without a row
    depends_on: Mapping[int, Ids | None] = field(default_factory=dict)  # every id
    findings: tuple[Finding, ...] = ()
    lost_ids: bool = False  # there are task ids that could not be read
    lost_requirements: bool = False  # some task may deliver more than is known


def _task_paths(folder: Path) -> tuple[dict[int, Path], list[Stopped]]:
    """Task id -> file. Plan and review sidecars have other names."""
    if not folder.is_dir():
        return {}, []
    try:
        names = sorted(path.name for path in folder.iterdir() if path.is_file())
    except OSError as exc:
        return {}, [Stopped(None, f"{folder.name} cannot be listed: {exc}")]
    paths: dict[int, Path] = {}
    findings: list[Stopped] = []
    for name in names:
        match = _TASK_FILE_RE.fullmatch(name)
        if match is None:
            continue
        task_id = int(match["id"], 10)
        if task_id in paths:
            other = paths[task_id].name
            findings.append(Stopped(task_id, f"has two files: {other} and {name}"))
        else:
            paths[task_id] = folder / name
    return paths, findings


def _show_list(values: Ids | Names) -> str:
    return f"[{', '.join(str(value) for value in values)}]"


def _differences(row: Row, file: TaskFile) -> Iterator[str]:
    """The fields that the row and the file both give, with different values."""
    if file.depends_on is not None and set(row.depends_on) != set(file.depends_on):
        yield (
            f"depends_on is {_show_list(row.depends_on)} in the row and "
            f"{_show_list(file.depends_on)} in the file"
        )
    if file.requirement_ids is not None and set(row.requirement_ids) != set(
        file.requirement_ids
    ):
        yield (
            f"requirement_ids is {_show_list(row.requirement_ids)} in the row and "
            f"{_show_list(file.requirement_ids)} in the file"
        )
    # An empty kind or horizon says nothing; an empty pr_group says "none".
    pr_group = None if row.pr_group is None else row.pr_group or "null"
    for name, in_row, in_file in (
        ("kind", row.kind, file.kind),
        ("horizon", row.horizon, file.horizon),
        ("pr_group", pr_group, file.pr_group),
    ):
        if in_row and name not in file.problems and in_row != (in_file or "null"):
            yield f"{name} is {in_row} in the row and {in_file or 'null'} in the file"


def _file_findings(task_id: int, file: TaskFile, row: Row | None) -> Iterator[Finding]:
    for problem in file.problems.values():
        yield Stopped(task_id, f"frontmatter: {problem}")
    if row is not None:
        for difference in _differences(row, file):
            yield Stopped(task_id, f"{difference}: make them equal")
    if file.is_old_format:
        yield Unchecked(
            task_id,
            "written before tasks had a kind: only its dependencies and "
            "requirements are checked",
        )


def _task_of_row(
    row: Row, path: Path | None, folder: Path
) -> tuple[Task, list[Finding]]:
    if row.status == "outlined":
        message = f"is not written yet, its row is outlined: {PREPARE_HINT}"
        return Task(row.id, row, None), [Stopped(row.id, message)]
    if path is None:
        missing = shown_path(folder / f"{row.id:04d}.md")
        message = f"its row is {row.status}, but {missing} does not exist"
        return Task(row.id, row, None), [Stopped(row.id, message)]
    file = read_task_file(path, row.id)
    if isinstance(file, str):
        return Task(row.id, row, None), [Stopped(row.id, f"{path.name} {file}")]
    return Task(row.id, row, file), list(_file_findings(row.id, file, row))


def _read_files_without_row(
    paths: Mapping[int, Path], bad_ids: frozenset[int]
) -> SliceTasks:
    """Files that no row names; ``bad_ids`` have a row that cannot be used."""
    tasks: list[Task] = []
    depends_on: dict[int, Ids | None] = {}
    findings: list[Finding] = []
    lost_requirements = False
    for task_id, path in sorted(paths.items()):
        file = read_task_file(path, task_id)
        if isinstance(file, str):
            findings.append(Stopped(task_id, f"{path.name} {file}"))
            depends_on[task_id] = None
            lost_requirements = True
            continue
        is_known = "depends_on" not in file.problems
        depends_on[task_id] = (file.depends_on or ()) if is_known else None
        if task_id not in bad_ids and not (file.is_started or file.is_written):
            message = (
                f"{path.name} is a stub without a row in {TASK_SUMMARY_NAME}: set "
                f"prepare_status to l1 there, then {PREPARE_HINT}"
            )
            findings.append(Stopped(task_id, message))
            continue
        tasks.append(Task(task_id, None, file))
        findings.extend(_file_findings(task_id, file, None))
        lost_requirements |= "requirement_ids" in file.problems
    return SliceTasks(
        tasks=tuple(tasks),
        depends_on=depends_on,
        findings=tuple(findings),
        lost_requirements=lost_requirements,
    )


def read_slice_tasks(folder: Path) -> SliceTasks:
    """Read ``docs/rr/tasks/{slice_id}/``."""
    summary = read_summary(folder / TASK_SUMMARY_NAME)
    paths, path_findings = _task_paths(folder)
    with_row = {row.id for row in summary.rows}
    loose = _read_files_without_row(
        {task_id: path for task_id, path in paths.items() if task_id not in with_row},
        summary.bad_ids,
    )
    depends_on = {
        **dict.fromkeys(summary.bad_ids),
        **loose.depends_on,
        **{row.id: row.depends_on for row in summary.rows},
    }
    lost_ids = summary.lost_ids or bool(path_findings)
    if not summary.rows:
        return SliceTasks((), depends_on, summary.findings, lost_ids)
    read = [_task_of_row(row, paths.get(row.id), folder) for row in summary.rows]
    row_findings = [finding for _, found in read for finding in found]
    return SliceTasks(
        tasks=(*(task for task, _ in read), *loose.tasks),
        depends_on=depends_on,
        findings=(*summary.findings, *path_findings, *row_findings, *loose.findings),
        lost_ids=lost_ids,
        lost_requirements=lost_ids or bool(summary.bad_ids) or loose.lost_requirements,
    )
