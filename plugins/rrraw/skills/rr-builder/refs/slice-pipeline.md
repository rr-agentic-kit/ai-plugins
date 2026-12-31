# Slice pipeline (builder orchestration)

**Audience:** `rr-builder` parent in **orchestrate**, **feature**, or **adhoc** mode. SoT for lifecycle, plan gate, decision gate, branch/plan commit, cursor algorithm, horizon limit, readiness set, and drive×scope run loop. Stage contracts, durable artifact paths, and refactor build-touched scope live in [stage-contracts.md](stage-contracts.md) (loaded by executors without paying for this file). Isolated step run (`auto` × `task|slice`, step granularity) lives in [isolated-step-run.md](isolated-step-run.md). Handoff load table: [routing.md](routing.md). Feature/adhoc entry + hard stop: [feature.md](feature.md), [adhoc.md](adhoc.md).

## Slice lifecycle

```
slice ready, tasks planned and checked   # rr-planner; § Plan gate
    → [ per task:
          → [ per task-step:
                plan → build → refactor → review → step-validate
                  ⇄ [ ship? ]      # shippable: forge-miss → ship → re-validate (before PASS)
                → forge landing → pr-validate   # when tip pushed; skip never/carry-to-next
              ]
          → task-validate
          ⇄ [ ship? ]              # ship_after = task_validate: same forge loop
          → forge landing → pr-validate   # when tip pushed; skip never/carry-to-next
        ]
  → slice validate              # INCOMPLETE: something could not be checked; not delivered
  → slice delivered              # residual ship boundary → s-ci when nothing shipped mid-slice
```

The task list and the task details come from **rr-planner**. The builder does not write them, and stops at the plan gate when they are missing or out of date.

**Stage contracts, durable paths, and refactor scope:** [stage-contracts.md](stage-contracts.md).

## Cursor persistence (minimal v1)

Prefer extending existing prepare artifacts — no third parallel state file.

| Field | Where | Values / notes |
|-------|--------|----------------|
| `builder_stage` | `{NNNN}.md` frontmatter (active task) and/or `task-summary.md` | `prepare` \| `plan` \| `build` \| `refactor` \| `review` \| `step_validate` \| `ship` \| `pr_validate` \| `task_validate` \| `slice_validate` \| `delivered`. A new task has the first one: it is not started |
| `step_index` | `{NNNN}.md` frontmatter | 0-based index into that task’s **Steps** (omit when stage is task_validate / slice_validate / delivered). **Cross-check:** when in doubt, verify against the highest-existing `{NNNN}-{step}.plan.md` on disk (`{step}` = `step_index + 1` per [plan-schema.md](plan-schema.md)) before trusting frontmatter alone — mismatch → stop and reconcile rather than guessing |
| `step_plan_done` | `{NNNN}.md` frontmatter | `true` \| `false` — applies to current `step_index`; reset to `false` when advancing `step_index` |
| `step_build_done` | `{NNNN}.md` frontmatter | `true` \| `false` — same scope as `step_plan_done` |
| `step_refactor_done` | `{NNNN}.md` frontmatter | `true` \| `false` — same scope as `step_plan_done`; reset when advancing `step_index` |
| `step_review_done` | `{NNNN}.md` frontmatter | `true` \| `false` — same scope as `step_plan_done`; may be reset to `false` after mid-flight refactor migration (see below) |
| `step_ship_done` | `{NNNN}.md` frontmatter | `true` \| `false` — step-scoped ship; treat as `true` when plan `ship_after: never` (non-shippable — nothing to ship; does **not** waive Goal/Verify). Reset when advancing `step_index` |
| `step_pr_validate_done` | `{NNNN}.md` frontmatter | `true` \| `false` — step-scoped pr-validate PASS; treat as `true` when skipped (`never` / carry-to-next). Reset when advancing `step_index`. Missing on mid-flight cursors after an open tip land → treat as **not done** |
| `step_build_base_sha` | `{NNNN}.md` frontmatter | Commit SHA captured at **build** start (`git rev-parse HEAD` before the first build commit). SoT for refactor's build-touched scope (see Orchestrate refactor scope rule). Reset to empty when advancing `step_index` |
| `active_ship_branch` | `task-summary.md` | Last resolved ship head branch (from plan Ship / feature-branch) |
| `ship_base_branch` | `task-summary.md` | Last resolved PR/MR base (`default` branch name or prior open tip) |
| `prepare_status` | `task-summary.md` | `l1` \| `l2` \| `complete`, written by **s-prepare** and **rr-planner**. The builder only reads it (§ Plan gate) |
| `inputs_sum` | `task-summary.md` | What the tasks were cut from, written by **s-prepare**. The builder only compares it (§ Plan gate) |
| `status` of a row and a task | `task-summary.md`, `{NNNN}.md` | Never written by the builder. A task it built is closed by the line `task-validate: PASS` of its report; `done` is set by **rr-planner** and means: built elsewhere, not validated here |

Update fields when a stage’s done-when passes — **before** looping or stopping. Do not invent a second cursor store. Do **not** infer plan/build/refactor/review/ship/pr-validate completion from prose alone — use the booleans (+ Ship section for whether ship / pr-validate apply). Refactor build-touched scope and mid-flight migration rules: [stage-contracts.md](stage-contracts.md).

## Plan gate

Building starts only on a plan that is complete and was cut from the slice as it is now. The gate reads files and changes nothing. First match wins:

| Found | Stop and name |
|-------|---------------|
| No `task-summary.md`, or none with `inputs_sum`, and another branch has the plan: the command of `skills/s-prepare/refs/phase-l1.md` § Inputs sum prints it | That branch: build the slice there. Not `rr-planner` |
| No `task-summary.md`, or no row in it | `rr-planner` |
| `pending_tech` has a `pending` topic | Its `dec-NNN`, decider and blocked tasks; `rr-planner --decisions`, then `rr-planner --prepare` |
| A row is `outlined`, or `prepare_status` is not `complete` | `rr-planner --prepare` |
| No `inputs_sum`, or an empty one: a plan from before it was recorded | `rr-planner --prepare`. The plan does not say what it was cut from; the planner compares the tasks once and writes the number. Do not take it for a match, and do not write it from here |
| `inputs_sum` differs from the number computed now | `rr-planner --prepare`: the slice, the PRD or the flow was edited after the tasks were cut, maybe not for this slice. The planner finds out |
| The numbers are equal | No stop |

- **Compute it** with the command of `skills/s-prepare/refs/phase-l1.md` § Inputs sum. Quoted or not, compare the digits.
- **When:** at the start of every orchestrate run, and under `scope: slice` again before each next task. Not between the stages of one task.
- **Delivered:** the gate is skipped only when `builder_stage` of the summary is `delivered` and every row is closed. A row that is not closed → the slice is not delivered, whatever the field says: run the gate. All closed, and the sum differs → still delivered; say that the slice may have changed and name `rr-planner --prepare`.
- **It is a hard stop in every drive and scope**, terminal in [run-ledger.md](run-ledger.md) § Terminal. `--manual` cannot confirm past it, and a started task stops too: `rr-planner --prepare` keeps started work and proposes a task for what it no longer covers.
- **Only one task matters right now,** its row is `detailed`, it is not started, and what it depends on is closed → also name `rr-builder --feature --task {id}`. It has that task compared alone and builds it without the rest of the slice.
- `--feature` and `--adhoc` do not run this gate: **rr-planner** has compared their one task. § Branch and plan holds for them too.

## Decision gate

When a task that is *not started* is about to start, in every mode and scope that builds, `--next`, `--step`, `--feature` and `--adhoc` included. Before § Branch and plan.

1. **needed** — The ids in `decision_ids` of the task, and the rows of **Decision checkpoints** in `task-summary.md` that have it in `before_task`. A task without `decision_ids` (older format) and no such table → say "decisions not checked" and go on. Done: a list of ids.
2. **look up** — Each in `docs/rr/decisions.yaml`. The backlog wins over the table. First match:

   | Entry | Do |
   |-------|----|
   | Not in the file, or `superseded` | No stop. Name it at Finish |
   | `open`, and `due` at or before the `horizon` of the task, in the order of the posture's set (`refs/planning/decision-horizons.md` § Horizons) | Stop |
   | `open`, and the task has no `horizon` | Stop |
   | Anything else: `assumed`, `decided`, due later | No stop |

   Done: no stop, or each entry that stops is known.
3. **stop** — Name for each its id, question and decider, and `rr-planner --decisions`; an entry with the `owner_skill` of another phase → that skill. Settle nothing here. It is terminal ([run-ledger.md](run-ledger.md) § Terminal); under `scope: slice` the question offers *skip*. Done: asked, or the run ended.

## Branch and plan

For every run that builds, `--feature` and `--adhoc` included. When: the branch of the task is settled ([feature-branch.md](feature-branch.md), or [feature.md](feature.md) § Branch ensure), and nothing is committed or built yet. Under `scope: slice`, again for each task.

0. **bring in closed tasks** — Orchestrate only. A task of the slice is open here and closed on another branch (§ Cursor algorithm, second bullet) → commit the open planning files as in step 3, then `git merge --no-edit` the branch that has it: `origin/{base}` when it is merged, else the newest task branch, which becomes the base (`Ship.base: prior_open_pr`). Never rebase. Conflict → [run-ledger.md](run-ledger.md) § Two versions. Done: every task that is closed somewhere is closed here.
1. **same plan here?** — Only when this run created or switched a branch: that branch may start from an older plan, or from none. Made from the HEAD on which the plan was read → it holds. Else all of this has to be true on the new HEAD:
   - § Inputs sum, computed again, gives the number that § Plan gate accepted, or in feature and adhoc mode the one of the return block. Not on `non_rr`.
   - `{NNNN}.md` and its row are there, and are the ones the run has read. An open file came along unchanged; a committed one does not differ from `git show {branch before}:{path}`; cursor fields, checkboxes and the pointers to sidecars do not count.
   - The tasks it depends on are closed here too. Otherwise their code is missing.

   The branch existed before this run → do not compare. Read this task and its dependencies again on it, once: with § Plan gate and § Cursor algorithm, or in feature and adhoc mode with steps 1 and 2 of [feature.md](feature.md) and `--task {id}`.
   Done: all hold, or step 2.
2. **if not** — Commit and build nothing. Ask: **go back**, or **plan again here** when slice and task exist on this branch. Nobody can answer → stop on this branch and name both.
   - **Go back:** `git checkout` the branch the run came from; open files come along. Make the task branch again from there with `git checkout --no-track -B {branch}`, but only when this run created it and `git rev-list --count {base}..{branch}` prints 0. Otherwise leave it as it is and stop: moving it would drop its commits.
   - **Plan again here:** stop and name `rr-planner --prepare`; in feature and adhoc mode step 1 of [feature.md](feature.md) with `--task {id}`.

   Done: the plan holds on HEAD, or the run stopped.
3. **commit the plan** — First take over what a new branch lacks: [run-ledger.md](run-ledger.md) § Travelling. **rr-planner** does not commit, and neither does `--show`. All open files under `docs/rr/`, whoever wrote them, go into one docs-only commit; on `non_rr` those under `artifact_root` and `.ai/tasks/registry.yaml`. Commit by path, so that a file somebody staged before stays out:

   ```bash
   git add -- docs/rr
   git commit -F - -- docs/rr <<'EOF'   # hooks and message: skills/s-git/refs/commit.md
   {why}
   EOF
   ```

   `git status --porcelain -- docs/rr` is empty → no commit. Any other open path is named and never part of this commit; Task run and Isolated step run stop there with the list, before the first spawn. Name the branch that has the plan now. The commit has files of other tasks → say that the plan of the slice goes along with this branch, and is on no other until it is merged. Done: no planning file is open.

Git refuses a switch because an open file differs on the other side → HEAD has not moved and nothing is lost. Files the builder wrote: [run-ledger.md](run-ledger.md) § Travelling. Others: offer the current branch as base, or stop. Never discard or overwrite a file to get through.

## Cursor algorithm

**Helper CLI (prefer over manual loops):** Run `python3 <PLUGIN_ROOT>/scripts/builder_probe.py cursor --slice-dir "{artifact_root}" [--task "{NNNN}"]` to resolve `active_task`, `granularity`, `next_stage`, `cursor_fields`, `closed_tasks`, `open_tasks`, and `unmet_dependencies` in one JSON call.

**Active task:** the task of `--task {id}`, else the first row that is not closed and whose `depends_on` are all closed (`skills/s-prepare/refs/task-template.md` § State of a task).

- **Closed, but its PR still waits:** `builder_stage` of the task is `task_validate` or `pr_validate`, its PR is open ([task-validate.md](task-validate.md) § Forge landing, tip resolution), and `{NNNN}.pr-validate.md` has no `pr-validate: PASS`. Finish it before the next row: forge landing when the report is not on the tip (step 11), then step 12.
- **Closed on another branch** counts as closed: it is not built again, and the run does not switch to it, except for a PR that waits (first bullet). § Branch and plan step 0 merges it into the branch of the active task. No open task left, and HEAD still lacks one: a task branch → that merge now; the base → stop and name the branch. After `git fetch`, run:

  ```bash
  python3 <PLUGIN_ROOT>/scripts/builder_probe.py closed-branches --slice-id "{slice_id}" --default-branch "{default}" [--left-out "{ref}:{start}" ...]
  ```

  For the task whose own branch HEAD is on, only the report in the working tree decides. Of another branch and its remote, the one that is ahead counts, and only when it is the base, when it is the `branch` of that task in a ledger block (on HEAD or a local branch), or when its PR is open or merged.

  Any other branch may be an attempt that nobody wants, or the forge cannot be asked. So may one whose PR was closed without a merge, whatever the ledger says. It does not count, and is no reason to stop, until its task is the active one. Then ask: **use it** (it counts), or **leave it out** and build the task here. Log the answer with the name of the branch under `decisions` of that task's block, and do not ask about this branch again: that answer goes before every rule above. Nobody can answer → terminal stop that names the branch.

  A branch whose `derived_from_left_out` list is non-empty in the JSON above is built on a left-out branch and does not count either; name its task in the question (pass `--left-out "{left_out_ref}:{start}"` where `start` is the ledger block's `start`, or the PR base; no PR → ask).

- Before the first stage of a run on this task, whichever stage it is, in this order: § Decision gate, only when it is not started; § Branch and plan; its block in the ledger ([run-ledger.md](run-ledger.md)); its pack ([context-pack.md](context-pack.md)).
- With `payload.to`, only rows up to that horizon count (§ Horizon limit). A task that was skipped in this run does not count.
- A given task that is closed, and whose PR does not wait → say so and stop.
- A given task with a dependency that is not closed, or no row that qualifies although one is not closed → stop, and name what has to be built first.

Probe order — **first match wins** (this is the **next** stage for `scope: next`, and the head of the remaining path for `scope: step` / `task` / `slice`). Read only frontmatter fields above + current step plan **Ship** when noted — do **not** invent completion from scanning step markdown narrative.

1. **No pin-complete kernel / no `slice_id`** → stop or AskQuestion (need plan freeze / path).
2. **Plan not ready or out of date** (§ Plan gate) → **hard stop** with the route it names. Nothing is built or written. Probe again in the same run only after a person answered *continue*.
3. **Active task** has next **task-step** with `step_plan_done` ≠ `true` → **plan**.
4. **`step_plan_done: true` and `step_build_done` ≠ `true`** → **build**.
5. **`step_build_done: true` and `step_refactor_done` ≠ `true`** → **refactor** (full **s-refactor** per scope rule above; apply mid-flight migration reset after done-when when prior `step_review_done` was `true`).
6. **`step_refactor_done: true` and `step_review_done` ≠ `true`** → **review** (`--fix --all --endless`).
7. **`step_review_done: true`** → **step-validate** (until PASS recorded for this step).
8. **While on step-validate** — Run [task-validate.md](task-validate.md) for step scope (incl. Ship-intent review when `never`; Forge/PR when shippable). Branch table:

   | Condition | Action |
   |-----------|--------|
   | **Forge / PR FAIL** ∧ `ship_after: step_validate` ∧ `step_ship_done` ≠ `true` | **Ship** ([ship.md](ship.md)); after ship done-when → return here (re-validate). Under `drive: auto`, chain ship → re-validate without asking. |
   | Other **FAIL** | Leave `builder_stage: step_validate`; hard-stop chaining under `scope: step\|task\|slice`. |
   | **PASS** ∧ `ship_after: never` | `step_ship_done` / `step_pr_validate_done` satisfied (skip) → go to 10. |
   | **PASS** ∧ shippable | Open PR already proven; `step_ship_done` should be `true`. Satisfy **forge landing** ([task-validate.md](task-validate.md) Forge landing — s-ci push validate+cursor docs onto open tip, **or** carry-to-next) → go to 9. Do **not** enter ship-after-PASS for the forge-miss gate (`ship_after: step_validate` create path stays before PASS). |

9. **While on pr-validate (step)** — After forge landing. Branch table:

   | Condition | Action |
   |-----------|--------|
   | Carry-to-next / no open tip | Skip; set `step_pr_validate_done: true` → go to 10. |
   | Open tip just landed | `builder_stage: pr_validate`; run [pr-validate.md](pr-validate.md) (wait → PASS or fix→re-push→re-poll). |
   | **PASS** | Write `{NNNN}-{step}.pr-validate.md`; `step_pr_validate_done: true` → go to 10. |
   | Recoverable stop (forge down, checks still running) | Leave `pr_validate`; [run-ledger.md](run-ledger.md) § Auto-resume. |
   | Hard-stop (epoch cap / unrecoverable / decline) | Leave `pr_validate`; do not advance. |

10. **Advance** — Only after pr-validate PASS/skip (shippable push path) or never-ship path:

   | Condition | Action |
   |-----------|--------|
   | More steps remain | Next `step_index`; set `step_plan_done` / `step_build_done` / `step_refactor_done` / `step_review_done` / `step_ship_done` / `step_pr_validate_done` to `false` (also reset `step_build_base_sha`). |
   | No more steps | **Task-validate** (under `scope: step`, still in-boundary — do **not** stop; continue into step 11). |

11. **While on task-validate** — Same forge loop for any step plan with `ship_after: task_validate` and ship not done (AskQuestion once if several Ship blocks). Branch table:

   | Condition | Action |
   |-----------|--------|
   | Other **FAIL** | Hard stop. |
   | **PASS** | Satisfy **forge landing** for the task-validate report ([task-validate.md](task-validate.md) Forge landing — including when no step used `ship_after: task_validate`, land onto **last open step Ship PR** / `active_ship_branch`). |
   | **PASS** ∧ forge landing pushed | → step 12 (pr-validate task). |
   | **PASS** ∧ never / carry-to-next | Skip pr-validate → final-task-step close / next. |
   | **Final task-step close** | Tip (or carry-to-next) must include **both** last-step `{NNNN}-{step}.validate.md` and `{NNNN}.task-validate.md` before stopping `scope: step` / `task` (SoT: Scope stop boundaries below); when tip was pushed, also require task pr-validate PASS. → next task or step 13. |
   | **Feature mode: PASS** (+ forge landing + pr-validate when tip pushed) or hard FAIL | **Stop** (do not go to step 13). Under `scope: step`, task-validate PASS + forge landing (+ pr-validate when pushed) is the stop boundary when this was the final task-step (or when the run entered with cursor already on `task_validate`). |

12. **While on pr-validate (task)** — Same as step 9 for task scope ([pr-validate.md](pr-validate.md) → `{NNNN}.pr-validate.md`). Skip when never/carry-to-next. PASS → final-task-step close / next task or step 13.

13. **All tasks validated** → **slice validate** (orchestrate `scope: slice` only — skip under feature and adhoc). INCOMPLETE → not delivered; ask what [slice-validate.md](slice-validate.md) § INCOMPLETE offers.
14. **Slice validate PASS** → the second checkpoint of [show.md](show.md) § Preview checkpoints, then stop: **slice delivered** → point engineer to **s-ci** only for residual unshipped work (do **not** open PR from builder). Mid-slice ships already handed off via **ship**.

Explicit lane flag wins over this cursor even if `builder_stage` says otherwise ([input-resolution.md](input-resolution.md)).

**Endless review hard-stop:** if review exits at `--max-epochs` without clear/`warnings-only`, or ends `blocked` → leave `step_review_done` unset; hard-stop the orchestrate chain (do not advance to step-validate).

**Review sidecar hard-stop:** never set `step_review_done: true` and never advance past review unless `docs/rr/tasks/{slice_id}/{NNNN}-{step}.review.md` exists after endless success. Missing sidecar = incomplete review (treat as hard-stop, not a soft skip).

**After a task:** finish its unit in the ledger; then the first checkpoint of [show.md](show.md) § Preview checkpoints, when it is due; then stop at the scope boundary, or go on with the plan gate.

## Scope stop boundaries

**SoT for scope stop boundaries + last-step equivalence.** Other sites (SKILL.md, README, routing.md) carry one-line pointers only — update this table first, then pointers. Forge-landing mechanics SoT: [task-validate.md](task-validate.md) Forge landing.

| `scope` | Stop when |
|---------|-----------|
| `next` | Cursor-next stage done-when met (no chaining) |
| `step` | **Non-final** task-step: step-validate PASS + forge landing + **pr-validate PASS** when an open tip was landed this run (skip pr-validate on never/carry-to-next). **Final** task-step (no more steps after advance), **or** cursor already on `task_validate`: continue through **task-validate PASS** + forge landing of **both** last-step and task validate sidecars onto tip (+ **pr-validate PASS** when tip pushed) — same stop as `scope: task` for that run. A plan that is not ready stops the run at cursor step 2. **Anti-trigger:** do **not** park `builder_stage: task_validate` and exit `--step` after the last step’s step-validate PASS; do **not** stop `--step`/`--task` with validate docs only on disk; do **not** advance past a landed open tip with failing/pending CI. |
| `task` | Active task reaches task-validate PASS + forge landing (+ pr-validate when tip pushed) (all its steps + task-validate). **Feature mode** always uses this boundary and **must not** advance to slice-validate / delivered. |
| `slice` | Slice validate PASS → delivered (or hard stop). Replaces retired `--full`. Not used under `--feature` / `--adhoc`. |
| `slice` with `payload.to` | No open row is left whose `horizon` is at or before it. § Horizon limit |

**Last-step equivalence:** On the final task-step, `scope: step` ≡ `scope: task` through task-validate PASS **and** forge landing of last-step + task validate reports onto the open tip (or carry-to-next) **and** pr-validate PASS when tip was pushed — then stop (do not enter next task / slice-validate). Mid-task steps keep the narrower step-validate + forge-landing + pr-validate boundary.

### Horizon limit

`--to <horizon>` is a limit on `scope: slice`; every other rule for `slice` holds.

1. **check** — Before anything is built. The horizon belongs to the set of `pins.posture`, or of the track's posture in `docs/rr/decisions.yaml` when the kernel has no pin (`refs/planning/decision-horizons.md` § Horizons). It does not → stop and list the set. No posture on record → stop and name `--slice`. An open row without a horizon, in the row and in the file → stop, and name `--slice` or `--task {id}`. Done: every open row has a horizon.
2. **run** — Each open task whose `horizon` is at or before the limit. Done: none is left.
3. **boundary** — No open row left in the whole slice → slice-validate, as with `--slice`. Else stop; no slice-validate. Next Up: `rr-builder --show` when the slice has a `ui` row, else `rr-builder --to` with the next horizon that has an open row.

## Readiness set (`drive: manual`, `scope: slice`)

From the cursor algorithm over **remaining** stages until **delivered**:

| Class | Rule |
|-------|------|
| **ready** | Stage whose prior done-when is met (no open prereq) — runnable now |
| **blocked** | Stage whose prior done-when is unmet — list with prereq for guidance; **not** offered as runnable |
| **`(next)`** | Suffix on the ready item that the cursor algorithm would pick under `scope: next` — exactly one label when a next stage exists |

Linear pipeline usually yields **one** ready stage (that item is also **`(next)`**). Still list the remaining blocked path. AskQuestion **only** among the ready set — never offer blocked stages as executable choices. When presenting the ready list (AskQuestion options or prose), mark that cursor stage as e.g. `build (next)` so the engineer sees which choice `--next` would have run. Under `manual` × `step` / `task`, present only stages within the current scope boundary the same way.

## Isolated step run (`auto` × `task` \| `slice`)

Moved to [isolated-step-run.md](isolated-step-run.md) — load only when the active task has `pipeline_granularity: step` or an in-flight `{NNNN}-{step}.*` sidecar. Default for `auto` × `task|slice` is [task-run.md](task-run.md).

## Orchestrate run loop (drive × scope)

Resolve `payload.drive` / `payload.scope` defaults in [input-resolution.md](input-resolution.md). Then:

```
resolve flags + cursor
  → probe cursor / readiness set
  → decide drive × scope:
       auto × next  → execute next stage → stop at done-when
       auto × step  → execute → re-probe → repeat until step boundary (or hard stop)
       auto × task  → Task run (task-run.md); Isolated step run (isolated-step-run.md) for step granularity; until task-validate PASS (or hard stop)
       auto × slice → the same for each task, then slice-validate, until delivered (or hard stop)
       manual × next → show next stage (AskQuestion confirm/edit) → execute that one → stop
       manual × step|task|slice → AskQuestion before each stage; under slice keep ready-vs-blocked with (next); stop at scope boundary
```

| Cell | Behavior |
|------|----------|
| **auto × next** | Run cursor-next stage (may load multiple nested skills/refs **in order** within that stage’s done-when). Persist cursor. **Stop** — do not chain. |
| **auto × step** | Same execute as next, then **loop** until the **step** scope boundary (non-final → step-validate PASS + forge landing + pr-validate when tip pushed; final step or cursor on `task_validate` → task-validate PASS + forge landing of last-step + task reports + pr-validate when tip pushed). Parent-inline (not Isolated step run). |
| **auto × task** | **Task run** ([task-run.md](task-run.md)) by default. With step granularity **Isolated step run** ([isolated-step-run.md](isolated-step-run.md)): one sequential step Task per remaining task-step → dirty-tree gate → parent pr-validate when tip open → parent task-validate (+ ship / pr-validate as needed) until task-validate PASS (+ pr-validate when tip pushed), or hard stop. |
| **auto × slice** | The same for each remaining task in turn, then parent slice-validate → **delivered**, or hard stop (validate FAIL, missing kernel, dirty-tree gate, refactor stop, endless review max-epochs, user cancel). Silent chaining requires `drive: auto`. |
| **manual × next** | Present only the next logical stage; wait for confirm/change; execute that one; then wait again or stop if user declines. **Never** execute without confirm. |
| **manual × step** / **task** / **slice** | Same boundaries as auto counterparts; AskQuestion before each stage execute. Under `slice`, list remaining stages as **ready** vs **blocked** (+ prereq); mark the cursor stage **`(next)`**; AskQuestion among **ready** only; execute chosen; re-list until decline / delivered / hard stop / boundary. **Never** offer blocked as runnable. Parent-inline (not Isolated step run). |

**Hard stop** ends any loop, by the rules of [run-ledger.md](run-ledger.md) § Terminal: plan gate, decision gate, pack too large or not measured, stage failure, validate FAIL, pr-validate hard-stop, dirty-tree gate (isolation cell), missing inputs, conflicting flags, endless review epoch cap without clear exit, user decline. A **recoverable** stop does not: § Auto-resume there. Every end of a run closes with its § Finish. Persist `builder_stage` / `step_index` / `step_*_done` after each successful done-when before the next probe.

**Handoff:** skip this loop — [routing.md](routing.md) handoff table; stop at nested done-when. Drive/scope do not mutate handoff lanes.

**Feature / adhoc:** [feature.md](feature.md) enters this loop with `scope: task` and paths under `artifact_root`, **parent-inline** (not Isolated step run), from cursor step 3 on; hard-stop after task-validate and its pr-validate (steps 11 and 12) — never slice-validate / delivered.
