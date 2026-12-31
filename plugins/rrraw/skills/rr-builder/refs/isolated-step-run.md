# Isolated step run (`auto` × `task` \| `slice`, step granularity)

**Audience:** `rr-builder` orchestrate when `drive: auto` ∧ `scope: task|slice` (includes lone `--task` / `--slice`) **and** the active task has `pipeline_granularity: step` or an in-flight `{NNNN}-{step}.*` sidecar. Every other task uses [task-run.md](task-run.md) (the default). Cursor is inside a remaining **task-step** (`plan → … → step-validate`), not `task_validate` / `slice_validate` / `delivered`.

**Out of this cell:** `--feature` / `--adhoc` (parent-inline), `--manual`, `--auto --next`, `--auto --step`, explicit lane handoffs.

**Isolation:** context only — **same working tree**; never parallel steps; never `git worktree`.

## Ownership

| Owner | Owns |
|-------|------|
| **Parent** | resolve / mode / load; **plan gate**; **decision gate**; **ledger**; **pack**; spawn one `generalPurpose` Task per remaining task-step; **dirty-tree gate** after each return; **ship** / **s-ci**; **pr-validate** (when open tip landed); **task-validate**; **slice-validate** + delivered (`scope: slice` only) |
| **Executor** | That task-step’s inner pipeline `plan → build → refactor → review → step-validate` (resume from cursor `builder_stage` / `step_*_done`). Spec: [executors/step.md](executors/step.md). Prompt: [templates/step-task.template.md](templates/step-task.template.md). Stage contracts: [stage-contracts.md](stage-contracts.md). Executor `ok` does **not** imply CI green. |

Parent does **not** implement the step inline under this cell ([routing.md](routing.md) anti-pattern).

## Loop

```
parent: plan gate, slice-pipeline.md § Decision gate (stop when one fails)
  → settle the branch, then slice-pipeline.md § Branch and plan → ledger block → pack
  → while remaining task-steps in scope:
       spawn generalPurpose Task (step executor) for current step_index
       ← Task returns status ok | needs_ship | recoverable | failed
       dirty-tree gate (git status --porcelain)
         dirty or failed → hard-stop (list paths; do not spawn next; do not silent-commit)
         clean + recoverable → run-ledger.md § Auto-resume → the same step again
         clean + needs_ship → parent ship → re-run step-validate inline (assessment only)
             → parent commits cursor/validate → dirty-tree gate
             → if open tip → parent pr-validate → continue
         clean + ok → if forge miss already handled / no ship needed
             → if open tip landed → parent pr-validate
             → next step or exit loop
  → parent task-validate (+ forge landing)
  → if open tip → parent pr-validate
  → ledger: unit end; first preview checkpoint when due (show.md)
  → scope slice only: next task; none left → parent slice-validate → delivered
```

## Dirty-tree gate

After each Task return (and after parent post-ship commit), parent runs `git status --porcelain`.

| Porcelain | Action |
|-----------|--------|
| **Non-empty** | Hard-stop: list dirty paths; do **not** spawn the next step; do **not** silent-commit. Under this cell, **carry-to-next does not waive** a dirty tree ([task-validate.md](task-validate.md) isolation exception). |
| **Only files of [task-run.md](task-run.md) § Parent-owned edits, On the base**, after a merge with pull | Continue. |
| **Empty** | Continue (next spawn, or parent ship / task-validate). |

**Success path:** executor **commits** step work (app source + this step’s durable sidecars + cursor flags) **before** return so porcelain is empty.

**Failure path:** executor must **not** commit; dirty tree is expected; parent stops.

## `needs_ship`

Executor may return `needs_ship` after writing/committing a forge-miss step-validate report (forge POST stays in parent). Parent runs [ship.md](ship.md) → **s-ci**, re-runs step-validate **inline** (assessment only), commits cursor/validate, dirty-gates, runs [pr-validate.md](pr-validate.md) when an open tip was landed, then spawns the next step Task (or proceeds to task-validate).

## Nested-skill leaf Tasks

The step executor **is** the parent session for nested lane skills — leaf Tasks those skills already document (`refactor-collector`, s-tester `generalPurpose` executors, test-endless catalog leaves, etc.) stay allowed. Executor MUST NOT re-invoke **rr-builder**, MUST NOT spawn sibling step Tasks, MUST NOT run `--add-endless-test`.
