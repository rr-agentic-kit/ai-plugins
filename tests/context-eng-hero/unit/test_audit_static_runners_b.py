"""Boundary / alternative-arm tests for audit_static runners (paths, sections,
workflow)."""

from __future__ import annotations

from pathlib import Path

import pytest
from audit_static.models import AuditContext
from audit_static.runners.paths import ABS_PATH_RE, run_paths
from audit_static.runners.sections import _is_orchestrator_skill, run_sections
from audit_static.runners.workflow import _todo_ids_from_steps_body, run_workflow

from conftest import result_by_id


def _ctx(root: Path, rel: str, text: str) -> AuditContext:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    loaded = AuditContext.load(root, rel)
    assert isinstance(loaded, AuditContext), loaded
    return loaded


# --- runners.paths --------------------------------------------------------------

ABS_ALTERNATIVES = [
    pytest.param("see ~/notes.md here", id="tilde-home"),
    pytest.param("see C:\\Users\\x here", id="windows-drive"),
    pytest.param("see /Users/alice/x here", id="users"),
    pytest.param("see /home/alice/x here", id="home"),
    pytest.param("see /var/log/x here", id="var"),
    pytest.param("see /etc/passwd here", id="etc"),
    pytest.param("see /tmp/x here", id="tmp"),
    pytest.param("see /opt/x here", id="opt"),
    pytest.param("(/Users/alice/x)", id="paren-prefix"),
    pytest.param("/etc/passwd at start of text", id="start-of-text"),
    pytest.param("line one\n/opt/tool\n", id="after-newline"),
    pytest.param("see /anything/else here", id="generic-root-segment"),
]


@pytest.mark.parametrize("text", ABS_ALTERNATIVES)
def test_paths_absolute_alternatives_fail(tmp_path: Path, text: str) -> None:
    ctx = _ctx(tmp_path, "docs/x.md", text)
    results = run_paths(ctx)
    absolute = result_by_id(results, "static.paths.no-absolute")
    assert absolute == {
        "id": "static.paths.no-absolute",
        "severity": "major",
        "result": "FAIL",
        "evidence": "absolute path pattern found",
    }
    # parent-segment check is independent and stays green here
    assert result_by_id(results, "static.paths.no-parent-segment")["result"] == "PASS"


@pytest.mark.parametrize(
    "text",
    [
        "use and/or here",
        "link https://example.com/a/b here",
        "(https://example.com/a)",
        "relative skills/x/SKILL.md path",
        "a/b/c",
        "ratio 1/2",
        "",
    ],
)
def test_paths_non_absolute_text_does_not_fire(tmp_path: Path, text: str) -> None:
    ctx = _ctx(tmp_path, "docs/x.md", text)
    absolute = result_by_id(run_paths(ctx), "static.paths.no-absolute")
    assert (absolute["result"], absolute["evidence"]) == ("PASS", "no absolute paths")
    assert ABS_PATH_RE.search(text) is None


@pytest.mark.parametrize(
    "text",
    ["see ../up/file.md", "see ..\\up\\file.md", "(../x)", "a/../b"],
)
def test_paths_parent_segments_fail_critical(tmp_path: Path, text: str) -> None:
    ctx = _ctx(tmp_path, "docs/x.md", text)
    row = result_by_id(run_paths(ctx), "static.paths.no-parent-segment")
    assert row == {
        "id": "static.paths.no-parent-segment",
        "severity": "critical",
        "result": "FAIL",
        "evidence": "contains .. path segment",
    }


@pytest.mark.parametrize("text", ["a..b", "wait... what", "v1..2", "..", "..x"])
def test_paths_dots_without_separator_do_not_fire(tmp_path: Path, text: str) -> None:
    ctx = _ctx(tmp_path, "docs/x.md", text)
    row = result_by_id(run_paths(ctx), "static.paths.no-parent-segment")
    assert (row["result"], row["evidence"]) == ("PASS", "no .. segments")


def test_paths_scans_frontmatter_too(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "docs/x.md", "---\nnote: see /Users/a/b\n---\n\nclean body\n")
    assert result_by_id(run_paths(ctx), "static.paths.no-absolute")["result"] == "FAIL"


# --- sections._is_orchestrator_skill -------------------------------------------


def _actions(rows: list[str], header: str = "| Action | What |") -> str:
    lines = ["# S", "", "## Actions", "", header, "|--------|------|"]
    lines.extend(f"| {r} | does {r} |" for r in rows)
    return "\n".join(lines) + "\n"


def test_orchestrator_false_without_actions_section() -> None:
    assert (
        _is_orchestrator_skill("# S\n\n## Purpose\n\n| a | b |\n| c | d |\n| e | f |\n")
        is False
    )


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        ([], False),
        (["a"], False),
        (["a", "b"], False),
        (["a", "b", "c"], True),
        (["a", "b", "c", "d"], True),
    ],
)
def test_orchestrator_threshold_is_three_data_rows(
    rows: list[str], expected: bool
) -> None:
    assert _is_orchestrator_skill(_actions(rows)) is expected


def test_orchestrator_action_id_header_is_not_counted() -> None:
    text = _actions(["a", "b"], header="| Action ID | What |")
    assert _is_orchestrator_skill(text) is False


def test_orchestrator_dash_separator_rows_are_not_counted() -> None:
    text = "\n".join(
        [
            "## Actions",
            "",
            "| Action | What |",
            "| --- | --- |",
            "| a | x |",
            "| b | y |",
            "",
        ]
    )
    assert _is_orchestrator_skill(text) is False


@pytest.mark.xfail(
    strict=True,
    reason=(
        "defect: _ACTIONS_SECTION_RE greedy '(.*)' with a '\\Z' alternative in the "
        "lookahead always consumes to end of text, so table rows from later "
        "'## ' sections are counted as Actions rows"
    ),
)
def test_orchestrator_rows_after_next_heading_are_not_counted() -> None:
    text = _actions(["a", "b"]) + "\n## Other\n\n| x | 1 |\n| y | 2 |\n| z | 3 |\n"
    assert _is_orchestrator_skill(text) is False


def test_orchestrator_rows_after_next_heading_current_behaviour_counted() -> None:
    text = _actions(["a", "b"]) + "\n## Other\n\n| x | 1 |\n| y | 2 |\n| z | 3 |\n"
    assert _is_orchestrator_skill(text) is True


# --- sections.run_sections: README orchestrator toggle --------------------------

_README_BASE = "# S\n\nOutcome.\n\n## Why\n\nw\n\n## What\n\nx\n\n## When\n\ny\n"


def _readme_ctx(
    root: Path, skill_rows: list[str] | None, readme_extra: str = ""
) -> AuditContext:
    if skill_rows is not None:
        skill = root / "skills" / "s" / "SKILL.md"
        skill.parent.mkdir(parents=True, exist_ok=True)
        skill.write_text(_actions(skill_rows), encoding="utf-8")
    return _ctx(root, "skills/s/README.md", _README_BASE + readme_extra)


def test_readme_two_action_rows_does_not_require_actions(tmp_path: Path) -> None:
    results = run_sections(_readme_ctx(tmp_path, ["a", "b"]))
    assert [r["id"] for r in results] == ["static.sections.required"]


def test_readme_three_action_rows_requires_actions_and_fails_without(
    tmp_path: Path,
) -> None:
    results = run_sections(_readme_ctx(tmp_path, ["a", "b", "c"]))
    row = result_by_id(results, "static.sections.orchestrator-actions")
    assert row == {
        "id": "static.sections.orchestrator-actions",
        "severity": "critical",
        "result": "FAIL",
        "evidence": "missing: Actions (orchestrator skill)",
    }


def test_readme_three_action_rows_passes_with_actions_heading(
    tmp_path: Path,
) -> None:
    results = run_sections(
        _readme_ctx(tmp_path, ["a", "b", "c"], "\n## Actions\n\nlist\n")
    )
    row = result_by_id(results, "static.sections.orchestrator-actions")
    assert (row["result"], row["evidence"]) == (
        "PASS",
        "Actions section present for orchestrator skill",
    )


def test_readme_without_sibling_skill_skips_orchestrator_check(
    tmp_path: Path,
) -> None:
    results = run_sections(_readme_ctx(tmp_path, None))
    assert [r["id"] for r in results] == ["static.sections.required"]
    assert results[0]["result"] == "PASS"


def test_readme_missing_headings_reported_sorted(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "skills/s/README.md", "# S\n\n## When\n\nx\n")
    (row,) = run_sections(ctx)
    assert row["result"] == "FAIL"
    assert row["evidence"] == "missing: What, Why"


# --- sections.run_sections: other artifact arms ---------------------------------

_EXEC_FULL = "\n".join(
    f"## {h}\n\ntext\n"
    for h in ("Role", "Tools and boundaries", "Stop conditions", "Inputs", "Outputs")
)


def test_inline_executor_all_headings_pass(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "skills/s/refs/executors/e.md", "# E\n\n" + _EXEC_FULL)
    (row,) = run_sections(ctx)
    assert (row["result"], row["evidence"]) == (
        "PASS",
        "all required ## headings present",
    )


def test_inline_executor_requires_inputs_unlike_agent(tmp_path: Path) -> None:
    agent_style = "\n".join(
        f"## {h}\n\ntext\n"
        for h in ("Role", "Tools and boundaries", "Stop conditions", "Outputs")
    )
    ctx = _ctx(tmp_path, "skills/s/refs/executors/e.md", "# E\n\n" + agent_style)
    (row,) = run_sections(ctx)
    assert (row["result"], row["evidence"]) == ("FAIL", "missing: Inputs")


def test_agent_missing_headings_fail_sorted(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "agents/a.md", "---\nname: a\n---\n\n## Role\n\nr\n")
    (row,) = run_sections(ctx)
    assert row["severity"] == "critical"
    assert row["evidence"] == "missing: Outputs, Stop conditions, Tools and boundaries"


def test_agent_all_headings_pass(tmp_path: Path) -> None:
    body = "\n".join(
        f"## {h}\n\nt\n"
        for h in ("Role", "Tools and boundaries", "Stop conditions", "Outputs")
    )
    ctx = _ctx(tmp_path, "agents/a.md", f"---\nname: a\n---\n\n{body}")
    (row,) = run_sections(ctx)
    assert row["result"] == "PASS"


def test_rule_missing_headings_fail_sorted(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "rules/r.mdc", "---\ndescription: d\n---\n\n## Intent\n\ni\n")
    (row,) = run_sections(ctx)
    assert row["result"] == "FAIL"
    assert row["evidence"] == "missing: Exceptions, Requirements, Scope"


def test_h3_headings_do_not_satisfy_required_sections(tmp_path: Path) -> None:
    ctx = _ctx(
        tmp_path,
        "agents/a.md",
        "---\nname: a\n---\n\n### Role\n\n### Tools and boundaries\n\n"
        "### Stop conditions\n\n### Outputs\n",
    )
    (row,) = run_sections(ctx)
    assert row["result"] == "FAIL"


@pytest.mark.parametrize(
    "rel",
    ["skills/s/refs/x.md", "ACRONYMS.md", "GLOSSARY.md", "random/other.md"],
)
def test_sections_types_without_requirements_return_nothing(
    tmp_path: Path, rel: str
) -> None:
    ctx = _ctx(tmp_path, rel, "# nothing\n")
    assert run_sections(ctx) == []


# --- workflow._todo_ids_from_steps_body ----------------------------------------


def test_todo_ids_extracted_from_second_cell_only() -> None:
    body = (
        "## Steps\n\n"
        "| step | todo_id |\n"
        "|------|---------|\n"
        "| `ignored-first-cell` | `alpha` |\n"
        "| two | `beta-2` |\n"
    )
    assert _todo_ids_from_steps_body(body) == ["alpha", "beta-2"]


def test_todo_ids_skip_single_cell_rows() -> None:
    body = "## Steps\n\n| `solo` |\n| a | `real` |\n"
    assert _todo_ids_from_steps_body(body) == ["real"]


def test_todo_ids_skip_header_row_even_when_it_contains_backticks() -> None:
    body = "## Steps\n\n| step | `todo_id` |\n| a | `x1` |\n"
    assert _todo_ids_from_steps_body(body) == ["x1"]


def test_todo_ids_header_match_is_case_insensitive() -> None:
    body = "## Steps\n\n| step | TODO_ID |\n| a | `x1` |\n"
    assert _todo_ids_from_steps_body(body) == ["x1"]


def test_todo_ids_outside_steps_section_are_ignored() -> None:
    body = (
        "## Before\n\n| a | `before-id` |\n\n"
        "## Steps\n\n| a | `in-steps` |\n\n"
        "## After\n\n| a | `after-id` |\n"
    )
    assert _todo_ids_from_steps_body(body) == ["in-steps"]


def test_todo_ids_none_without_steps_heading() -> None:
    assert _todo_ids_from_steps_body("| a | `x` |\n") == []


def test_todo_ids_steps_heading_with_suffix_is_not_steps() -> None:
    assert _todo_ids_from_steps_body("## Steps (old)\n\n| a | `x` |\n") == []


def test_todo_ids_non_table_lines_and_unbackticked_cells_are_skipped() -> None:
    body = "## Steps\n\n`prose-id`\n| a | plain |\n| a | `Upper` |\n| a | `-lead` |\n"
    assert _todo_ids_from_steps_body(body) == []


def test_todo_ids_keep_duplicates_in_order() -> None:
    body = "## Steps\n\n| a | `x` |\n| b | `y` |\n| c | `x` |\n"
    assert _todo_ids_from_steps_body(body) == ["x", "y", "x"]


# --- workflow.run_workflow ------------------------------------------------------


def test_run_workflow_ignores_non_workflow_artifacts(tmp_path: Path) -> None:
    ctx = _ctx(
        tmp_path, "commands/c.md", "---\nname: c\n---\n\n## Steps\n\n| a | `x` |\n"
    )
    assert run_workflow(ctx) == []


def test_run_workflow_reports_missing_ids(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "docs/my-workflow.md", "## Steps\n\n| a | b |\n")
    (row,) = run_workflow(ctx)
    assert row == {
        "id": "static.workflow.todo-id",
        "severity": "critical",
        "result": "FAIL",
        "evidence": "no todo_id values in Steps table",
    }


def test_run_workflow_reports_duplicates(tmp_path: Path) -> None:
    ctx = _ctx(
        tmp_path, "docs/my-workflow.md", "## Steps\n\n| a | `x` |\n| b | `x` |\n"
    )
    (row,) = run_workflow(ctx)
    assert (row["result"], row["evidence"]) == (
        "FAIL",
        "duplicate todo_id values in Steps table",
    )


def test_run_workflow_reports_count_when_unique(tmp_path: Path) -> None:
    ctx = _ctx(
        tmp_path, "docs/my-workflow.md", "## Steps\n\n| a | `x` |\n| b | `y` |\n"
    )
    (row,) = run_workflow(ctx)
    assert (row["result"], row["evidence"]) == ("PASS", "found 2 todo_id value(s)")
