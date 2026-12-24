"""Check the delivery plan of one slice before anyone builds from it.

Reads ``docs/rr/slices/{slice_id}/`` and ``docs/rr/tasks/``. Codes, and the checks
that stay with the planner: ``skills/rr-planner/refs/check.md``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .brief_size import BriefSize, measure_brief
from .constants import (
    BRIEF_NAME,
    DECISIONS_NAME,
    FRONTMATTER_RE,
    HORIZONS_BY_POSTURE,
    SLICE_NAME,
    is_safe_slice_id,
)
from .delivery_content import (
    RISKY,
    Backlog,
    check_emits,
    check_experience,
    check_guardrails,
    check_open_decisions,
    check_stories,
    read_backlog,
)
from .delivery_findings import (
    BrokenRule,
    DeliveryCode,
    DeliveryReport,
    Finding,
    Stopped,
    no_file,
    shown_path,
    why_unreadable,
)
from .delivery_order import (
    check_cycles,
    check_depends,
    check_foundation_order,
    load_graph,
)
from .delivery_tasks import SliceTasks, Task, read_slice_tasks
from .markdown_text import without_comments
from .schema_check import show_value
from .workspace import (
    is_name_list,
    load_slice,
    rr_root,
    scalar_text,
    slices_dir,
    tasks_dir,
)
from .yaml_file import read_text

_BRIEF_TARGET_TOKENS = 4_000

type MeasureBrief = Callable[[Path], BriefSize | str]


@dataclass(frozen=True)
class _Kernel:
    """What this check needs of ``slice.yaml``."""

    track: str | None
    pins: Mapping[str, Any]

    @property
    def requirement_ids(self) -> tuple[str, ...]:
        """The pinned ids; empty when the pin is missing or not a list of ids."""
        pinned = self.pins.get("requirement_ids")
        names = pinned if is_name_list(pinned) else []
        return tuple(dict.fromkeys(name.strip() for name in names))


def _read_kernel(path: Path) -> _Kernel | Stopped:
    if not path.is_file():
        return no_file(path, "run `rr-requirements --freeze-slice`")
    payload, issues = load_slice(path, path.name)
    if payload is None:
        return Stopped(None, "; ".join(issue.message for issue in issues))
    pins = payload.get("pins")
    if not isinstance(pins, dict):
        return Stopped(None, f"{path.name} pins must be a mapping")
    return _Kernel(scalar_text(payload.get("track")), pins)


def _check_brief(path: Path, measure: MeasureBrief) -> Iterator[Finding]:
    if not path.is_file():
        reason = why_unreadable(path)
        if reason is not None:
            yield Stopped(None, reason)
            return
        message = f"{shown_path(path)} does not exist"
        yield BrokenRule(None, DeliveryCode.BRIEF_MISSING, message)
        return
    text, problem = read_text(path)
    if problem is not None:
        yield Stopped(None, f"{path.name} cannot be read: {problem}")
        return
    if not without_comments(FRONTMATTER_RE.sub("", text, count=1)).strip():
        yield BrokenRule(None, DeliveryCode.BRIEF_MISSING, f"{path.name} is empty")
        return
    size = measure(path)
    if isinstance(size, str):
        yield Stopped(None, f"{path.name} cannot be measured: {size}")
    elif size.tier != "ok":
        yield BrokenRule(
            None,
            DeliveryCode.BRIEF_OVER_BUDGET,
            f"{path.name} has {size.tokens} tokens, the target is "
            f"{_BRIEF_TARGET_TOKENS}",
        )


def _check_coverage(pinned: Sequence[str], own: SliceTasks) -> Iterator[BrokenRule]:
    if own.lost_requirements:  # its own error says which task cannot be read
        return
    delivered = {name for task in own.tasks for name in task.requirement_ids}
    for requirement in pinned:
        if requirement not in delivered:
            message = f"{requirement} is in the requirement_ids of no task"
            yield BrokenRule(None, DeliveryCode.REQUIREMENT_UNMAPPED, message)


def _posture(kernel: _Kernel, backlog: Backlog) -> str | Stopped:
    """The pinned posture, or the track's one when the kernel is older than the pin."""
    if "posture" in kernel.pins:
        pinned = kernel.pins["posture"]
        if isinstance(pinned, str) and pinned in HORIZONS_BY_POSTURE:
            return pinned
        expected = "|".join(HORIZONS_BY_POSTURE)
        message = f"pins.posture must be {expected}, got {show_value(pinned)}"
        return Stopped(None, f"{SLICE_NAME} {message}")
    unknown = f"{SLICE_NAME} has no pins.posture"
    if backlog.problem is not None:
        return Stopped(None, f"{unknown}, and {backlog.problem}")
    recorded = (backlog.postures or {}).get(kernel.track or "")
    if recorded is None:
        where = f"postures of {DECISIONS_NAME}"
        return Stopped(None, f"{unknown}, and track {kernel.track} is not in {where}")
    return recorded


def _check_risk(
    kernel: _Kernel, tasks: Sequence[Task], backlog: Backlog
) -> Iterator[Finding]:
    is_risky = any(task.file and task.file.risk in RISKY for task in tasks)
    if not is_risky and "posture" not in kernel.pins:
        return  # nothing depends on the posture
    posture = _posture(kernel, backlog)
    if isinstance(posture, Stopped):
        yield posture
    elif posture == "brownfield":
        yield from check_guardrails(tasks)


def _findings(docs: Path, slice_id: str, measure: MeasureBrief) -> Iterator[Finding]:
    if not is_safe_slice_id(slice_id):
        yield Stopped(None, f"{show_value(slice_id)} cannot be a slice id")
        return
    slice_dir = slices_dir(docs) / slice_id
    kernel = _read_kernel(slice_dir / SLICE_NAME)
    if isinstance(kernel, Stopped):
        yield kernel
        return
    if not kernel.requirement_ids:
        message = f"{SLICE_NAME} pins.requirement_ids must be a list with ids"
        yield Stopped(None, message)
    yield from _check_brief(slice_dir / BRIEF_NAME, measure)
    own = read_slice_tasks(tasks_dir(docs) / slice_id)
    yield from own.findings
    if not own.tasks:
        return
    graph = load_graph(tasks_dir(docs), slice_id, own)
    backlog = read_backlog(rr_root(docs))
    yield from check_depends(own.tasks, graph)
    yield from check_cycles(own.depends_on, graph)
    yield from _check_coverage(kernel.requirement_ids, own)
    yield from check_experience(own.tasks)
    yield from check_stories(own.tasks)
    yield from check_emits(own.tasks)
    yield from check_open_decisions(own.tasks, backlog)
    yield from _check_risk(kernel, own.tasks, backlog)
    yield from check_foundation_order(own.tasks, graph)


def check_delivery_plan(
    docs: Path, slice_id: str, *, measure: MeasureBrief = measure_brief
) -> DeliveryReport:
    """Every broken rule of the plan, and whatever kept a rule from being checked."""
    return DeliveryReport.of(_findings(docs, slice_id, measure))
