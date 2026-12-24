"""What the delivery plan check can say, and the report it prints."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from .constants import RR_DIR

PREPARE_HINT = "run `rr-planner --prepare`"


class DeliveryCode(StrEnum):
    """The broken rules. ``skills/rr-planner/refs/check.md`` explains each."""

    UNKNOWN_DEPENDS = "unknown_depends"
    DAG_CYCLE = "dag_cycle"
    REQUIREMENT_UNMAPPED = "requirement_unmapped"
    BRIEF_MISSING = "brief_missing"
    BRIEF_OVER_BUDGET = "brief_over_budget"
    UI_TASK_MISSING_EXPERIENCE = "ui_task_missing_experience"
    UI_TASK_MISSING_STORIES = "ui_task_missing_stories"
    KPI_TASK_MISSING_EMITS = "kpi_task_missing_emits"
    DECISION_OPEN_BEFORE_DUE = "decision_open_before_due"
    GUARDRAILS_MISSING = "guardrails_missing"
    FOUNDATION_AFTER_UI = "foundation_after_ui"


@dataclass(frozen=True)
class BrokenRule:
    """A rule that the plan breaks."""

    task: int | None
    code: DeliveryCode
    message: str


@dataclass(frozen=True)
class Stopped:
    """What kept a rule from being checked."""

    task: int | None
    message: str


@dataclass(frozen=True)
class Unchecked:
    """A task in a format that the newer rules cannot read."""

    task: int
    message: str


type Finding = BrokenRule | Stopped | Unchecked


def shown_path(path: Path) -> str:
    """A path under ``docs/rr/`` from the docs folder on, whatever that is called."""
    rr = next(folder for folder in path.parents if folder.name == RR_DIR)
    return str(path.relative_to(rr.parent.parent))


def why_unreadable(path: Path) -> str | None:
    """Why something that is no file cannot be read; None: there is nothing."""
    try:
        path.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:  # no permission for its folder
        return f"{shown_path(path)} cannot be read: {exc.strerror}"
    return f"{shown_path(path)} is not a file"


def no_file(path: Path, hint: str) -> Stopped:
    """Why there is no file to read, with the hint when it was never written."""
    problem = why_unreadable(path)
    return Stopped(None, problem or f"{shown_path(path)} does not exist: {hint}")


@dataclass(frozen=True)
class DeliveryReport:
    issues: tuple[BrokenRule, ...]
    errors: tuple[Stopped, ...]
    unchecked: tuple[Unchecked, ...]

    @classmethod
    def of(cls, findings: Iterable[Finding]) -> DeliveryReport:
        """Findings about the whole slice first, then by task id."""
        ordered = sorted(findings, key=lambda finding: finding.task or 0)
        return cls(
            issues=tuple(f for f in ordered if isinstance(f, BrokenRule)),
            errors=tuple(f for f in ordered if isinstance(f, Stopped)),
            unchecked=tuple(f for f in ordered if isinstance(f, Unchecked)),
        )

    @property
    def ok(self) -> bool:
        return not (self.issues or self.errors or self.unchecked)

    def to_json(self) -> str:
        report = {
            "ok": self.ok,
            "issues": [
                {"task": issue.task, "code": issue.code, "message": issue.message}
                for issue in self.issues
            ],
            "errors": [_note(error) for error in self.errors],
            "unchecked": [_note(entry) for entry in self.unchecked],
        }
        return json.dumps(report, indent=2)


def _note(finding: Stopped | Unchecked) -> dict[str, object]:
    return {"task": finding.task, "message": finding.message}
