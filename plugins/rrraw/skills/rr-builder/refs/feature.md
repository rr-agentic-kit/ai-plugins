# Feature mode (stage 7 for one task)

**Audience:** `rr-builder` when `payload.mode: feature`. Has one task planned by **rr-planner**, settles its branch, then builds it to task-validate. [adhoc.md](adhoc.md) is the same with another framing.

**Not:** minting or detailing a task, or settling its design (**rr-planner**); the branch of a single step ([feature-branch.md](feature-branch.md)); a whole slice (`--slice`); requirements and docs (**rr-requirements**).

**Pipeline role:** stage 7 of `refs/planning/intake.md`. Stages 5 and 6 run in **rr-planner**, which also refuses when stages 2–4 have not passed. This mode writes no task file and no summary row of its own; stage 7 only updates cursor fields and Verify checkboxes.

## Flow

```
1 plan the task   → rr-planner SKILL, --feature
2 blocked?        → ask and call again, or stop
3 branch          → feat/{NNNN}-{short-desc}
4 inputs          → same slice on this branch? commit the planner's files
5 run loop        → slice-pipeline with scope=task, until task-validate
```

## Procedure

1. **plan the task** — Spawn one `Task` (`generalPurpose`; model class `author`, `refs/agent-model-classes.md`). It Reads `skills/rr-planner/SKILL.md` and runs it with the purpose `--feature`. Pass the request, `--task <id>` when given, `auto` (true under `drive: auto`), and the answers to earlier questions. Say that it runs in a `Task`, so it returns its questions and ends with its return block. No `Task` tool → Read that SKILL.md in this session with the same purpose; it asks the user itself. When it is finished, go on with step 2: its Next Up does not end this run. Do not mint or detail a task yourself from the refs of that skill. Done: the return block is in `payload.feature`.
2. **blocked** — Only on `status: blocked`:

   | The block has | Do |
   |---------------|----|
   | `questions` | Ask them (Delivery channels of SKILL.md), then step 1 again with the answers. Nobody can answer → stop with the questions |
   | No questions: stage 2, 3 or 4, a decision with another decider, more than one task, a failed check | Stop. Name `blocked_by` and `next_up`. Build nothing |

   A `ready` task that is `done` → say so and stop. Done: `status: ready`, or stopped.
3. **branch** — § Branch ensure. Done: HEAD is settled.
4. **inputs** — On `rr`, compute the number of `skills/s-prepare/refs/phase-l1.md` § Inputs sum again. The branch may start from another commit, with another slice or PRD. It differs from the returned `inputs_sum` → stop: `rr-planner --feature --task {id}` on this branch. Do not compare with the number in `task-summary.md` here: that one speaks for the whole slice. Equal, or `non_rr` → commit the planner's `files` first, as one docs commit with only those paths; none, or ignored by git → no commit. Done: the task on this branch is the one that was planned.
5. **run loop** — § Run loop. Done: task-validate PASS or hard FAIL.

**Resume in another session:** the same call with `--task {id}`. Step 1 returns a started task as it is, and the cursor continues where it stopped.

Close with the planner's `assumed` defaults and `slice_findings`, next to the result of the build.

## Artifact root

`artifact_root` comes from the return block: `docs/rr/tasks/{slice_id}/` on `rr`, `.ai/tasks/{feature_id}/` on `non_rr`. All durable sidecars resolve under it ([slice-pipeline.md](slice-pipeline.md) § Artifact root). This mode never creates `docs/rr/`. Scratch stays in `.ai/review/<runId>/` and `.ai/refactor/<runId>/`.

## Branch ensure (task-level)

Runs after step 2, because the name needs the task id. Distinct from the per-step [feature-branch.md](feature-branch.md).

**Name:** `feat/{NNNN}-{short-desc}` (task-dedicated; no step token).

| Predicate | Action |
|-----------|--------|
| HEAD already matches `feat/{NNNN}-*` of this task, or the engineer confirmed Stay | No-op |
| else | AskQuestion **origin**: `origin/main` \| `origin/master` \| **current branch** → `git checkout -b feat/{NNNN}-{short-desc}` from the chosen base |

- Uncommitted work comes along, the planner's files included. Say which other paths come with it.
- Git refuses the switch because a file differs on that base → nothing is lost, HEAD has not moved. Offer the current branch as origin, or stop. Never discard, stash away or overwrite a file to get through.
- Afterwards the plan stage treats `feat/{NNNN}-*` as **Stay**: no rename per step unless the engineer asks.

## Run loop

1. `payload.drive` defaults to `auto`; `--manual` is allowed. `payload.scope` is forced to `task`.
2. Follow [slice-pipeline.md](slice-pipeline.md) with the cursor on the task and paths under `artifact_root`. Skip steps 1 and 2 of its cursor algorithm: step 1 above has done that for this task, and the rest of the slice does not matter here.
3. **Hard stop** after task-validate, PASS or FAIL, and after its pr-validate when a tip was pushed. Never slice-validate or delivered.

## Done-when

- The planner returned `ready` and the branch is settled, or the run stopped with what blocks it and who can resolve it
- The sum still held on the branch that was built (`rr`)
- Stopped at task-validate PASS or hard FAIL

## Non-goals

- Code first and docs later, or requirements that only live in a task body
- Building on a plan that was returned as `blocked`
- A second stage matrix next to [slice-pipeline.md](slice-pipeline.md)
