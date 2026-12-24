# Slice validate rubric

**Audience:** `rr-builder` orchestration after every task in the slice is closed (`skills/s-prepare/refs/task-template.md` § State of a task). Assessment only — no application source edits; no PR open. A task that is skipped ([run-ledger.md](run-ledger.md)) is not closed.

## Persist path (canonical)

`docs/rr/slices/{slice_id}/validate.md`

Write the report **before** setting `builder_stage: delivered` on PASS. A slice delivered earlier has it at `docs/rr/tasks/{slice_id}/slice-validate.md`: leave it there, it still counts.

## Inputs

| Input | Source |
|-------|--------|
| Kernel | Pin-complete `docs/rr/slices/{slice_id}/slice.yaml` (`refs/planning/output-formats.md`) |
| Pinned AC / outcome | Kernel + cited Plan AC refs |
| Task tree | `docs/rr/tasks/{slice_id}/task-summary.md` + `{NNNN}.md` |
| Per-task verdicts | Prior [task-validate.md](task-validate.md) PASS rows + `{NNNN}.task-validate.md` reports, with their `not checked:` lines; rows with status `done` |
| Experience | `docs/rr/slices/{slice_id}/ux-validate.md`, written first by [ux-validate.md](ux-validate.md) at slice level |
| KPIs | `pins.parents` → **Measurement** table of the PRD → `docs/rr/{track}/requirements/metrics.yaml`. Fields and formulas: `refs/planning/measurement.md` |

## Validation plan (derive checklist)

Build the report’s **Validation plan** from:

- Kernel slice goal / stated outcome
- Every pinned acceptance criterion (AC ids)
- Every in-scope summary row requiring `task-validate: PASS`, or `done`
- Prepare completeness (`prepare_status: complete` + PR map)
- Slice Non-goals / out-of-scope bounds from kernel
- The Experience AC of the slice, as one row
- Every KPI that the parents of the slice name
- Each item that the `not checked:` line of a task report names: Experience, Emits, Stories or a Verify item
- Experience of each closed task whose row has no `kind`, or whose report has no Experience row, as not checked in that task

Do **not** invent criteria absent from kernel / summary / pinned AC / Measurement.

## Rubric

| Check | PASS when | FAIL when |
|-------|-----------|-----------|
| **Slice goal / outcome** | Kernel slice goal / stated outcome is met by the combined task delivery | Goal unmet or only a subset of required outcome |
| **Pinned AC** | Every pinned acceptance criterion has evidence | Any pinned AC missing, deferred without AskQuestion, or contradicted |
| **Task coverage** | Every summary row that is in-scope for Execute has `task-validate: PASS`, or status `done` without a report: built outside **rr-builder**. List those as *not validated here* | Outlined/incomplete/skipped tasks remain, or any task-validate FAIL |
| **Prepare complete** | `prepare_status: complete` and PR map present | Prepare incomplete or PR map missing |
| **Non-goals / bounds** | Slice Non-goals / out-of-scope from kernel respected | Out-of-scope work treated as delivery proof |
| **Experience AC** | Slice report ends with `ux-validate: PASS` | It ends with `ux-validate: FAIL` |
| **KPI computable**, one row each | Each count in its formula has an event that a closed task or the existing code sends, or a data source that is named and exists | A count has neither |
| **Not checked in task N**, one row each | Checked now, by ux-validate at slice level. Emits of a task from before that section: every KPI row is `PASS` or `N/A` | Now seen to be wrong |

A task under **Kept** may have `requirement_ids: []`; that is no finding.

**KPI computable** says that the number can be computed, not that the target is reached: that is known only after launch.

## Verdicts

As in [task-validate.md](task-validate.md) § Verdicts, with these differences:

| Verdict | When |
|---------|------|
| `N/A` | **Experience AC**: there is no `ux-flow.md`, no row is `ui`, and every Experience under *Not checked in task N* is `N/A` too. **Not checked in task N**: as in task-validate.md, or `replaced by task N` ([ux-validate.md](ux-validate.md) § Scope). **KPI computable**: its `due` is after `pins.horizon`, or `brief.md` says that another requirement brings the event; name it |
| `NOT CHECKED` | Only **Experience AC**, **KPI computable** and **Not checked in task N**. For a KPI: no Measurement section, or no `metrics.yaml` |

## Report body

```markdown
---
commit: 3f2a9c1        # HEAD when it was checked
---

# Slice validate — {slice_id}

## Validation plan
- [ ] <kernel goal / AC / coverage / Experience / KPI item>
…

## Results

| Item | Verdict | Evidence |
|------|---------|----------|
| <plan item> | PASS \| FAIL \| N/A \| NOT CHECKED | <cite kernel field / AC id / kpi id + proof> |
…

not checked: <rows, each with its reason>   # only with a NOT CHECKED row

slice-validate: PASS | FAIL | INCOMPLETE
```

- Final line must be exactly `slice-validate:` with one of the three.
- **FAIL** when a row is `FAIL`. **INCOMPLETE** when none is, but a row is `NOT CHECKED`. Else **PASS**.

## INCOMPLETE

Not delivered; `builder_stage` stays `slice_validate`. A terminal stop of the unit `slice-validate` ([run-ledger.md](run-ledger.md) § Terminal), with this question in place of the one there: **one per reason**, with the rows it covers. An answer holds for these rows, or for those of them that the person names:

| Answer | Do |
|--------|----|
| **Make it checkable and run again** | Name what is needed (browser, workbench, `metrics.yaml`; no script to walk → `ux-flow.md`, from **s-ux** `--plan --slice <slice_id>`). When it is there, run slice-validate again, with ux-validate |
| **I have checked it** — not for a KPI | It holds → `PASS`, it does not → `FAIL`, with their name and the date as evidence |
| **Accept as not checked** | Name and date into the row. It stays `NOT CHECKED` |
| **Abort**, or nobody can answer | Stop. Never accept for the user |

Then the final line: a `FAIL` → **FAIL**. Every row that is still `NOT CHECKED` was accepted by name → **PASS**, with the `not checked:` line above it. Else **INCOMPLETE**. Log the answers in the ledger.

## Verdict / cursor

Emit chat announce of `docs/rr/slices/{slice_id}/validate.md`, with its `not checked:` line. On **PASS**, set `builder_stage: delivered` and stop — point engineer to **s-ci** for **residual** unshipped work only (do **not** open PR/MR from builder). Mid-slice / task ships already ran via **ship**. On **FAIL** or **INCOMPLETE**, leave `builder_stage: slice_validate`.

**FAIL** is a terminal stop with the route `rr-planner --replan`, which reads the failed rows from this report: all tasks are closed, so the fix is a new task.

The parent commits both reports as its own writes ([task-run.md](task-run.md) § Parent-owned edits).

## Out of scope

- Per-task Goal/Verify detail → [task-validate.md](task-validate.md)
- Planned mid-slice / task forge ship → [ship.md](ship.md) + **s-ci**
- Re-planning product cascade → **rr-requirements**
- Whether a KPI reached its target
