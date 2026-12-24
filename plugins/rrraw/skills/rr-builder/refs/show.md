# Show

**Owner:** `--show`; the preview checkpoints of a run; writing `docs/rr/slices/{slice_id}/show-{n}.md`.

**Load when:** `payload.mode: show`; at a checkpoint (§ Preview checkpoints).

**Does not:** Build, fix or validate anything. Plan what follows from the feedback (`rr-planner --replan`). Report a KPI result.

## `--show`

Needs a slice with at least one closed task on HEAD. None → stop, and name the branch that has one. It builds nothing, so there is no plan gate and no ledger.

1. **reuse** — The newest show file here has the same `tasks` and the same source ([ux-validate.md](ux-validate.md) § Scope) → no second demo: § Majors, print it, and go to step 6. Done: reused, or a new one is needed.
2. **start** — App and workbench, as in [ux-validate.md](ux-validate.md) § Procedure, steps 1 and 2. Neither can run → write no file. `--show` stops with what is missing; a checkpoint writes the reason to the ledger, and the run goes on. Done: at least one runs.
3. **demo** — Go through what the closed tasks built: the `eac-…` they cite, their stories, a screenshot of each screen (into `.ai/ux/{slice_id}/show-{n}/`; keep it out of git as [ux-validate.md](ux-validate.md) § Procedure says). No browser → `not taken`; the file then says how to look. Done: each closed task that people can see is covered.
4. **metrics** — § Metrics. Done: each KPI of the slice has a value or a reason.
5. **write** — § File, with the number of § Number. Done: the file is on disk.
6. **feedback** — Ask once what the user thinks of it, with the path and how to look. Write each remark as a bullet. Nobody answers → `none`. Done: `## Feedback` is filled.
7. **close** — Print path, how to look and open findings. Next Up `rr-planner --replan`; `## Feedback` is `none` → the table in [run-ledger.md](run-ledger.md) § Finish. `--show` does not commit: say that the next building run does. Done: one Next Up.

## Number

`n` starts at 1 and is one above every show file of the slice, here or on another branch. From the project root:

```bash
slice=docs/rr/slices/{slice_id}
{
  find "$slice" -name 'show-*.md' 2>/dev/null
  git log --all --format= --name-only -- "$slice" 2>/dev/null
} | sed -n 's|.*/show-\([0-9][0-9]*\)\.md$|\1|p' | awk '$1 + 0 > max { max = $1 + 0 } END { print max + 1 }'
```

## File

What `rr-planner --replan` relies on: `skills/rr-planner/refs/replan.md` § Input.

```markdown
---
slice_id: slice-001
tasks: [1, 2, 3]       # all closed tasks on HEAD; the table Shown has the visible ones
commit: 3f2a9c1        # HEAD when it was shown
---

# Show 1: slice-001

## Shown

| Task | What | Screenshot |
|------|------|------------|
| 2 | Pay as a guest (`eac-pay-as-guest`) | `.ai/ux/slice-001/show-1/pay.png` |

## How to look

`npm run dev`, then http://localhost:3000/cart with one item. Stories: `npm run storybook`, `Pattern/PaymentForm`

## Metrics

Demo data, not a KPI result.

| KPI | Reading | From |
|-----|---------|------|
| kpi-guest-completion | 3 / 4 | `checkout_completed`, `checkout_started` in the log sink |

## Open findings

- Major, `checkout`: the error is not announced to a screen reader; due H2

## Feedback

- ux-validate, `checkout`, due H2: "The error is not announced to a screen reader"
- Ana (support), `checkout`: "I did not see that the payment was refused"
```

- **Open findings:** the **Carried** rows of the `ux-validate.md` reports that are still open, and what was not checked.
- No credentials, tokens or personal data, as in [ux-validate.md](ux-validate.md) § Procedure.
- Everything above **Feedback** is written once. An existing file is never overwritten. Bullets may be added to the newest file; what the user says only as long as step 1 would reuse it. The first one replaces `none`. Marks after `→` belong to `--replan`.

### Majors

Every open Major of the `ux-validate.md` reports is a bullet under **Feedback**, once in all show files: `ux-validate` as the speaker, and its `due`. Add what is missing to the newest file when one is written or reused, when a checkpoint is skipped, and at Finish.

A Major is **open** until a newer ux-validate report that looked at the same screen no longer has it, or the task that its bullet names after `→` is closed.

## Metrics

For each KPI of the slice (`refs/planning/measurement.md` § Names and the chain), read what the demo sent from the log sink or the test provider behind the event seam. Give the counts of its formula, or `not read: <reason>`. A KPI without an event: its data source. These numbers come from demo events: never compare them with a target, and never report them as a KPI result.

## Preview checkpoints

In orchestrate with `drive: auto`, for a slice with a `ui` row, unless `--no-ux-checkpoint`. Not with `--next`, `--feature` or `--adhoc`.

| After | Skip when |
|-------|-----------|
| The walking skeleton is closed, and its PR does not wait any more. That is the first `ui` row in table order | A show file has this task in `tasks` |
| **slice-validate** PASS, before [run-ledger.md](run-ledger.md) § Finish | A show file has every closed task of the slice in `tasks`: only § Majors |

1. Run steps 2 to 5 of § `--show`. Under Task run and Isolated step run one Task does it, with the prompt of [ux-validate.md](ux-validate.md) § Prompt.
2. Commit the file as the parent's own write ([task-run.md](task-run.md) § Parent-owned edits).
3. Print path and how to look, and go on. **Never wait for an answer.** What the user says meanwhile becomes a bullet.

- `drive: manual` → offer it as a question instead.
- The summary has no `kind` column → there is no first checkpoint. Say so.

## Done-when

- The show file has every section, or the reason why there is none was reported
- Every number is marked as demo data
- A checkpoint did not hold up the run
