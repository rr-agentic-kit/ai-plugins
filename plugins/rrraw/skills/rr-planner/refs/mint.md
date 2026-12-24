# mint

**Owner:** Stages 5 and 6 of `refs/planning/intake.md` for one task: find or mint it, write it in full, give it a row, and hand it over.

**Load when:** `--feature`, `--adhoc`; stages 5 and 6 of `--intake`; each task that `--protect` or `--replan` adds.

**Does not:** Cut a slice into tasks (`--prepare`). Write requirements or AC (**rr-requirements**). Write code or a step plan, or create a branch: that is stage 7, **rr-builder**.

## `--feature` or `--adhoc`

Same procedure, same gates.

| | `--feature` | `--adhoc` |
|--|-------------|-----------|
| The request is | Planned | Urgent or unplanned |
| Pace | Normal | Finish in this session. No gate is skipped for it |
| Folder without `docs/rr/` | `.ai/tasks/{feature_id}/` | `.ai/tasks/{adhoc_id}/` |

## Procedure

1. **preflight** — Situate per `refs/planning/intake.md` § Situate. On `rr`, stages 2–4 have to pass. One does not → mint nothing, name the stage, and stop with the **rr-requirements** flag from § Absorb / Next Up of that file. A requirement that the frozen slice does not pin has not passed stage 4: `rr-requirements --intake` asks whether it goes into this slice, into the next one, or stays in the docs. A fix that restores what an AC already describes changes no document, so it passes. Done: passed, or stopped.
2. **root** — On `rr`, `docs/rr/tasks/{slice_id}/` of the slice in the payload. No open slice → ask which existing one to use; none is picked → stop, `rr-requirements --freeze-slice`. Without `docs/rr/`, the folder in the table above: a kebab-case name from the title, unique under `.ai/tasks/`; with `--task`, the folder that has the task. Never create `docs/rr/`. Done: `artifact_root` is known.
3. **find** — Look for a task that already covers the request: the id after `--task`, else a row, a file without a row, or a stub. An id that is nowhere → stop; name the branch `feat/{NNNN}-*` when there is one, the task may be on it.

   | Found | Do |
   |-------|----|
   | Started (`skills/s-prepare/refs/tech-decisions.md` § Settle a topic, step 5) | Do not change the file. Add its row when it has none, then step 8 |
   | `done`, and the request wants more than it did | A new task |
   | `detailed`, not started | Compare it with the slice, its AC and `ux-flow.md` as they are now. It still matches → as for a started one. It does not → write it again under the same id |
   | An `outlined` row, a stub, or a file without **Steps** or **Verify / done** | Write it under its id |
   | Nothing | Allocate an id: `skills/s-prepare/refs/task-template.md` § Id allocation. Without `docs/rr/`, the same rule inside `.ai/tasks/` |

   Done: one task id, new or existing.
4. **size** — `skills/s-prepare/refs/task-grain.md` makes more than one task of it, or it needs a foundation part ([foundation.md](foundation.md) § Parts) that neither the code nor a task has. On `rr` → mint nothing and stop: `rr-planner --prepare` cuts it. Without `docs/rr/` → propose the split and write the task the user picks; list the others. Done: one task, or stopped.
5. **settle** — A mechanism, stack or UX-shape that nothing settles yet → [decisions.md](decisions.md) from step 3. Still `open` and due → stop before the file is written; name the `dec-NNN` and its decider. Without `docs/rr/` there is no backlog: the same ask rule, and the answer goes into **Obligations** of the task. Done: nothing is left to invent.
6. **write** — The file per `skills/s-prepare/refs/task-template.md`, with all its sections, and on `rr` its row in the same edit (§ Row). Leave `builder_stage: prepare`, `step_index: 0` and every step flag `false`. Any other stage says that the builder has started: the task then escapes the check, and `--prepare` no longer corrects it. Then run `skills/s-prepare/refs/compatibility-gate.md`; without `docs/rr/`, skip its rows about pins, the constitution and the summary. A FAIL that cannot be fixed here → set the row to `outlined` and stop. Done: the gate passes.
7. **brief** — `brief.md` of the slice exists → refresh its § Task map and § Decisions ([slice-brief.md](slice-brief.md)). Missing → leave that to `--prepare`. Done: it matches the summary, or there is none.
8. **check** — On `rr`, § Gate for one task. The script reads only `docs/rr/`: elsewhere the compatibility gate is the last one. Say so. Done: passed, or the misses are listed.
9. **return** — § Return. Done: handed over.

## Row

On `rr` every task has a row in `task-summary.md` (`skills/s-prepare/refs/summary-template.md`): status `detailed`, its `kind` and `horizon`, placed by the order rules of `skills/s-prepare/refs/sequencing.md`. It gets a `pr_group` of its own with a line in the PR map, because it is built on its own branch.

- **No summary yet** → write one with this row, `prepare_status: l1` and no `inputs_sum`. `--prepare` resumes it and adds the rest of the slice.
- **Do not write `inputs_sum`,** and leave `prepare_status` as it is. The sum vouches for all tasks of the slice; here only one was compared.
- **The task delivers and unlocks nothing the slice pins** → `requirement_ids: []` and a line under **Kept**. Without that line it looks like a mistake, and the next `--prepare` cannot tell why it is there.

```markdown
| 12 | Receipt shows the total with tax | [3] | [] | detailed | g3 | the receipt matches its AC again | other | B2 |

**Kept:**

- 12: fix, PRD-2.4

| g3 | [12] | a fix, built on its own |
```

## Gate for one task

Run the command of SKILL.md § Check, and read the rows of [check.md](check.md) § Manual rows that look at a single task. The gate is passed when:

- no finding has the id of this task in `task` or names it in its message, for example in a cycle;
- no error with `task: null` kept its rules from being checked: `slice.yaml`, `decisions.yaml` or the task table could not be read;
- each of those manual rows holds for it.

Fix what fails by its code, at most 2 cycles. Everything else is about the rest of the slice, such as `brief_missing` or `requirement_unmapped` before the slice was prepared. It does not hold up this task: list it with `rr-planner --prepare`.

## Return

```yaml
status: ready | blocked
blocked_by: null          # stage 2 | stage 3 | stage 4 | size | dec-NNN | question | check
questions: []             # each with 2-3 options, what each one implies, the recommended one first
project_kind: rr | non_rr
task_id: "0012"           # null when there is no task yet
artifact_root: docs/rr/tasks/slice-001/
slice_id: slice-001       # null without docs/rr/
feature_id: null          # or adhoc_id; the folder name without docs/rr/
created: true             # false: the task was there before
inputs_sum: "2837465120"  # of the files as they are now; null without docs/rr/
files: []                 # written in this run
assumed: []               # defaults taken
slice_findings: []        # about the rest of the slice
next_up: "rr-builder --feature --task 12"
```

`inputs_sum`: the command of `skills/s-prepare/refs/phase-l1.md` § Inputs sum, at the end of the run. It is reported here, not written to the summary.

**In a `Task`** nobody can be asked. Collect the questions, return `blocked` with them, and write nothing that depends on the answers. The caller asks and calls again with the answers; continue from there. Do not pick for the user, except where the ask rule allows a default: that one goes under `assumed`.

**In a direct run** ask, and close with the same facts in plain words. Next Up is `rr-builder` with the flag of this run and `--task {id}`, also for a started task. A `done` one has nothing left to build: say so.
