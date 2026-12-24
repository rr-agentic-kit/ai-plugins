# Feature branch for task-steps

**Audience:** `rr-builder` orchestrate **plan** stage (before writing the step plan). Naming SoT + ensure procedure.

## Name (SoT)

```
feat/{NNNN}-{step}-{short-desc}
```

| Token | Meaning |
|-------|---------|
| `{NNNN}` | Zero-padded task id (same as `{NNNN}.md` stem) |
| `{step}` | **1-based** Steps list item (`step_index + 1`) |
| `{short-desc}` | Kebab-case from the step’s Goal (≤6 words, only `[a-z0-9-]`) |

**Names from git, the forge or a file:** put a branch into a command only when it matches `^[A-Za-z0-9][A-Za-z0-9._/-]*$`, and `start` only when it is hex; quote both. Another name → stop and name it. A branch that was left out ([slice-pipeline.md](slice-pipeline.md) § Cursor algorithm) has the name of `TARGET` → add `-2` to `TARGET`.

Step granularity only; under Task run use **Task-run branch** below.

**Anti-trigger:** Do **not** invent alternate shapes (`feat/<prose>`, `feat/<slice>-…`, ticket-only names). Do **not** defer branch create to a human ask after build.

## When to run

At **plan** stage start — before writing `{NNNN}-{step}.plan.md`. Re-check is a no-op when HEAD already matches the convention for this task-step.

**Feature- and adhoc-mode Stay:** when `mode` is `feature` or `adhoc` and HEAD is already `feat/{NNNN}-*` from [feature.md](feature.md) § Branch ensure, **Stay**: one branch for the whole task. No step-suffixed `TARGET`, no tip-chain; those are for orchestrate.

## Ensure procedure

0. **Precondition:** Confirm every nested skill directory this stage's Loads row names ([routing.md](routing.md) **Orchestrate stage → load** / [slice-pipeline.md](slice-pipeline.md) Stage contracts) exists on disk at the path those tables give: `skills/s-<lane>/SKILL.md` under the plugin root. Missing → stop with a one-line reason (`SKILL.md` Missing ref rule) **before** any checkout/branch mutation below — do not `EnterWorktree` / create / rename a branch for a stage whose nested skill can't run.
1. Resolve repo root; `git branch --show-current` → `HEAD_BRANCH`. Read `payload.drive` from the run (orchestrate / feature / adhoc).
2. Build `TARGET=feat/{NNNN}-{step}-{short-desc}` from the step Goal (kebab).
3. Branch on `HEAD_BRANCH` — **first match wins**:

| Predicate | Action |
|-----------|--------|
| `HEAD_BRANCH` is `main` or `master` | `git checkout -b TARGET` (dirty tree OK — **must** carry uncommitted work onto the new branch, including orphaned `docs/rr/tasks/**` / `artifact_root` validate reports, Verify checkbox flips, and cursor frontmatter from a prior step’s carry-to-next — [task-validate.md](task-validate.md) Forge landing). Done when HEAD is `TARGET`. |
| `HEAD_BRANCH` is a harness-created isolation/scaffold branch (e.g. session `EnterWorktree` default naming) — no commits beyond its base, does **not** match `feat/{NNNN}-*` | Treat as the `main`/`master` row: `git checkout -b TARGET` (or rename in place). Disposable session-only branch, no shared history to preserve. Done when HEAD is `TARGET`. |
| `HEAD_BRANCH` equals `TARGET`, or is the `branch` the parent settled for this step | No-op. Done. |
| `mode: feature` or `adhoc`, and `HEAD_BRANCH` matches `feat/{NNNN}-*` | **Stay**. Done. |
| `HEAD_BRANCH` matches `feat/{NNNN}-{step}-*` but ≠ `TARGET` | AskQuestion: rename to `TARGET` \| keep current \| abort plan. (Same-step rename — still Ask even under `drive: auto`.) |
| `mode: orchestrate`, **`drive: auto`** and `HEAD_BRANCH` matches `feat/{NNNN}-*` (same `{NNNN}`) and does **not** match `feat/{NNNN}-{step}-*` (prior / other-step tip) and ≠ `TARGET` | **Auto tip-chain:** `git checkout -b TARGET` from current HEAD (dirty tree OK — same carry-to-next rule as main/master). **Do not** AskQuestion. Done when HEAD is `TARGET`. Record chain in plan Risks if useful. |
| `mode: orchestrate`, and `HEAD_BRANCH` is the branch of another task of the same slice | The row for it in § Task-run branch, with this `TARGET`. `drive: auto` → no question. `drive: manual` → AskQuestion with that row as the recommendation; offer **New from base** only when the base has the plan |
| Any other branch | AskQuestion (see **Probe**). **Stop-rule:** do not invent a silent checkout/create under `drive: manual` or off-task branches. |

4. Optional: **Read** `skills/s-git/refs/safety.md` only if a rename/`-D` path is chosen — do not run squash/worktree/cleanup here.

**Anti-trigger / stop-rule:** Under orchestrate with `drive: auto`, never AskQuestion the Probe when HEAD is already `feat/{NNNN}-*` for this task and `TARGET` is the next (or different) step suffix — tip-chain is mandatory. Do **not** stall auto×step / auto×task / auto×slice on “stay \| new from base \| rename”.

## Probe (not on main/master; not after auto tip-chain)

AskQuestion options (Delivery channels: text fallback OK) — **skip entirely** when the auto tip-chain row matched:

1. **Stay** — continue plan on current branch (record branch name in plan Risks).
2. **New from base** — create `TARGET` from `main`/`master` (confirm base; **must** stash/carry uncommitted task sidecars — same carry-to-next rule as the main/master row).
3. **Rename to convention** — rename current branch to `TARGET` (confirm; safety.md if destructive).
4. **Abort plan** — stop; do not write plan sidecar or set `step_plan_done`.

## Done-when

- HEAD is settled per table/probe **and** either matches `TARGET` or engineer explicitly chose **Stay** (manual / non-chain only).
- Then [slice-pipeline.md](slice-pipeline.md) § Branch and plan, and after it write the plan sidecar ([plan-schema.md](plan-schema.md)). After auto tip-chain, default `Ship.base` per [plan-schema.md](plan-schema.md).

## Task-run branch

**Audience:** Task run **plan** phase (`pipeline_granularity: task`, [task-run.md](task-run.md)). One branch per task, not per step.

Name: `feat/{NNNN}-{short-desc}` — `{short-desc}` is kebab-case from the task Goal (≤6 words, only `[a-z0-9-]`). Set `TARGET` to it, then first match wins:

| Predicate | Action |
|-----------|--------|
| `HEAD_BRANCH` equals `TARGET`, or is the `branch` the parent settled for this task | No-op |
| `HEAD_BRANCH` matches `feat/{NNNN}-*` (same task), and it was not left out | **Stay**; record the branch in plan Risks; no AskQuestion |
| Another branch `feat/{NNNN}-*` of this task exists, and it was not left out ([slice-pipeline.md](slice-pipeline.md) § Cursor algorithm) | `git checkout` it. |
| `HEAD_BRANCH` is `main`/`master` or a harness scaffold branch (no commits beyond base) | `git checkout -b TARGET`; carry uncommitted `docs/rr/tasks/**` sidecars |
| `HEAD_BRANCH` is the branch of a task that was skipped, in this run or by its ledger block | `git checkout --no-track -b TARGET {start}`, with `start` of its ledger block. `Ship.base: prior_open_pr` when that commit has the work of a task whose PR is still open, else `default` |
| `HEAD_BRANCH` is the branch of another task of the same slice | No AskQuestion. Its PR is merged → `git fetch`, then `git checkout --no-track -b TARGET origin/{base}`, with the base it was merged into (gone, or merged itself → the default branch). Its PR was closed without a merge → ask as in [slice-pipeline.md](slice-pipeline.md) § Cursor algorithm; **leave it out** → its task is open again: find the active task anew, and `git checkout --no-track -b TARGET {start}` for that one, with `start` of the block of the left-out branch (none → the default branch). Otherwise → `git checkout -b TARGET`, `Ship.base: prior_open_pr` |
| Any other branch | AskQuestion per **Probe** above |

Whether a PR is merged: ask the forge through `skills/s-ci/SKILL.md`. After a squash merge git alone does not show it.

Then [slice-pipeline.md](slice-pipeline.md) § Branch and plan. The new branch does not start at the old HEAD → [run-ledger.md](run-ledger.md) § Travelling.

Ship block: `branch` = settled HEAD, `base` = `default` unless the table says otherwise.

## Non-goals

- Worktree-per-step (optional via **s-git**, not required here).
- Squash, merge, force-push, prune — **s-git** / **s-ci**.
- Opening PR/MR — **s-ci** via orchestrate **ship** ([ship.md](ship.md)); plan **Ship.branch** only **records** this TARGET for that handoff.
