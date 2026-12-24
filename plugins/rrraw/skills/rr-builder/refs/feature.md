# Feature mode (stage 7 for one task)

**Audience:** `rr-builder` when `payload.mode: feature`. Has one task planned by **rr-planner**, settles its branch, then builds it to task-validate. [adhoc.md](adhoc.md) is the same with another framing.

**Not:** minting or detailing a task, or settling its design (**rr-planner**); the branch of a single step ([feature-branch.md](feature-branch.md)); a whole slice (`--slice`); requirements and docs (**rr-requirements**).

**Pipeline role:** stage 7 of `refs/planning/intake.md`. Stages 5 and 6 run in **rr-planner**, which also refuses when stages 2–4 have not passed. This mode writes no task file and no summary row of its own; stage 7 only updates cursor fields and Verify checkboxes.

## Flow

```
1 plan the task   → rr-planner SKILL, --feature
2 can it be built? → blocked, closed or waiting: ask, or stop
3 branch          → feat/{NNNN}-{short-desc}
4 plan on branch  → same plan here? commit it
5 run loop        → slice-pipeline with scope=task, until task-validate
```

## Procedure

1. **plan the task** — First `git status --porcelain`. Open files of another started task, its code, step plan or cursor → they must not travel with this branch. Ask: commit them on its branch now (recommended), or stop. Nobody can answer → stop. Then spawn one `Task` (`generalPurpose`; model class `author`, `refs/agent-model-classes.md`) with the prompt of § Prompt. No `Task` tool → Read `skills/rr-planner/SKILL.md` in this session with the same purpose; it asks the user itself. When it is finished, go on with step 2: its Next Up does not end this run. Do not mint or detail a task yourself from the refs of that skill. Done: the return block is in `payload.feature`.
2. **can it be built?** — First match wins:

   | The block has | Do |
   |---------------|----|
   | `blocked`, with `questions` | Ask them (Delivery channels of SKILL.md), then step 1 again with the answers. Nobody can answer → stop with the questions |
   | `blocked`, without | Stop. Name `blocked_by` and `next_up`. Build nothing |
   | `state: closed` | Its PR still waits ([slice-pipeline.md](slice-pipeline.md) § Cursor algorithm, first bullet) → steps 3 to 5, with only that left. Else say that it is built, and stop |
   | `waits_for` is not empty | Stop: these tasks have to be built first. Name them and `next_up` |
   | `state: started`, and the task file has `pipeline_granularity: task` | Stop: a Task run started it, and this mode does not read that cursor. Name `rr-builder --task {id}` |
   | Anything else | Not started → [slice-pipeline.md](slice-pipeline.md) § Decision gate. No stop there → go on |

   Done: the task can be built now, or the run stopped before any branch.
3. **branch** — § Branch ensure. Done: HEAD is settled.
4. **plan on this branch** — [slice-pipeline.md](slice-pipeline.md) § Branch and plan. Compare with the `inputs_sum` of the return block, not with the one in `task-summary.md`: that one speaks for the whole slice. Done: the task on this branch is the one that was planned, and its files are committed, unless git ignores them.
5. **run loop** — The block in the ledger ([run-ledger.md](run-ledger.md)), the pack ([context-pack.md](context-pack.md)), then § Run loop. Done: task-validate PASS or hard FAIL.

**Resume in another session:** the same call with `--task {id}`. Step 1 compares a started task and does not change it; the cursor continues where it stopped.

Close with § Finish of [run-ledger.md](run-ledger.md): the result of the build, the planner's `assumed` defaults and `slice_findings`, and the command for each of `more_tasks`: they are planned, not built, and only on this branch until it is merged.

## Prompt

The `Task` knows nothing of this run. Give it:

- `PLUGIN_ROOT` and `REPO_ROOT`, absolute. Paths under `skills/`, `refs/` and `scripts/` start at the first; `docs/rr/`, `.ai/` and every command at the second.
- Read `skills/rr-planner/SKILL.md` and run it with the purpose `--feature`.
- The request in the user's words, `--task {id}` and `slice_id` when known.
- It runs in a `Task`: it cannot ask, returns its questions, and ends with the return block of that skill.
- On a second call also the whole block of the first one, and the answer to each question by its `id`.

## Artifact root

`artifact_root` comes from the return block: `docs/rr/tasks/{slice_id}/` on `rr`, `.ai/tasks/{feature_id}/` on `non_rr`. All durable sidecars resolve under it ([slice-pipeline.md](slice-pipeline.md) § Artifact root). This mode never creates `docs/rr/`. Scratch stays in `.ai/review/<runId>/` and `.ai/refactor/<runId>/`.

## Branch ensure (task-level)

Runs after step 2, because the name needs the task id. Distinct from the per-step [feature-branch.md](feature-branch.md).

**Name:** `feat/{NNNN}-{short-desc}` (task-dedicated; no step token). `{short-desc}` is kebab-case from the task Goal, only `[a-z0-9-]`, at most 6 words. Nothing else from the request reaches a command line.

| Predicate | Action |
|-----------|--------|
| HEAD already matches `feat/{NNNN}-*` of this task, or the engineer confirmed Stay | No-op |
| A branch `feat/{NNNN}-*` of this task exists elsewhere | `git checkout` it, when its name passes [feature-branch.md](feature-branch.md) § Name. The state on this branch counts: step 4 reads it again |
| else | AskQuestion **origin**: `origin/main` \| `origin/master` \| **current branch** → `git checkout --no-track -b feat/{NNNN}-{short-desc} {base}` |

- **Recommend an origin and say why.** `git fetch`, then `git diff --name-only {origin} HEAD` lists what differs there. Recommend the **current branch** in two cases, and say that this PR then builds on the one of that branch, when it has one. Neither holds → the default branch.
  - The summary, this task or a report of a task it depends on is listed, or the PR of such a task is still open: the plan or that code is not on that origin yet. HEAD does not have the commits of that PR either → recommend its branch instead.
  - An uncommitted file is listed, often `registry.yaml` or the summary: git refuses that origin. To build on it, switch before planning: whoever wants that stops this run.
- Step 1 committed the work of another task → the origin is the commit before that one, instead of the current branch. Git refuses it → the current branch; say that the unfinished work is then part of this one.
- Uncommitted work comes along, the planner's files included. Say which other paths come with it.
- Origin is a branch with an open PR → `Ship.base: prior_open_pr`.
- Afterwards the plan stage treats `feat/{NNNN}-*` as **Stay**: one branch for the task, no new one per step.

## Run loop

1. `payload.drive` defaults to `auto`; `--manual` is allowed. `payload.scope` is forced to `task`.
2. Follow [slice-pipeline.md](slice-pipeline.md) with the cursor on the task and paths under `artifact_root`. Skip steps 1 and 2 of its cursor algorithm: step 1 above has done that for this task, and the rest of the slice does not matter here.
3. **Hard stop** after task-validate, PASS or FAIL, and after its pr-validate when a tip was pushed. Never slice-validate or delivered, and no preview checkpoints.

## Done-when

- The task can be built and the branch is settled, or the run stopped with what blocks it and who can resolve it
- The plan that was built is the one on this branch
- Stopped at task-validate PASS or hard FAIL

## Non-goals

- Code first and docs later, or requirements that only live in a task body
- Building on a plan that was returned as `blocked`, or before the tasks it waits for
- A second stage matrix next to [slice-pipeline.md](slice-pipeline.md)
