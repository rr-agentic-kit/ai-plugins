"""Delivery plan check: one plan per issue code, near misses, bad input, output."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import validate_planning_script as vp
from helpers import SCRIPTS_DIR
from helpers.schema_files import UNPARSEABLE_YAML
from validate_planning_script.brief_size import BriefSize, measure_brief
from validate_planning_script.constants import BUILDER_STAGES

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "delivery_plan"
SKILLS = SCRIPTS_DIR.parent / "skills"
CHECK_REF = SKILLS / "rr-planner" / "refs" / "check.md"
MINT_REF = SKILLS / "rr-planner" / "refs" / "mint.md"
PLANNER_SKILL = SKILLS / "rr-planner" / "SKILL.md"
PLANNER_INPUT = SKILLS / "rr-planner" / "refs" / "input-resolution.md"
TASK_TEMPLATE = SKILLS / "s-prepare" / "refs" / "task-template.md"
BUILDER_PIPELINE = SKILLS / "rr-builder" / "refs" / "slice-pipeline.md"
SLICE = "slice-001"

type Report = dict[str, Any]


class Plan:
    """A copy of the clean plan that a test changes."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.rr = root / "docs" / "rr"
        self.decisions = self.rr / "decisions.yaml"
        self.kernel = self.rr / "slices" / SLICE / "slice.yaml"
        self.brief = self.rr / "slices" / SLICE / "brief.md"
        self.summary = self.rr / "tasks" / SLICE / "task-summary.md"

    def task(self, task_id: int, slice_id: str = SLICE) -> Path:
        return self.rr / "tasks" / slice_id / f"{task_id:04d}.md"

    def edit(self, path: Path, old: str, new: str) -> None:
        text = path.read_text("utf-8")
        assert text.count(old) == 1, f"{old!r} is {text.count(old)} times in {path}"
        path.write_text(text.replace(old, new), "utf-8")

    def set_field(self, task_id: int, field: str, value: str | None) -> None:
        """Set one frontmatter line of a task; None removes it."""
        path = self.task(task_id)
        line = "" if value is None else f"{field}: {value}\n"
        text, count = re.subn(
            rf"^{field}: .*\n", line, path.read_text("utf-8"), count=1, flags=re.M
        )
        assert count == 1
        path.write_text(text, "utf-8")

    def set_section(self, task_id: int, name: str, body: str) -> None:
        path = self.task(task_id)
        text, count = re.subn(
            rf"^## {re.escape(name)}\n.*?(?=^## |\Z)",
            lambda _: f"## {name}\n\n{body}\n\n",
            path.read_text("utf-8"),
            flags=re.M | re.S,
        )
        assert count == 1
        path.write_text(text, "utf-8")

    def drop_row(self, task_id: int) -> None:
        lines = self.summary.read_text("utf-8").splitlines(keepends=True)
        kept = [line for line in lines if not line.startswith(f"| {task_id} |")]
        assert len(kept) == len(lines) - 1
        self.summary.write_text("".join(kept), "utf-8")

    def add_row(self, row: str) -> None:
        """Add a row at the end of the task table."""
        self.edit(self.summary, "\n\n## PR map", f"\n{row}\n\n## PR map")

    def add_slice(self, slice_id: str, *rows: str) -> None:
        """Another slice that has a summary with ``rows`` and no task files."""
        folder = self.rr / "tasks" / slice_id
        folder.mkdir()
        header = "| id | title | depends_on | requirement_ids | status |\n"
        table = header + "|----|---|---|---|---|\n" + "".join(f"{r}\n" for r in rows)
        (folder / "task-summary.md").write_text(table, "utf-8")

    def check(self, slice_id: str = SLICE) -> Report:
        report = vp.check_delivery_plan(
            self.root / "docs", slice_id, measure=lambda _: BriefSize(900, "ok")
        )
        parsed: Report = json.loads(report.to_json())
        return parsed


@pytest.fixture
def plan(tmp_path: Path) -> Plan:
    shutil.copytree(FIXTURES / "clean", tmp_path, dirs_exist_ok=True)
    return Plan(tmp_path)


def _issues(report: Report) -> list[tuple[int | None, str]]:
    """Task and code of each issue, when nothing else is wrong."""
    assert report["errors"] == []
    assert report["unchecked"] == []
    return [(issue["task"], issue["code"]) for issue in report["issues"]]


def _errors(report: Report) -> list[tuple[int | None, str]]:
    """Task and message of each error, when nothing else is wrong."""
    assert report["issues"] == []
    assert report["unchecked"] == []
    return [(error["task"], error["message"]) for error in report["errors"]]


def _issue_codes(report: Report) -> list[tuple[int | None, str]]:
    """Task and code of each issue, whatever else is wrong."""
    return [(issue["task"], issue["code"]) for issue in report["issues"]]


def _assert_one_error(report: Report, task: int | None, *parts: str) -> None:
    [(found_task, message)] = _errors(report)
    assert found_task == task
    for part in parts:
        assert part in message


CLEAN: Report = {"ok": True, "issues": [], "errors": [], "unchecked": []}

# --- one plan per code

# code -> (task, message) of its overlay in fixtures/delivery_plan/{code}/
OVERLAYS: dict[str, tuple[int | None, str]] = {
    "unknown_depends": (
        3,
        "depends_on 99 has no file and no row under docs/rr/tasks/",
    ),
    "dag_cycle": (2, "depends_on goes in a circle: 2 -> 3 -> 2"),
    "requirement_unmapped": (None, "PRD-3.3 is in the requirement_ids of no task"),
    "ui_task_missing_experience": (
        2,
        "section Experience lacks States and cites ux-flow.md without an #eac- anchor",
    ),
    "ui_task_missing_stories": (
        2,
        "section Stories has 1 bullet(s) without a `Level/Component/State` name",
    ),
    "kpi_task_missing_emits": (
        2,
        "section Emits has no complete row for kpi-repeat-guardrail",
    ),
    "decision_open_before_due": (
        2,
        "dec-002 is open and due B1; the task has horizon B1",
    ),
    "guardrails_missing": (
        3,
        "risk medium on brownfield: section Guardrails lacks Kill switch (none "
        "needs a reason), Rollback",
    ),
    "foundation_after_ui": (1, "comes after tasks that need it: 2"),
}
BRIEF_CODES = {"brief_missing", "brief_over_budget"}  # tests of their own


def test_clean_plan_is_ok(plan: Plan):
    assert plan.check() == CLEAN


@pytest.mark.parametrize("code", OVERLAYS)
def test_overlay_breaks_exactly_its_rule(plan: Plan, code: str):
    shutil.copytree(FIXTURES / code, plan.root, dirs_exist_ok=True)
    task, message = OVERLAYS[code]
    assert plan.check() == {
        "ok": False,
        "issues": [{"task": task, "code": code, "message": message}],
        "errors": [],
        "unchecked": [],
    }


def test_every_code_has_a_plan_that_breaks_it():
    assert OVERLAYS.keys() | BRIEF_CODES == set(vp.DeliveryCode)


def test_check_ref_lists_exactly_the_codes():
    codes = CHECK_REF.read_text("utf-8").partition("\n## Codes\n")[2]
    codes = codes.partition("\n## ")[0]
    rows = re.findall(r"^\| `([a-z_]+)` \|", codes, re.M)
    assert sorted(rows) == sorted(vp.DeliveryCode)


# --- brief


def test_missing_brief(plan: Plan):
    plan.brief.unlink()
    assert _issues(plan.check()) == [(None, "brief_missing")]


@pytest.mark.parametrize(
    "text", ["", " \n", "---\nslice_id: slice-001\n---\n\n", "<!--\nfill\n-->\n"]
)
def test_empty_brief_is_missing(plan: Plan, text: str):
    plan.brief.write_text(text, "utf-8")
    assert _issues(plan.check()) == [(None, "brief_missing")]


@pytest.mark.parametrize("tier", ["soft", "hard"])
def test_brief_over_budget_names_size_and_target(plan: Plan, tier: str):
    report = vp.check_delivery_plan(
        plan.root / "docs", SLICE, measure=lambda _: BriefSize(5123, tier)
    )
    [issue] = report.issues
    assert (issue.task, issue.code) == (None, "brief_over_budget")
    assert issue.message == "brief.md has 5123 tokens, the target is 4000"


def test_brief_is_measured_with_the_real_tokenizer(plan: Plan):
    with plan.brief.open("a", encoding="utf-8") as brief:
        brief.write("word " * 5200)
    report = vp.check_delivery_plan(plan.root / "docs", SLICE)
    assert [issue.code for issue in report.issues] == ["brief_over_budget"]
    assert report.errors == ()


def test_brief_that_cannot_be_measured_is_no_pass(plan: Plan):
    report = vp.check_delivery_plan(
        plan.root / "docs", SLICE, measure=lambda _: "tokenizer is missing"
    )
    assert not report.ok
    assert [error.message for error in report.errors] == [
        "brief.md cannot be measured: tokenizer is missing"
    ]


def test_measuring_reports_why_it_failed(tmp_path: Path):
    problem = measure_brief(tmp_path / "gone.md")
    assert isinstance(problem, str)
    assert "context_budget.sh exit 2" in problem
    assert "not a file" in problem


@pytest.mark.parametrize(
    "failure",
    [subprocess.TimeoutExpired("sh", 120), FileNotFoundError("no such file: sh")],
    ids=["timeout", "cannot start"],
)
def test_tokenizer_that_does_not_run_is_an_error(
    plan: Plan, monkeypatch: pytest.MonkeyPatch, failure: Exception
):
    def fail(*_args: object, **_kwargs: object) -> None:
        raise failure

    monkeypatch.setattr(subprocess, "run", fail)
    report = vp.check_delivery_plan(plan.root / "docs", SLICE)
    _assert_one_error(
        json.loads(report.to_json()), None, "brief.md cannot be measured", str(failure)
    )


def test_only_the_last_line_of_a_traceback_is_shown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    result = subprocess.CompletedProcess(
        "sh", 1, "", "Traceback:\n  File x\nImportError: no yaml\n"
    )
    monkeypatch.setattr(subprocess, "run", lambda *_args, **_kwargs: result)
    problem = measure_brief(tmp_path / "brief.md")
    assert isinstance(problem, str)
    assert problem.endswith("ImportError: no yaml")
    assert "Traceback" not in problem


def test_brief_that_is_not_text_is_an_error(plan: Plan):
    plan.brief.write_bytes(b"\xff\xfe\xfa")
    _assert_one_error(plan.check(), None, "brief.md cannot be read")


# --- order of tasks

NEW_FOUNDATION_ROW = (
    "| 4 | Dialog | {deps} | [] | detailed | g2 | x | foundation | B2 |"
)


def _add_foundation(plan: Plan, depends_on: str = "[]") -> None:
    text = plan.task(1).read_text("utf-8")
    text = text.replace("id: 1\n", "id: 4\n", 1).replace("horizon: B1", "horizon: B2")
    text = text.replace("depends_on: []", f"depends_on: {depends_on}")
    text = text.replace("pr_group: g1", "pr_group: g2")
    plan.task(4).write_text(text, "utf-8")
    plan.add_row(NEW_FOUNDATION_ROW.format(deps=depends_on))


def _add_other(plan: Plan, task_id: int, depends_on: str) -> None:
    text = plan.task(3).read_text("utf-8").replace("id: 3\n", f"id: {task_id}\n", 1)
    text = text.replace("depends_on: [2]", f"depends_on: {depends_on}")
    plan.task(task_id).write_text(text, "utf-8")
    plan.add_row(
        f"| {task_id} | More | {depends_on} | [PRD-3.2] | detailed | g2 | x | other | B2 |"
    )


def _depend(plan: Plan, task_id: int, old: str, new: str) -> None:
    """Change depends_on in the row and in the file."""
    plan.set_field(task_id, "depends_on", new)
    text = plan.summary.read_text("utf-8")
    changed, count = re.subn(
        rf"^(\| {task_id} \|[^|]*\|) {re.escape(old)} \|",
        rf"\1 {new} |",
        text,
        flags=re.M,
    )
    assert count == 1
    plan.summary.write_text(changed, "utf-8")


def test_later_foundation_used_only_by_later_tasks_is_fine(plan: Plan):
    _add_foundation(plan)
    _add_other(plan, 5, "[4]")
    assert plan.check() == CLEAN


def test_foundation_that_nobody_uses_after_a_ui_task(plan: Plan):
    _add_foundation(plan)
    assert _issues(plan.check()) == [(4, "foundation_after_ui")]


def test_foundation_used_by_a_file_without_a_row_is_fine(plan: Plan):
    _add_foundation(plan)
    _add_other(plan, 5, "[4]")
    plan.drop_row(5)
    assert plan.check() == CLEAN


def test_foundation_that_an_earlier_task_needs_through_another(plan: Plan):
    _add_foundation(plan)
    _add_other(plan, 5, "[4]")
    _depend(plan, 3, "[2]", "[2, 5]")
    assert _issues(plan.check()) == [(4, "foundation_after_ui")]


def test_started_foundation_has_no_order_left_to_fix(plan: Plan):
    _add_foundation(plan)
    plan.set_field(4, "builder_stage", "build")
    assert plan.check() == CLEAN


def test_foundation_after_a_started_ui_task_is_fine(plan: Plan):
    _add_foundation(plan)
    plan.set_field(2, "builder_stage", "review")
    assert plan.check() == CLEAN


@pytest.mark.parametrize("reads_other_slices", [False, True])
def test_foundation_used_only_by_another_slice(plan: Plan, reads_other_slices: bool):
    plan.add_slice("slice-002", "| 90 | Old | [4] | [] | detailed |")
    plan.add_slice("slice-003", "| 91 | Old | [] | [] | done |")
    _add_foundation(plan)
    if reads_other_slices:  # they are read only for a dependency on one
        _depend(plan, 3, "[2]", "[2, 91]")
    assert _issues(plan.check()) == [(4, "foundation_after_ui")]


def test_foundation_used_through_another_slice(plan: Plan):
    plan.add_slice("slice-002", "| 90 | Old | [4] | [] | detailed |")
    _add_foundation(plan)
    _add_other(plan, 5, "[90]")
    assert plan.check() == CLEAN


def test_outlined_foundation_is_ordered_too(plan: Plan):
    _add_foundation(plan)
    _depend(plan, 3, "[2]", "[2, 4]")
    plan.task(4).unlink()
    text = plan.summary.read_text("utf-8")
    text = text.replace(
        "| Dialog | [] | [] | detailed", "| Dialog | [] | [] | outlined"
    )
    plan.summary.write_text(text, "utf-8")
    report = plan.check()
    assert _issue_codes(report) == [(4, "foundation_after_ui")]
    assert [error["task"] for error in report["errors"]] == [4]


def test_dependency_on_another_slice_is_known(plan: Plan):
    plan.add_slice("slice-000", "| 90 | Old work | [] | [PRD-1.1] | done |")
    _depend(plan, 3, "[2]", "[2, 90]")
    assert plan.check() == CLEAN


def test_dependency_on_a_file_without_a_row_is_known(plan: Plan):
    folder = plan.rr / "tasks" / "slice-000"
    folder.mkdir()
    (folder / "0090.md").write_text("---\nid: 90\n---\n", "utf-8")
    _depend(plan, 3, "[2]", "[2, 90]")
    assert plan.check() == CLEAN


def test_unknown_dependency_is_an_error_while_a_slice_is_unreadable(plan: Plan):
    plan.add_slice("slice-000", "| ? | Old work | [] | [PRD-1.1] | done |")
    _depend(plan, 3, "[2]", "[2, 90]")
    _assert_one_error(plan.check(), 3, "depends_on 90", "slice-000")


TASK_TABLE = "| id | depends_on | requirement_ids | status |\n|--|--|--|--|\n"


@pytest.mark.parametrize(
    "summary",
    [
        b"\xff\xfe\xfa",
        b"# Tasks\n",
        f"{TASK_TABLE}| 90 | [] | [] | done |\n\ntext\n\n{TASK_TABLE}".encode(),
    ],
    ids=["not text", "no table", "two tables"],
)
def test_unknown_dependency_and_an_unreadable_summary(plan: Plan, summary: bytes):
    plan.add_slice("slice-000")
    (plan.rr / "tasks" / "slice-000" / "task-summary.md").write_bytes(summary)
    _depend(plan, 3, "[2]", "[2, 91]")
    _assert_one_error(plan.check(), 3, "depends_on 91", "slice-000")


def test_unknown_dependency_and_two_files_for_one_task(plan: Plan):
    folder = plan.rr / "tasks" / "slice-000"
    folder.mkdir()
    for name in ("0090.md", "00090.md"):
        (folder / name).write_text("---\nid: 90\n---\n", "utf-8")
    _depend(plan, 3, "[2]", "[2, 91]")
    _assert_one_error(plan.check(), 3, "depends_on 91", "slice-000")


def test_unknown_dependency_and_slices_that_cannot_be_listed(
    plan: Plan, monkeypatch: pytest.MonkeyPatch
):
    _depend(plan, 3, "[2]", "[2, 91]")
    tasks_root = plan.summary.parents[1]
    listing = Path.iterdir

    def iterdir(path: Path):
        if path == tasks_root:
            raise PermissionError(path)
        return listing(path)

    monkeypatch.setattr(Path, "iterdir", iterdir)
    _assert_one_error(plan.check(), 3, "depends_on 91")


def test_unknown_dependency_and_a_folder_in_place_of_a_summary(plan: Plan):
    (plan.rr / "tasks" / "slice-000" / "task-summary.md").mkdir(parents=True)
    _depend(plan, 3, "[2]", "[2, 91]")
    _assert_one_error(plan.check(), 3, "depends_on 91", "slice-000")


def test_folder_without_a_summary_hides_nothing(plan: Plan):
    folder = plan.rr / "tasks" / "slice-000"
    folder.mkdir()
    (folder / "0090.md").write_text("---\nid: 90\n---\n", "utf-8")
    _depend(plan, 3, "[2]", "[2, 91]")
    assert _issues(plan.check()) == [(3, "unknown_depends")]


def test_dependency_on_an_own_row_without_an_id(plan: Plan):
    plan.edit(plan.summary, "| 1 | Flag", "| ? | Flag")
    plan.task(1).unlink()
    report = plan.check()
    assert report["issues"] == []
    assert [error["task"] for error in report["errors"]] == [None, 2]
    assert "depends_on 1" in report["errors"][1]["message"]


def test_own_task_wins_over_the_same_id_in_another_slice(plan: Plan):
    plan.add_slice(
        "slice-000",
        "| 1 | Same id | [3] | [] | done |",
        "| 90 | Old | [] | [] | done |",
    )
    _depend(plan, 3, "[2]", "[2, 90]")
    assert plan.check() == CLEAN


def test_unreadable_task_of_another_slice_hides_a_cycle(plan: Plan):
    plan.add_slice("slice-000", "| 90 | Old work | what | [PRD-1.1] | done |")
    _depend(plan, 3, "[2]", "[2, 90]")
    _assert_one_error(plan.check(), None, "task 90", "cycle")


def test_wrong_dependencies_in_another_slice_hide_a_cycle(plan: Plan):
    folder = plan.rr / "tasks" / "slice-000"
    folder.mkdir()
    (folder / "0090.md").write_text("---\nid: 90\ndepends_on: what\n---\n", "utf-8")
    _depend(plan, 3, "[2]", "[2, 90]")
    _assert_one_error(plan.check(), None, "task 90", "cycle")


def test_other_slices_do_not_matter_without_a_dependency(plan: Plan):
    plan.add_slice("slice-000", "| ? | Old work | [] | [PRD-1.1] | done |")
    assert plan.check() == CLEAN


def test_cycle_through_another_slice(plan: Plan):
    plan.add_slice("slice-000", "| 90 | Old work | [3] | [PRD-1.1] | detailed |")
    _depend(plan, 3, "[2]", "[2, 90]")
    report = plan.check()
    assert _issues(report) == [(3, "dag_cycle")]
    assert report["issues"][0]["message"].endswith(": 3 -> 90 -> 3")


def test_cycle_names_a_task_of_this_slice(plan: Plan):
    _add_other(plan, 5, "[2]")
    plan.add_slice("slice-000", "| 4 | Old work | [5] | [] | detailed |")
    _depend(plan, 5, "[2]", "[2, 4]")
    assert _issues(plan.check()) == [(5, "dag_cycle")]


def test_task_that_depends_on_itself(plan: Plan):
    _depend(plan, 3, "[2]", "[2, 3]")
    report = plan.check()
    assert _issues(report) == [(3, "dag_cycle")]
    assert report["issues"][0]["message"].endswith(": 3 -> 3")


def test_separate_cycles_are_separate_issues(plan: Plan):
    plan.add_slice(
        "slice-000",
        "| 90 | A | [91] | [] | detailed |",
        "| 91 | B | [90] | [] | detailed |",
    )
    _depend(plan, 3, "[2]", "[2, 3, 90]")
    report = plan.check()
    assert _issues(report) == [(3, "dag_cycle"), (90, "dag_cycle")]


def test_long_dependency_chain_needs_no_recursion(plan: Plan):
    rows = [f"| {i} | T | [{i + 1}] | [] | done |" for i in range(100, 3100)]
    plan.add_slice("slice-000", *rows, "| 3100 | T | [3] | [] | done |")
    _depend(plan, 3, "[2]", "[2, 100]")
    assert _issues(plan.check()) == [(3, "dag_cycle")]


# --- what a task has to say


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("", "section Experience is empty, and a ui task needs it"),
        ("n/a: later", "section Experience is n/a, and a ui task needs it"),
        ("<!-- fill -->", "section Experience is empty, and a ui task needs it"),
        (
            "- **Flow:** …\n- **Screens:**\n- **States:** n/a",
            "section Experience lacks Flow, Screens, States, Copy",
        ),
        (
            "```\n- **Flow:** a\n- **Screens:** b\n- **States:** c\n- **Copy:** d\n```",
            "section Experience lacks Flow, Screens, States, Copy",
        ),
    ],
)
def test_experience_without_content(plan: Plan, body: str, expected: str):
    plan.set_section(2, "Experience", body)
    report = plan.check()
    assert _issues(report) == [(2, "ui_task_missing_experience")]
    assert report["issues"][0]["message"] == expected


@pytest.mark.parametrize("label", ["Flow", "Screens", "States"])
@pytest.mark.parametrize(
    "value", ["none", "`none`", "**none**", "`none`: not needed", "None yet"]
)
def test_only_copy_may_be_none(plan: Plan, label: str, value: str):
    lines = {"Flow": "pays", "Screens": "`a`", "States": "`b`", "Copy": "none"}
    lines[label] = value
    body = "\n".join(f"- **{name}:** {text}" for name, text in lines.items())
    plan.set_section(2, "Experience", body)
    report = plan.check()
    assert _issues(report) == [(2, "ui_task_missing_experience")]
    assert report["issues"][0]["message"] == f"section Experience lacks {label}"


@pytest.mark.parametrize(
    "value",
    ["`<Checkout>`", "`todo`", "todo, settings", "`none`, `filled`", "None selected"],
)
@pytest.mark.parametrize("label", ["Screens", "States"])
def test_name_that_looks_like_nothing_is_content(plan: Plan, label: str, value: str):
    text = plan.task(2).read_text("utf-8")
    text = re.sub(rf"(\*\*{label}:\*\*) .*", rf"\1 {value}", text)
    plan.task(2).write_text(text, "utf-8")
    assert plan.check() == CLEAN


def test_event_named_like_a_placeholder(plan: Plan):
    plan.edit(plan.task(2), "| checkout_started |", "| `todo` |")
    assert plan.check() == CLEAN


def test_fence_shown_inside_a_code_block(plan: Plan):
    block = "```markdown\n1. run\n\n    ```sh\n    npm test\n    ```\n```"
    plan.set_section(2, "Goal", block)
    assert plan.check() == CLEAN


def test_commented_section_is_missing(plan: Plan):
    text = plan.task(2).read_text("utf-8")
    text = re.sub(
        r"^## Stories\n.*?(?=^## Guardrails)",
        lambda match: f"<!--\n{match[0]}-->\n\n",
        text,
        flags=re.M | re.S,
    )
    plan.task(2).write_text(text, "utf-8")
    report = plan.check()
    assert _issues(report) == [(2, "ui_task_missing_stories")]
    assert report["issues"][0]["message"] == "has no section Stories"


def test_flow_in_prose_needs_no_anchor(plan: Plan):
    body = (
        "- **Flow:** the guest opens the form and pays, in `src/checkout.tsx`\n"
        "- **Screens:** `checkout`\n- **States:** `filled`\n- **Copy:** `none`"
    )
    plan.set_section(2, "Experience", body)
    assert plan.check() == CLEAN


def test_flow_may_be_a_nested_list(plan: Plan):
    body = (
        "- **Flow:**\n  - `ux-flow.md#flow` step 2\n  - `ux-flow.md#eac-pay`\n"
        "- **Screens:** `checkout`\n- **States:** `filled`\n- **Copy:** none"
    )
    plan.set_section(2, "Experience", body)
    assert plan.check() == CLEAN


def test_example_of_the_task_template_passes(plan: Plan):
    example = re.search(
        r"^```markdown\n(## Experience\n.*?)^```",
        TASK_TEMPLATE.read_text("utf-8"),
        re.M | re.S,
    )
    assert example is not None
    text = plan.task(2).read_text("utf-8")
    text = re.sub(
        r"^## Experience\n.*?(?=^## Steps)",
        lambda _: example[1] + "\n",
        text,
        flags=re.M | re.S,
    )
    assert "`Pattern/PaymentForm/Offline`" in text
    plan.task(2).write_text(text, "utf-8")
    assert plan.check() == CLEAN


# --- one task minted on its own


def _mint_example() -> tuple[str, str, str]:
    """Task row, Kept list and PR map row of the example in mint.md."""
    example = re.search(
        r"^```markdown\n(\| 12 .*?)\n\n(\*\*Kept:\*\*\n.*?)\n\n(\| g3 .*?)\n```",
        MINT_REF.read_text("utf-8"),
        re.M | re.S,
    )
    assert example is not None
    return example[1], example[2], example[3]


def _write_minted_task(plan: Plan) -> None:
    """Task 12 of the example, with the sections of task 3."""
    shutil.copy(plan.task(3), plan.task(12))
    plan.edit(plan.task(12), "id: 3\n", "id: 12\n")
    plan.set_field(12, "requirement_ids", "[]")
    plan.set_field(12, "depends_on", "[3]")
    plan.set_field(12, "pr_group", "g3")


def test_example_of_a_minted_task_passes(plan: Plan):
    row, kept, group = _mint_example()
    _write_minted_task(plan)
    plan.edit(plan.summary, "\n\n## PR map", f"\n{row}\n\n{kept}\n\n## PR map")
    plan.edit(plan.summary, "| g2 | [3] | |\n", f"| g2 | [3] | |\n{group}\n")
    assert plan.check() == CLEAN


def test_minted_task_passes_before_the_slice_is_prepared(plan: Plan):
    """The findings are about the rest of the slice, none about the task."""
    row, _, _ = _mint_example()
    _write_minted_task(plan)
    plan.set_field(12, "depends_on", "[]")
    for task_id in (1, 2, 3):
        plan.drop_row(task_id)
        plan.task(task_id).unlink()
    plan.add_row(row.replace("| [3] |", "| [] |"))
    plan.edit(plan.summary, "prepare_status: complete", "prepare_status: l1")
    plan.brief.unlink()
    issues = _issues(plan.check())
    assert {code for _, code in issues} == {"brief_missing", "requirement_unmapped"}
    assert {task for task, _ in issues} == {None}


def _section(path: Path, heading: str) -> str:
    """Text of a second-level section, up to the next one."""
    text = path.read_text("utf-8")
    return text.partition(f"\n## {heading}\n")[2].partition("\n## ")[0]


def _first_cells(table: str) -> str:
    return " ".join(re.findall(r"^\| ([^|]*) \|", table, re.M))


def test_every_action_of_the_planner_is_resolved():
    """SKILL.md, the signals and the payload know the same actions."""
    flag = re.compile(r"`--([a-z]+)`")
    actions = set(flag.findall(_first_cells(_section(PLANNER_SKILL, "Actions"))))
    signals = _section(PLANNER_INPUT, "Action").partition("\n| Selector |")[0]
    [values] = re.findall(r"^action: (.*)", _section(PLANNER_INPUT, "Payload"), re.M)
    assert set(flag.findall(_first_cells(signals))) == actions
    assert set(values.split(" | ")) == {"default", *actions}
    assert {"intake", "prepare", "feature", "adhoc", "protect", "replan"} <= actions


def test_ui_task_without_the_new_sections(plan: Plan):
    text = plan.task(2).read_text("utf-8")
    text = re.sub(r"^## Experience\n.*?(?=^## Emits)", "", text, flags=re.M | re.S)
    text = re.sub(r"^## Stories\n.*?(?=^## Guardrails)", "", text, flags=re.M | re.S)
    plan.task(2).write_text(text, "utf-8")
    assert _issues(plan.check()) == [
        (2, "ui_task_missing_experience"),
        (2, "ui_task_missing_stories"),
    ]


@pytest.mark.parametrize("body", ["", "n/a", "n/a:", "n/a: <reason>", "the form"])
def test_stories_without_content(plan: Plan, body: str):
    plan.set_section(2, "Stories", body)
    assert _issues(plan.check()) == [(2, "ui_task_missing_stories")]


@pytest.mark.parametrize(
    "bullet",
    [
        "`Form/Filled`",
        "`Pattern/Form/Filled/Dark`",
        "`Pattern/ /Filled`",
        "`Pattern/Form/`",
        "`Level/Component/State`",
        "`<Level>/<Component>/<State>`",
        "`src/checkout/form.tsx`",
        "Pattern/Form/Filled",
        "`Filled` on web/ios/android, colors from `tokens.css`",
        # The time of the first pattern for names was cubic in these two.
        pytest.param(f"`Filled`: {'a' * 180}/{'b' * 170}/{'c' * 300}`", id="long"),
        pytest.param("`" + "/".join(["w" * 5000] * 3), id="long, no end mark"),
        "a group\n  - without a name",
        "`src/checkout/form.stories.ts`",
        "`src/checkout/Form.svelte`",
    ],
)
def test_bullet_without_a_story_name(plan: Plan, bullet: str):
    plan.set_section(2, "Stories", f"- `Pattern/PaymentForm/Error`\n- {bullet}")
    report = plan.check()
    assert _issues(report) == [(2, "ui_task_missing_stories")]
    assert "has 1 bullet(s) without" in report["issues"][0]["message"]


@pytest.mark.parametrize(
    "body",
    [
        "- `Pattern/PaymentForm/Filled`\n  - card and amount\n  - no `address`",
        "- PaymentForm\n  - `Pattern/PaymentForm/Filled`\n  - `error`",
        "- `Pattern/Price/v2.0`",
        "- the `button` of `Pattern/PaymentForm/Filled`, in `form.tsx`",
    ],
)
def test_bullet_with_a_story_name(plan: Plan, body: str):
    plan.set_section(2, "Stories", body)
    assert plan.check() == CLEAN


def test_stories_not_applicable_with_a_reason(plan: Plan):
    plan.set_section(2, "Stories", "n/a: only the copy of an existing field changes")
    assert plan.check() == CLEAN


@pytest.mark.parametrize(
    "row",
    [
        "| | web client | kpi-guest-completion |",
        "| checkout_started | n/a | kpi-guest-completion |",
        "| none | none | kpi-guest-completion |",
        "| none | `none` | kpi-guest-completion |",
        "| none | none: later | kpi-guest-completion |",
        "| checkout_started | **none** | kpi-guest-completion |",
        "| checkout_started | `tbd` | kpi-guest-completion |",
        "| checkout_started | None yet | kpi-guest-completion |",
        "| checkout_started | kpi-guest-completion |",
    ],
)
def test_incomplete_emits_row_does_not_count(plan: Plan, row: str):
    table = f"| Event | Where | KPI |\n|---|---|---|\n{row}"
    plan.set_section(2, "Emits", table)
    report = plan.check()
    assert _issues(report) == [(2, "kpi_task_missing_emits")]
    assert report["issues"][0]["message"].endswith(
        "for kpi-guest-completion, kpi-repeat-guardrail"
    )


def test_one_event_can_feed_several_kpis(plan: Plan):
    table = (
        "| Event | Where | KPI |\n|---|---|---|\n"
        "| `checkout_started` | web | `kpi-guest-completion`, `kpi-repeat-guardrail` |"
    )
    plan.set_section(2, "Emits", table)
    assert plan.check() == CLEAN


@pytest.mark.parametrize("task_id", [2, 3], ids=["high", "medium"])
def test_guardrails_not_applicable_fail_on_a_risky_brownfield_task(
    plan: Plan, task_id: int
):
    plan.set_section(task_id, "Guardrails", "n/a: small change")
    assert _issues(plan.check()) == [(task_id, "guardrails_missing")]


def test_risky_task_without_the_guardrails_section(plan: Plan):
    plan.edit(plan.task(3), "## Guardrails\n", "")
    report = plan.check()
    assert _issues(report) == [(3, "guardrails_missing")]
    assert report["issues"][0]["message"].endswith("has no section Guardrails")


@pytest.mark.parametrize(
    ("value", "gap"),
    [
        (None, "Flag"),
        ("TBD.", "Flag"),
        ("TODO: later", "Flag"),
        ("none", "Flag (none needs a reason)"),
        ("`none`", "Flag (none needs a reason)"),
        ("none: TBD", "Flag (none needs a reason)"),
        ("none — it is small", "Flag (none needs a reason)"),
        ("none needed", "Flag (none needs a reason)"),
        ("None yet", "Flag (none needs a reason)"),
    ],
)
def test_flag_without_content(plan: Plan, value: str | None, gap: str):
    line = "" if value is None else f"- **Flag:** {value}\n"
    old = "- **Flag:** none: the mail is only sent for guest orders\n"
    plan.edit(plan.task(3), old, line)
    report = plan.check()
    assert _issues(report) == [(3, "guardrails_missing")]
    assert report["issues"][0]["message"].endswith(f"section Guardrails lacks {gap}")


@pytest.mark.parametrize(
    "value",
    [
        "None: mail for guests only",
        "`none`: mail for guests only",
        "none of the old orders change",
        "none-blocking switch `x`",
    ],
)
def test_flag_with_content(plan: Plan, value: str):
    plan.edit(plan.task(3), "none: the mail is only sent for guest orders", value)
    assert plan.check() == CLEAN


def test_unknown_label_does_not_fill_the_one_above(plan: Plan):
    text = plan.task(3).read_text("utf-8")
    text = re.sub(r"(\*\*Rollback:\*\*) .*", r"\1\n- **Owner:** the shop team", text)
    plan.task(3).write_text(text, "utf-8")
    report = plan.check()
    assert _issues(report) == [(3, "guardrails_missing")]
    assert report["issues"][0]["message"].endswith("lacks Rollback")


@pytest.mark.parametrize("label", ["Alert", "Rollback"])
def test_alert_and_rollback_cannot_be_none(plan: Plan, label: str):
    text = plan.task(3).read_text("utf-8")
    text = re.sub(rf"(\*\*{label}:\*\*) .*", r"\1 none: not needed", text)
    plan.task(3).write_text(text, "utf-8")
    report = plan.check()
    assert _issues(report) == [(3, "guardrails_missing")]
    assert f"{label} (it cannot be none)" in report["issues"][0]["message"]


@pytest.mark.parametrize(
    "value", ["**none**", "_none_: small", "**none:** small", "none selected", "`none`"]
)
def test_alert_that_is_none_in_other_words(plan: Plan, value: str):
    text = plan.task(3).read_text("utf-8")
    text = re.sub(r"(\*\*Alert:\*\*) .*", rf"\1 {value}", text)
    plan.task(3).write_text(text, "utf-8")
    report = plan.check()
    assert _issues(report) == [(3, "guardrails_missing")]
    assert "Alert (it cannot be none)" in report["issues"][0]["message"]


@pytest.mark.parametrize(
    ("rest", "code"),
    [
        ("\n  revert the release", None),
        ("\t- revert the release", None),
        ("\nSee the runbook.", "guardrails_missing"),
        ("\n### Notes\n\nSee the runbook.", "guardrails_missing"),
    ],
)
def test_text_after_an_empty_label(plan: Plan, rest: str, code: str | None):
    text = plan.task(3).read_text("utf-8")
    text = re.sub(r"(\*\*Rollback:\*\*) .*", lambda match: f"{match[1]}\n{rest}", text)
    plan.task(3).write_text(text, "utf-8")
    assert _issues(plan.check()) == ([(3, code)] if code else [])


def test_low_risk_needs_no_guardrails(plan: Plan):
    plan.set_section(3, "Guardrails", "n/a: nobody uses it yet")
    plan.set_field(3, "risk", "low")
    assert plan.check() == CLEAN


def test_greenfield_needs_no_guardrails(plan: Plan):
    plan.set_section(3, "Guardrails", "n/a: greenfield")
    plan.edit(plan.kernel, "posture: brownfield", "posture: greenfield")
    assert plan.check() == CLEAN


def test_kernel_without_posture_takes_the_recorded_one(plan: Plan):
    plan.edit(plan.kernel, "  posture: brownfield\n", "")
    assert plan.check() == CLEAN
    plan.set_section(3, "Guardrails", "n/a: small change")
    assert _issues(plan.check()) == [(3, "guardrails_missing")]


def test_unknown_posture_is_an_error_for_risky_tasks(plan: Plan):
    plan.edit(plan.kernel, "  posture: brownfield\n", "")
    plan.edit(plan.kernel, 'track: "0.1"', 'track: "0.2"')
    _assert_one_error(plan.check(), None, "pins.posture", "track 0.2")


def test_unusable_backlog_leaves_the_posture_unknown(plan: Plan):
    plan.edit(plan.kernel, "  posture: brownfield\n", "")
    plan.decisions.unlink()
    for task_id in (1, 2):
        plan.set_field(task_id, "decision_ids", "[]")
    _assert_one_error(plan.check(), None, "pins.posture", "decisions.yaml does not")


def test_unknown_posture_does_not_matter_without_risk(plan: Plan):
    plan.edit(plan.kernel, "  posture: brownfield\n", "")
    plan.edit(plan.kernel, 'track: "0.1"', 'track: "0.2"')
    plan.set_field(2, "risk", "low")
    plan.set_field(3, "risk", "low")
    assert plan.check() == CLEAN


@pytest.mark.parametrize("posture", ["bluefield", "null", "[brownfield]"])
def test_invalid_posture_has_no_fallback(plan: Plan, posture: str):
    plan.edit(plan.kernel, "posture: brownfield", f"posture: {posture}")
    for task_id in (2, 3):  # wrong in the kernel, whether or not a task needs it
        plan.set_field(task_id, "risk", "low")
    _assert_one_error(plan.check(), None, "pins.posture must be greenfield|brownfield")


# --- decisions


def _open_decision(plan: Plan, due: str = "B1") -> None:
    plan.edit(plan.decisions, "status: assumed", "status: open")
    plan.edit(plan.decisions, "due: B1", f"due: {due}")


def test_open_decision_that_is_due_later(plan: Plan):
    _open_decision(plan, due="B2")
    assert plan.check() == CLEAN


def test_open_decision_that_was_due_earlier(plan: Plan):
    _open_decision(plan, due="B0")
    assert _issues(plan.check()) == [(2, "decision_open_before_due")]


@pytest.mark.parametrize(
    ("field", "value"),
    [("builder_stage", "plan"), ("builder_stage", "delivered"), ("status", "done")],
)
def test_started_task_does_not_wait_for_a_decision(plan: Plan, field: str, value: str):
    _open_decision(plan)
    plan.set_field(2, field, value)
    assert plan.check() == CLEAN


def test_task_with_a_step_plan_is_started(plan: Plan):
    _open_decision(plan)
    plan.set_field(2, "status", "detailed\nstep_plan_done: true")
    assert plan.check() == CLEAN


def test_task_whose_step_flags_are_false_is_not_started(plan: Plan):
    """A task as the template and mint.md write it stays under the check."""
    _open_decision(plan)
    plan.set_field(2, "status", "detailed\nstep_index: 0\nstep_plan_done: false")
    assert _issues(plan.check()) == [(2, "decision_open_before_due")]


def test_row_that_is_done_is_started(plan: Plan):
    _open_decision(plan)
    plan.edit(plan.summary, "[PRD-3.1] | detailed", "[PRD-3.1] | done")
    assert plan.check() == CLEAN


def test_open_decision_of_another_horizon_set(plan: Plan):
    _open_decision(plan, due="H1")
    _assert_one_error(plan.check(), 2, "dec-002", "H1", "cannot be compared")


def test_open_decision_and_a_task_without_horizon(plan: Plan):
    _open_decision(plan)
    plan.set_field(2, "horizon", "null")
    plan.edit(plan.summary, "| ui | B1 |", "| ui | |")
    _assert_one_error(plan.check(), 2, "dec-002", "no horizon")


def test_decision_that_does_not_exist(plan: Plan):
    plan.set_field(3, "decision_ids", "[dec-099]")
    _assert_one_error(plan.check(), 3, "dec-099 is not in decisions.yaml")


@pytest.mark.parametrize("text", [None, "decisions: [", "version: 1\n"])
def test_unusable_backlog_is_one_error(plan: Plan, text: str | None):
    plan.decisions.unlink()
    if text is not None:
        plan.decisions.write_text(text, "utf-8")
    _assert_one_error(
        plan.check(), None, "decision_ids of tasks 1, 2", "decisions.yaml"
    )


# --- rows and files


@pytest.mark.parametrize(
    ("old", "new", "field"),
    [
        ("| [1] |", "| [] |", "depends_on"),
        ("| [PRD-3.1] |", "| [PRD-3.1, PRD-3.2] |", "requirement_ids"),
        ("| ui |", "| other |", "kind"),
        ("| ui | B1 |", "| ui | B2 |", "horizon"),
        (
            "[PRD-3.1] | detailed | g1 |",
            "[PRD-3.1] | detailed | g2 |",
            "pr_group",
        ),
        ("[PRD-3.1] | detailed | g1 |", "[PRD-3.1] | detailed | |", "pr_group"),
    ],
)
def test_row_and_file_that_differ(plan: Plan, old: str, new: str, field: str):
    plan.edit(plan.summary, old, new)
    _assert_one_error(plan.check(), 2, f"{field} is ")


def test_horizon_of_the_row_and_null_in_the_file(plan: Plan):
    plan.set_field(3, "horizon", "null")
    _assert_one_error(plan.check(), 3, "horizon is B2 in the row and null in the file")
    plan.edit(plan.summary, "| other | B2 |", "| other | null |")
    assert plan.check() == CLEAN


@pytest.mark.parametrize("cell", ["", "null", "`null`"])
@pytest.mark.parametrize("value", ["null", "''", None])
def test_task_without_a_pr_group(plan: Plan, cell: str, value: str | None):
    plan.edit(plan.summary, "detailed | g2 |", f"detailed | {cell} |")
    plan.set_field(3, "pr_group", value)
    assert plan.check() == CLEAN


def test_summary_without_a_pr_group_column(plan: Plan):
    plan.edit(plan.summary, "| status | pr_group |", "| status | group |")
    assert plan.check() == CLEAN


def test_kind_of_the_file_selects_the_rules(plan: Plan):
    plan.edit(plan.summary, "| ui | B1 |", "| other | B1 |")
    plan.set_section(2, "Stories", "")
    report = plan.check()
    assert _issue_codes(report) == [(2, "ui_task_missing_stories")]
    assert [error["task"] for error in report["errors"]] == [2]


def test_empty_kind_and_horizon_cells_say_nothing(plan: Plan):
    plan.edit(plan.summary, "| ui | B1 |", "| | |")
    assert plan.check() == CLEAN


def test_kind_of_the_file_decides_about_the_order(plan: Plan):
    _add_foundation(plan)
    plan.edit(plan.summary, "| x | foundation | B2 |", "| x | other | B2 |")
    report = plan.check()
    assert _issue_codes(report) == [(4, "foundation_after_ui")]
    assert [error["task"] for error in report["errors"]] == [4]


def test_order_inside_a_list_does_not_matter(plan: Plan):
    _depend(plan, 3, "[2]", "[1, 2]")
    plan.set_field(3, "depends_on", "[2, 1]")
    assert plan.check() == CLEAN


def test_row_without_a_file(plan: Plan):
    plan.task(3).unlink()
    _assert_one_error(plan.check(), 3, "docs/rr/tasks/slice-001/0003.md does not exist")


def test_outlined_row_counts_and_its_old_file_does_not(plan: Plan):
    plan.edit(plan.summary, "[PRD-3.2] | detailed", "[PRD-3.2] | outlined")
    plan.task(3).write_text("an older version", "utf-8")
    _assert_one_error(plan.check(), 3, "not written yet", "rr-planner --prepare")


def test_table_inside_a_code_block_is_an_example(plan: Plan):
    plan.edit(
        plan.summary,
        "# Tasks: slice-001",
        "```\n| id | depends_on | requirement_ids | status |\n|--|--|--|--|\n"
        "| 9 | [] | [] | detailed |\n```",
    )
    assert plan.check() == CLEAN


def test_rows_after_a_blank_line_are_still_read(plan: Plan):
    plan.edit(plan.summary, "\n| 3 |", "\n\n| 3 |")
    plan.task(3).unlink()
    _assert_one_error(plan.check(), 3, "0003.md does not exist")


@pytest.mark.parametrize(
    ("old", "new", "task", "expected"),
    [
        ("| 3 | Guest", "| x | Guest", None, "row 3 of task-summary.md has no task id"),
        ("| 3 | Guest", "| Guest", None, "has 8 cells instead of 9"),
        ("| [2] |", "| 2 |", 3, "depends_on must be a list of task ids"),
        ("| [2] |", "| [two] |", 3, "depends_on must be a list of task ids"),
        ("| [2] |", "| [2, ] |", 3, "depends_on must be a list of task ids"),
        ("| [PRD-3.2] |", "| PRD-3.2 |", 3, "requirement_ids must be a list"),
        ("| [PRD-3.2] |", "| [PRD-3.2, ] |", 3, "requirement_ids must be a list"),
        ("[PRD-3.2] | detailed", "[PRD-3.2] | ready", 3, "status must be outlined"),
        ("| other | B2 |", "| backend | B2 |", 3, "kind must be foundation|ui|other"),
        ("| other | B2 |", "| other | later |", 3, "horizon must be H0|"),
        ("| 3 | Guest", "| 2 | Guest", 2, "has more than one row"),
    ],
)
def test_bad_row(plan: Plan, old: str, new: str, task: int | None, expected: str):
    plan.edit(plan.summary, old, new)
    _assert_one_error(plan.check(), task, expected)


@pytest.mark.parametrize("status", ["detailed", "`detailed`"])
def test_empty_cells_are_empty_lists(plan: Plan, status: str):
    plan.edit(plan.summary, "| [] | [] | detailed |", f"| | | {status} |")
    assert plan.check() == CLEAN


def test_third_row_with_the_id_of_a_bad_row(plan: Plan):
    plan.edit(plan.summary, "| [2] |", "| two |")
    plan.add_row("| 3 | Again | [2] | [PRD-3.2] | detailed | g2 | x | other | B2 |")
    report = plan.check()
    assert report["issues"] == []
    assert [error["task"] for error in report["errors"]] == [3, 3]
    assert "more than one row" in report["errors"][1]["message"]


@pytest.mark.parametrize("is_stub", [True, False])
def test_bad_row_without_a_written_file(plan: Plan, is_stub: bool):
    plan.edit(plan.summary, "| [2] |", "| two |")
    if is_stub:
        plan.set_section(3, "Steps", "")
    else:
        plan.task(3).unlink()
    _assert_one_error(plan.check(), 3, "depends_on must be a list of task ids")


@pytest.mark.parametrize("field", ["requirement_ids", "depends_on"])
def test_wrong_field_of_a_file_without_a_row(plan: Plan, field: str):
    plan.drop_row(3)
    plan.set_field(3, field, "what")
    _assert_one_error(plan.check(), 3, f"{field} must be a list")


def test_ids_with_leading_zeros_are_decimal(plan: Plan):
    text = plan.task(3).read_text("utf-8").replace("id: 3\n", "id: 10\n", 1)
    plan.task(10).write_text(text, "utf-8")
    plan.task(3).unlink()
    plan.edit(plan.summary, "| 3 | Guest", "| 0010 | Guest")
    assert plan.check() == CLEAN


def test_sidecars_are_not_tasks(plan: Plan):
    names = ("0002-1.plan.md", "0002.task-validate.md", "0002-1.review.md", "007.md")
    for name in names:
        plan.task(2).with_name(name).write_text("no frontmatter", "utf-8")
    assert plan.check() == CLEAN


def test_written_file_without_a_row_counts(plan: Plan):
    plan.drop_row(3)
    assert plan.check() == CLEAN


def test_started_file_without_a_row_counts(plan: Plan):
    plan.drop_row(3)
    plan.set_section(3, "Steps", "")
    plan.set_field(3, "builder_stage", "build")
    assert plan.check() == CLEAN


@pytest.mark.parametrize("empty", ["Steps", "Verify / done"])
def test_half_written_file_without_a_row_is_a_stub(plan: Plan, empty: str):
    plan.drop_row(3)
    plan.set_section(3, empty, "")
    report = plan.check()
    assert _issue_codes(report) == [(None, "requirement_unmapped")]
    assert [error["task"] for error in report["errors"]] == [3]


def test_stub_without_a_row_covers_nothing(plan: Plan):
    plan.drop_row(3)
    plan.task(3).write_text(
        "---\nid: 3\nrequirement_ids: [PRD-3.2]\n---\n\n## Goal\n\nReceipt.\n", "utf-8"
    )
    report = plan.check()
    [error] = report["errors"]
    assert error["task"] == 3
    assert "set prepare_status to l1 there, then run" in error["message"]
    assert "rr-planner --prepare" in error["message"]
    assert [issue["code"] for issue in report["issues"]] == ["requirement_unmapped"]


def test_unreadable_file_without_a_row_hides_what_it_delivers(plan: Plan):
    plan.drop_row(3)
    plan.task(3).write_bytes(b"\xff\xfe\xfa")
    _assert_one_error(plan.check(), 3, "0003.md cannot be read")


def test_two_files_for_one_task(plan: Plan):
    shutil.copy(plan.task(3), plan.task(3).with_name("00003.md"))
    _assert_one_error(plan.check(), 3, "two files: 00003.md and 0003.md")


def test_unlocked_requirement_is_not_delivered(plan: Plan):
    plan.set_field(3, "requirement_ids", "[]")
    plan.set_field(3, "unlocks", "[PRD-3.2]")
    plan.edit(plan.summary, "| [PRD-3.2] |", "| [] |")
    assert _issues(plan.check()) == [(None, "requirement_unmapped")]


# --- frontmatter


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("## Goal\n", "has no frontmatter"),
        ("---\nid: [\n---\n", "is not valid YAML"),
        ("---\n- id\n---\n", "must be a mapping"),
    ],
)
def test_unreadable_task_file(plan: Plan, text: str, expected: str):
    plan.task(3).write_text(text, "utf-8")
    _assert_one_error(plan.check(), 3, "0003.md", expected)


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("id", "4", "id must be 3 like the file name, got 4"),
        ("id", None, "id must be 3 like the file name, got null"),
        ("kind", "backend", "kind must be foundation|ui|other, got 'backend'"),
        ("kind", None, "kind is missing"),
        ("risk", "severe", "risk must be low|medium|high, got 'severe'"),
        ("risk", "null", "risk must be low|medium|high, got null"),
        ("risk", None, "risk is missing"),
        ("horizon", "soon", "horizon must be H0|H1"),
        ("horizon", None, "horizon is missing"),
        ("kpi_ids", None, "kpi_ids is missing"),
        ("decision_ids", None, "decision_ids is missing"),
        ("depends_on", None, "depends_on is missing"),
        ("depends_on", "[true]", "depends_on must be a list of task ids"),
        ("depends_on", "[0]", "depends_on must be a list of task ids"),
        ("depends_on", "[1000000000]", "depends_on must be a list of task ids"),
        pytest.param(
            "depends_on",
            f"[0x{'f' * 5000}]",
            "depends_on must be a list of task ids",
            id="huge id",
        ),
        ("pr_group", "[g2]", "pr_group must be text, got a list"),
        ("depends_on", "2", "depends_on must be a list of task ids"),
        ("depends_on", "['2']", "depends_on must be a list of task ids"),
        ("requirement_ids", "PRD-3.2", "requirement_ids must be a list of ids"),
        ("requirement_ids", None, "requirement_ids is missing"),
        ("kpi_ids", "kpi-x", "kpi_ids must be a list of ids"),
        ("decision_ids", "[1]", "decision_ids must be a list of ids"),
        ("unlocks", "PRD-3.2", "unlocks must be a list of ids"),
        ("builder_stage", "[build]", "builder_stage must be prepare|plan|"),
        ("builder_stage", "building", "builder_stage must be prepare|plan|"),
        ("status", "x\nstep_plan_done: 'true'", "step_plan_done must be true or false"),
    ],
)
def test_bad_field(plan: Plan, field: str, value: str | None, expected: str):
    plan.set_field(3, field, value)
    _assert_one_error(plan.check(), 3, f"frontmatter: {expected}")


@pytest.mark.parametrize("value", ["", "null", "''"])
def test_empty_builder_stage_is_not_started(plan: Plan, value: str):
    _open_decision(plan)
    plan.set_field(2, "builder_stage", value)
    assert _issues(plan.check()) == [(2, "decision_open_before_due")]


def test_only_unlocks_may_be_left_out(plan: Plan):
    plan.set_field(3, "unlocks", None)
    assert plan.check() == CLEAN


def test_unknown_builder_stage_is_not_started(plan: Plan):
    _open_decision(plan)
    plan.set_field(2, "builder_stage", "building")
    report = plan.check()
    assert _issue_codes(report) == [(2, "decision_open_before_due")]
    assert [error["task"] for error in report["errors"]] == [2]


def test_builder_stages_are_those_of_the_builder():
    text = BUILDER_PIPELINE.read_text("utf-8")
    [cell] = re.findall(r"^\| `builder_stage` \|[^|]*\| (`prepare`.*)", text, re.M)
    stages = tuple(re.findall(r"`([a-z_]+)`", cell.partition(" | ")[0]))
    assert stages == BUILDER_STAGES


@pytest.mark.parametrize(
    "value",
    [
        "!!bool x",
        "!!int ''",
        "!!float ''",
        "!!timestamp foo",
    ],
    ids=["bool", "int", "float", "timestamp"],
)
def test_value_that_does_not_fit_its_tag(plan: Plan, value: str):
    plan.set_field(3, "depends_on", value)
    _assert_one_error(plan.check(), 3, "0003.md")


def test_huge_id_can_be_named(plan: Plan):
    plan.set_field(3, "id", f"0x{'f' * 5000}")
    _assert_one_error(plan.check(), 3, "id must be 3 like the file name")


def test_byte_order_marks_are_no_content(plan: Plan):
    for path in (plan.kernel, plan.brief, plan.summary, plan.decisions, plan.task(3)):
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert plan.check() == CLEAN


# --- plans from before tasks had a kind


def _to_old_format(plan: Plan, task_id: int) -> None:
    text = plan.task(task_id).read_text("utf-8")
    text = re.sub(
        r"^(kind|horizon|risk|kpi_ids|decision_ids|unlocks): .*\n", "", text, flags=re.M
    )
    text = re.sub(r"^## Experience\n.*?(?=^## Steps)", "", text, flags=re.M | re.S)
    plan.task(task_id).write_text(text, "utf-8")


def _drop_new_columns(plan: Plan) -> None:
    text = plan.summary.read_text("utf-8")
    text = re.sub(r"\| kind \| horizon \|$", "|", text, flags=re.M)
    text = re.sub(r"\|------\|---------\|$", "|", text, flags=re.M)
    text = re.sub(r"\| (foundation|ui|other) \| B\d \|$", "|", text, flags=re.M)
    plan.summary.write_text(text, "utf-8")


def _make_old(plan: Plan) -> None:
    _drop_new_columns(plan)
    for task_id in (1, 2, 3):
        _to_old_format(plan, task_id)


def test_old_plan_is_not_checked_and_not_broken(plan: Plan):
    _make_old(plan)
    report = plan.check()
    assert (report["ok"], report["issues"], report["errors"]) == (False, [], [])
    assert [entry["task"] for entry in report["unchecked"]] == [1, 2, 3]


def test_old_task_has_a_known_builder_stage_too(plan: Plan):
    _make_old(plan)
    plan.set_field(3, "builder_stage", "building")
    [error] = plan.check()["errors"]
    assert error["task"] == 3
    assert "builder_stage must be" in error["message"]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("pr_group: g2\n", "pr_group: g2\nhorizon: B2\n"),
        ("pr_group: g2\n", "pr_group: g2\nunlocks: []\n"),
        ("## Steps\n", "## Emits\n\nn/a: no KPI\n\n## Steps\n"),
    ],
    ids=["horizon", "unlocks", "Emits"],
)
def test_one_new_part_makes_it_a_new_file(plan: Plan, old: str, new: str):
    _make_old(plan)
    plan.edit(plan.task(3), old, new)
    report = plan.check()
    assert {error["task"] for error in report["errors"]} == {3}
    messages = [error["message"] for error in report["errors"]]
    assert "frontmatter: kind is missing" in messages
    assert [entry["task"] for entry in report["unchecked"]] == [1, 2]


def test_old_plan_still_needs_order_and_coverage(plan: Plan):
    _make_old(plan)
    _depend(plan, 3, "[2]", "[2, 3, 99]")
    plan.edit(plan.kernel, "PRD-3.2]", "PRD-3.2, PRD-3.3]")
    report = plan.check()
    assert [(issue["task"], issue["code"]) for issue in report["issues"]] == [
        (None, "requirement_unmapped"),
        (3, "unknown_depends"),
        (3, "dag_cycle"),
    ]


def test_new_task_in_an_old_plan_is_checked(plan: Plan):
    plan.edit(plan.summary, "| foundation | B1 |", "| | |")
    _to_old_format(plan, 1)
    plan.set_section(2, "Stories", "")
    report = plan.check()
    assert report["errors"] == []
    assert [entry["task"] for entry in report["unchecked"]] == [1]
    assert [(issue["task"], issue["code"]) for issue in report["issues"]] == [
        (2, "ui_task_missing_stories")
    ]


# --- slice


def test_slice_that_does_not_exist(plan: Plan):
    expected = "docs/rr/slices/slice-404/slice.yaml does not exist"
    _assert_one_error(plan.check("slice-404"), None, expected)


@pytest.mark.skipif(os.geteuid() == 0, reason="root may read everything")
@pytest.mark.parametrize("mode", [0o000, 0o444])
@pytest.mark.parametrize("name", ["kernel", "summary"])
def test_folder_without_permission(plan: Plan, name: str, mode: int):
    path: Path = getattr(plan, name)
    path.parent.chmod(mode)
    try:
        report = plan.check()
    finally:
        path.parent.chmod(0o755)
    expected = f"{path.name} cannot be read: Permission denied"
    _assert_one_error(report, None, expected)


def test_brief_that_is_a_broken_link_is_an_error(plan: Plan):
    plan.brief.unlink()
    plan.brief.symlink_to("gone.md")
    _assert_one_error(plan.check(), None, "brief.md is not a file")


@pytest.mark.parametrize("name", ["kernel", "brief", "summary"])
def test_folder_in_place_of_a_file(plan: Plan, name: str):
    path: Path = getattr(plan, name)
    path.unlink()
    path.mkdir()
    _assert_one_error(plan.check(), None, f"{path.name} is not a file")


@pytest.mark.parametrize("slice_id", ["", "..", "../slice-001", "a/b", "/etc", "a\x00"])
def test_unsafe_slice_id(plan: Plan, slice_id: str):
    _assert_one_error(plan.check(slice_id), None, "cannot be a slice id")


@pytest.mark.parametrize("content", UNPARSEABLE_YAML.values(), ids=UNPARSEABLE_YAML)
def test_unreadable_kernel(plan: Plan, content: bytes):
    plan.kernel.write_bytes(content)
    _assert_one_error(plan.check(), None, "slice.yaml is not valid YAML")


@pytest.mark.parametrize("text", ["- a\n", "pins: [a]\n", "track: '0.1'\n"])
def test_kernel_of_the_wrong_shape(plan: Plan, text: str):
    plan.kernel.write_text(text, "utf-8")
    _assert_one_error(plan.check(), None, "slice.yaml", "must be a mapping")


@pytest.mark.parametrize("pinned", ["[]", "null", "PRD-3.1", "[1, 2]"])
def test_unusable_requirement_pins(plan: Plan, pinned: str):
    plan.edit(plan.kernel, "[PRD-3.1, PRD-3.2]", pinned)
    _assert_one_error(plan.check(), None, "pins.requirement_ids")


def test_missing_summary(plan: Plan):
    plan.summary.unlink()
    expected = "docs/rr/tasks/slice-001/task-summary.md does not exist"
    _assert_one_error(plan.check(), None, expected)


@pytest.mark.parametrize(
    "text", ["", "| id | title |\n|--|--|\n| 1 | a |\n", "id | depends_on"]
)
def test_summary_without_task_rows(plan: Plan, text: str):
    plan.summary.write_text(text, "utf-8")
    _assert_one_error(plan.check(), None, "no task table with rows")


def test_summary_that_is_not_text(plan: Plan):
    plan.summary.write_bytes(b"\xff\xfe\xfa")
    _assert_one_error(plan.check(), None, "task-summary.md cannot be read")


def test_two_task_tables(plan: Plan):
    text = plan.summary.read_text("utf-8")
    plan.summary.write_text(text + "\n" + text, "utf-8")
    _assert_one_error(plan.check(), None, "2 task tables")


# --- command line


def test_cli_prints_only_the_report(plan: Plan, capsys: pytest.CaptureFixture[str]):
    code = vp.main(["--delivery-plan", SLICE, "--repo-root", str(plan.root)])
    captured = capsys.readouterr()
    assert code == 0
    assert json.loads(captured.out) == CLEAN
    assert captured.err == ""


def test_cli_exit_code_of_a_broken_plan(
    plan: Plan, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    plan.brief.unlink()
    monkeypatch.chdir(plan.rr / "tasks")
    assert vp.main(["--delivery-plan", SLICE]) == 1
    assert _issues(json.loads(capsys.readouterr().out)) == [(None, "brief_missing")]


def test_cli_exit_code_of_an_older_plan(plan: Plan, capsys: pytest.CaptureFixture[str]):
    _make_old(plan)
    assert vp.main(["--delivery-plan", SLICE, "--repo-root", str(plan.root)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert (report["issues"], report["errors"]) == ([], [])


def test_cli_with_an_empty_slice_id(plan: Plan, capsys: pytest.CaptureFixture[str]):
    assert vp.main(["--delivery-plan", "", "--repo-root", str(plan.root)]) == 1
    _assert_one_error(json.loads(capsys.readouterr().out), None, "be a slice id")


def test_cli_docs_root(plan: Plan, capsys: pytest.CaptureFixture[str]):
    plan.brief.unlink()
    moved = plan.root / "handbook"
    (plan.root / "docs").rename(moved)
    argv = ["--delivery-plan", SLICE, "--repo-root", str(plan.root)]
    assert vp.main([*argv, "--docs-root", str(moved)]) == 1
    [issue] = json.loads(capsys.readouterr().out)["issues"]
    assert issue["code"] == "brief_missing"
    assert issue["message"].startswith("handbook/rr/slices/slice-001/brief.md ")


def test_cli_docs_root_outside_the_repo(
    plan: Plan, tmp_path_factory: pytest.TempPathFactory, capsys
):
    outside = str(tmp_path_factory.mktemp("outside"))
    argv = ["--delivery-plan", SLICE, "--repo-root", str(plan.root)]
    assert vp.main([*argv, "--docs-root", outside]) == 1
    _assert_one_error(json.loads(capsys.readouterr().out), None, "outside repo root")


@pytest.mark.parametrize(
    "other",
    [
        "docs/rr/0.1/requirements",
        "--setup",
        "--migrate-layout",
        "--dry-run",
        "--rewrite",
        "--sync-agent-config",
        "--sync-status",
    ],
)
def test_cli_refuses_a_second_mode(other: str, capsys: pytest.CaptureFixture[str]):
    with pytest.raises(SystemExit) as stopped:
        vp.main(["--delivery-plan", SLICE, other])
    assert stopped.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "--delivery-plan takes no planning_dir" in captured.err


def test_launcher_passes_report_and_exit_code(plan: Plan):
    shutil.copytree(FIXTURES / "dag_cycle", plan.root, dirs_exist_ok=True)
    result = subprocess.run(
        [
            shutil.which("sh") or "/bin/sh",
            str(SCRIPTS_DIR / "validate_planning.sh"),
            "--delivery-plan",
            SLICE,
        ],
        cwd=plan.root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert _issues(json.loads(result.stdout)) == [(2, "dag_cycle")]
