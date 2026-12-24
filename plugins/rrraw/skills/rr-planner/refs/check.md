# check

**Owner:** The gate between a delivery plan and **rr-builder**: the script and its codes, and the checks that need a reader.

**Load when:** **check** stage; one task at a time through [mint.md](mint.md) § Gate for one task.

**Does not:** Define the rules it checks: each row names the ref that does. Check the requirements, or the work of the builder.

## Procedure

1. **run** — `sh scripts/validate_planning.sh --delivery-plan {slice_id}`. Done: one JSON object read.
2. **read** — Go through § Manual rows in the files, not from memory. Done: each row passes or is a miss.
3. **fix** — An issue by its code, an error or a manual miss in the file that owns it. Collect all of them first, then fix. Done: each is fixed, or named with who can fix it.
4. **repeat** — Fixed something → steps 1 and 2 again: a fix can break another row. At most 2 cycles of fix and run. Then stop and list what remains. Done: nothing left but `unchecked`, or the list.

A file this skill may not edit (`slice.yaml`, the PRD, `metrics.yaml`) → name its owner, do not work around it. Never make a check pass by weakening what it reads: a lower `risk`, a later `horizon` or `due`, an id taken out of `kpi_ids` or `decision_ids` needs a reason in the work itself.

## Report

```json
{
  "ok": false,
  "issues": [{"task": 3, "code": "unknown_depends", "message": "depends_on 99 has no file and no row under docs/rr/tasks/"}],
  "errors": [{"task": null, "message": "brief.md cannot be measured: ..."}],
  "unchecked": [{"task": 1, "message": "written before tasks had a kind: ..."}]
}
```

`task` is the global task id, `null` for the whole slice. Exit 0 only when `ok` is true, and that needs all three lists empty.

| List | Holds | Treat it as |
|------|-------|-------------|
| `issues` | Broken rules | A miss. § Codes |
| `errors` | What kept a rule from being checked: a missing or unreadable file, a wrong frontmatter value, a row and a file that differ, a row that is still `outlined` | A miss. Nothing is known about that rule until the error is gone. Row and file differ → find out which one is right; do not copy one over the other. Row still `outlined` → load `skills/s-prepare/SKILL.md` again, it writes the task; never set the status by hand |
| `unchecked` | Tasks from before task files had a `kind` | No miss. § Older plans |

No JSON at all (exit 127: no Python 3.14 with PyYAML), or `brief.md cannot be measured` → a miss, and its cause is the machine, not the plan. Give the user what was printed: they install what is missing, then run `rr-planner --prepare`. Do not replace the script by reading, and do not change `brief.md` for it.

## Codes

`{NNNN}.md` and `task-summary.md` share fields: change both in one edit. A started task gets no new dependency; report it instead.

| Code | Broken when | Fix, and the file that owns it |
|------|-------------|--------------------------------|
| `unknown_depends` | `depends_on` names an id without a row or file in any slice | Correct the id, or remove it when that task was dropped: `depends_on` in the row and `{NNNN}.md` |
| `dag_cycle` | Tasks wait for each other; the message gives the path | Take out the dependency that is not real, or move the shared part into the task that comes first: `depends_on` in the row and `{NNNN}.md`. Rule: `skills/s-prepare/refs/sequencing.md` § DAG rules |
| `requirement_unmapped` | A pinned id is in the `requirement_ids` of no row and of no written file without a row. A stub and `unlocks` do not count | A task does deliver it → its `requirement_ids`. None does → set `prepare_status: l1` in `task-summary.md`, else s-prepare stops as already prepared. Then load `skills/s-prepare/SKILL.md` again: § Slice frozen again of `skills/s-prepare/refs/phase-l1.md` adds the task |
| `brief_missing` | No `brief.md`, or an empty one | Write `brief.md` per [slice-brief.md](slice-brief.md) |
| `brief_over_budget` | `brief.md` has 5000 tokens or more | Shorten `brief.md` to the target: [slice-brief.md](slice-brief.md) § Budget |
| `ui_task_missing_experience` | `kind: ui`, and **Experience** lacks a filled Flow, Screens, States or Copy (only Copy may be `none`), or cites `ux-flow.md` without an `eac-…` anchor | **Experience** in `{NNNN}.md`, from `ux-flow.md` and `structure.md`. They lack it → `skills/s-ux/SKILL.md` `--plan --slice` first |
| `ui_task_missing_stories` | `kind: ui`, and **Stories** is empty, `n/a` without a reason, or has a top-level bullet without a `Level/Component/State` name in code marks, in it or nested in it | **Stories** in `{NNNN}.md` |
| `kpi_task_missing_emits` | An id in `kpi_ids` has no **Emits** row with an event (or `none`) and a filled Where | **Emits** in `{NNNN}.md`. The event is not in `metrics.yaml` → `rr-requirements --measure` |
| `decision_open_before_due` | A task that is not started cites a decision that is `open` and due at or before the task's `horizon` | Settle it in `decisions.yaml` per [decisions.md](decisions.md), steps 3–5. Already asked in this run → leave it `open` and list it |
| `guardrails_missing` | Brownfield, `risk` `medium` or `high`, and **Guardrails** lacks Flag, Kill switch, Alert or Rollback. Only the first two may be `none: <reason>` | **Guardrails** in `{NNNN}.md` |
| `foundation_after_ui` | A foundation task comes after a task that needs it, or after a ui task while no later task depends on it. A started foundation task is not reported, and started tasks before it do not count | Move its row up in `task-summary.md`, or add it to the `depends_on` of the tasks that use it. Rule: `skills/s-prepare/refs/sequencing.md` § Foundation first |

Shape of the task sections: `skills/s-prepare/refs/task-template.md` § Experience, Emits, Stories, Guardrails.

## Manual rows

The script does not see these. **New only:** skip the row for tasks in `unchecked`, and skip it altogether when every task of the slice is there.

| Row | Passes when | Rule in |
|-----|-------------|---------|
| **PR groups** | Every row is `detailed` or `done` and has a `pr_group` | `skills/s-prepare/refs/summary-template.md` |
| **Sections** (new only) | Each task has all body sections of the template in their order, filled or `n/a: <reason>` | `skills/s-prepare/refs/task-template.md` |
| **Stories reason** (new only) | Where a ui task has `n/a: <reason>` under **Stories**, it really adds and changes no component | `skills/s-prepare/refs/task-template.md` |
| **Foundation parts** (new only) | Each part that this slice uses exists in the code, or a task builds it; each task that is not started and uses the part depends on that task, directly or through others | [foundation.md](foundation.md) |
| **Horizons** (new only) | Each row comes after the rows it depends on, tasks are in order of `horizon`, none lies after `pins.horizon`, and a brownfield slice has the work that `B0` and `B2` ask for | `skills/s-prepare/refs/sequencing.md` § Order by horizon |
| **Events** (new only) | Each event of the slice that is due by `pins.horizon` is in the **Emits** of a task, or `brief.md` § KPIs says where else it comes from: the code or an earlier task that already sends it, or a requirement outside this slice | `refs/planning/measurement.md` § Names and the chain |
| **Experience AC** (new only) | Each `eac-…` of the slice's `ux-flow.md` is in the **Experience** of a task. One that a started or closed task meets without citing it is named, not a miss. No such file → passes | `skills/s-prepare/refs/task-template.md` § Experience, Emits, Stories, Guardrails |
| **Superseded decisions** | No task that is not started lists a `superseded` entry in `decision_ids` | [decisions.md](decisions.md) |
| **Brief content** | `brief.md` has all its sections, and its task map matches `task-summary.md` | [slice-brief.md](slice-brief.md) |
| **Requirements files** | `sh scripts/validate_planning.sh docs/rr/{track}/requirements` reports no error | `refs/planning/decision-horizons.md` § Validator surface |
| **Kept** | Each id in the `requirement_ids` of a task is pinned by the slice, or the summary lists the task under **Kept**. A task with neither `requirement_ids` nor `unlocks` is listed there too | `skills/s-prepare/refs/summary-template.md` |

**For one task** only these rows count, each for that task alone: PR groups, Sections, Stories reason, Foundation parts, Horizons, Superseded decisions, Kept.

## Older plans

A task file with none of `kind`, `horizon`, `risk`, `kpi_ids`, `decision_ids` and `unlocks`, and without the four sections, is from before they existed. It stays valid: do not add them. The script checks its dependencies and requirements and lists it under `unchecked`, so `ok` stays false for as long as the slice has such a task.

Only `unchecked` left → the gate is passed. Go on, and name those tasks at close as not checked.

A file with only some of the new parts is not an older one: a field it lacks was forgotten, which is an error. Only `unlocks` may be left out.
