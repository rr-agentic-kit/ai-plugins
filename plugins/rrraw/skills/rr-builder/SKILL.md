---
name: rr-builder
description: /rr-builder — orchestrate slice build (prepare→ship→validate) or hand off to a single lane; --intake walks pipeline; --feature/--adhoc run to task-validate after gates.
disable-model-invocation: true
allowed-tools: Read, Write, Edit, Grep, Glob, Bash, Task, AskUserQuestion, TodoWrite
---

# rr-builder

**Human overview:** [README.md](README.md)

## Purpose

**Orchestrate** building a pin-complete execute-slice for software engineers: prepare → per-task plan/build/refactor/review/validate → optional planned **ship** (s-ci handoff) → **pr-validate** (CI wait/fix after tip push; optional post-PASS s-ci `--merge-pull` / `--smerge-pull` when `--merge` / `--smerge`) → slice validate → **delivered** residual. Drive (`--auto` \| `--manual`) × scope (`--next` \| `--step` \| `--task` \| `--slice`) control confirm gates and how far one run advances. **`--intake`** walks the shared docs→task pipeline (peer rr-requirements SKILL for stages 2–4); **`--feature`** (planned) / **`--adhoc`** (urgent) mint/detail one task and run to **task-validate** only after intake stages PASS. With an explicit lane flag, **hand off** to exactly one nested skill and stop (drive/scope ignored). **Durable** artifacts under `docs/rr/tasks/` or feature/adhoc `artifact_root` (tasks, plan/refactor/review/validate/pr-validate sidecars). **Scratch:** `.ai/review/<runId>/`, `.ai/refactor/<runId>/` (in-run only; not terminal SoT).

## When to use

- Continue or resume a frozen slice (orchestrate: no lane flag; defaults `drive=auto`, `scope=step`)
- Intent via `--intake` (pipeline), `--feature` (planned post-pipeline), or `--adhoc` (urgent post-pipeline) when gates PASS
- Run without confirms (`--auto`), only the cursor stage (`--next`), one task-step (`--step`; final step ≡ `--task`), one task (`--task`), or until delivered (`--slice`)
- Explicit single-lane work: `--prepare` / `--coder` / `--tester` / `--security` / `--review` / `--refactor` / `--add-endless-test`
- Task-step plan (knowledge only) or build (code + tests) under orchestrate
- Multi-lane endless review with fix under orchestrate review (`--fix --all --endless` forced) or explicit `--review`

## When not to use

| Need | Use instead |
|------|-------------|
| Cascade planning (exec-summary → PRD) | **rr-requirements** |
| PR/MR create, pipeline debug, forge POST (incl. mid-slice **ship** handoff target) | **s-ci** |
| Local git only (merge/catch-up, rebase, worktree, squash, fix conflicts) | **s-git** (not plan-stage / feature|adhoc-mode branch ensure) |
| Docs humanization | **humanizer:humanizer** |

See [refs/anti-overlap.md](refs/anti-overlap.md).

## Procedure

TodoWrite `merge: false` with ids `resolve`, `mode`, `load`, `execute` when the run spans 3+ steps; omit for a single unambiguous handoff.

**Task agents:**

| Cell | Behavior |
|------|----------|
| **Task run** (`drive: auto` ∧ `scope: task\|slice`, orchestrate only; default, including a task with no plan yet) | Parent loads [refs/task-run.md](refs/task-run.md) (not the Isolated step run section) and spawns one phase Task at a time. Inject: [refs/executors/phase.md](refs/executors/phase.md) + [refs/templates/phase-task.template.md](refs/templates/phase-task.template.md) + Caller Load from the executor. Parent owns ship + **pr-validate** when tip pushed. |
| **Isolated step run** (`drive: auto` ∧ `scope: task\|slice`, orchestrate only; `pipeline_granularity: step` on the active `{NNNN}.md` or in-flight `{NNNN}-{step}.*` sidecars) | Parent spawns one sequential `generalPurpose` Task per remaining task-step. Inject: [refs/executors/step.md](refs/executors/step.md) + [refs/templates/step-task.template.md](refs/templates/step-task.template.md) + Caller Load (required / stable hard-links / variant) from the executor. Stage contracts live in [refs/slice-pipeline.md](refs/slice-pipeline.md). Parent owns ship + **pr-validate** when tip pushed; executor stops at step-validate forge landing (`ok` ≠ CI green). |
| Handoffs / `--auto --step` / `--manual` / `--intake` / `--feature` / `--adhoc` | Nested skills are path-loaded `Read`s only (parent-inline). Peer rr-requirements via Task or Read `skills/rr-requirements/SKILL.md` + purpose. |
| Nested exceptions | `--add-endless-test` → **s-test-endless** owns `Task` dispatch to `agents/test-endless/*` per `skills/s-test-endless/refs/orchestration.md`; `--refactor` → **s-refactor** may `Task` `refactor-collector` when >50 files per `skills/s-refactor/refs/agent-index.md` (fix stays inline). Inside a step executor, those same leaf Tasks stay allowed — the executor **is** the parent session for nested lanes. |

**Delivery channels:** Prefer **AskUserQuestion** (Claude) / AskQuestion (Cursor) for missing kernel/`slice_id`/feature|adhoc intent, ambiguous mode, manual confirm/ready-pick, feature/adhoc-mode origin probe, plan-stage feature-branch probe (not on `main`/`master`), and irreversible forks (not the planned **ship** push / draft-PR upsert under `drive: auto` — [refs/ship.md](refs/ship.md) **Stop / anti-trigger**). Text-mode: same options as prose; do not stall waiting for a widget.

1. **resolve** — Load [refs/input-resolution.md](refs/input-resolution.md). Normalize flags / NL into `payload.mode` (`orchestrate` \| `intake` \| `feature` \| `adhoc` \| `handoff`), `payload.drive` / `payload.scope` (orchestrate defaults: `auto` × `step`; feature/adhoc: `auto` × forced `task`), optional `payload.lane` / `payload.feature` / `payload.adhoc`, and slice/task cursor fields. Explicit lane → omit/ignore drive/scope. Done: payload emitted or one AskQuestion.
2. **mode** — If `--intake` → **intake**. Else if `--feature` → **feature**. Else if `--adhoc` → **adhoc**. Else if explicit lane flag → **handoff**. Else → **orchestrate** (probe cursor per [refs/slice-pipeline.md](refs/slice-pipeline.md)). Explicit flag wins over cursor. Done: exactly one mode.
3. **load** — Follow [refs/routing.md](refs/routing.md):
   - **Intake:** `Read` [refs/intake-absorb.md](refs/intake-absorb.md) (+ shared `refs/planning/intake.md`). Peer Plan work → Task or Read `skills/rr-requirements/SKILL.md` + purpose (not rr-requirements refs).
   - **Feature:** `Read` [refs/feature.md](refs/feature.md), then stage contracts from [refs/slice-pipeline.md](refs/slice-pipeline.md) with `scope=task`.
   - **Adhoc:** `Read` [refs/adhoc.md](refs/adhoc.md) (→ feature.md), then stage contracts with `scope=task`.
   - **Handoff:** `Read` only the matching nested `SKILL.md` once.
   - **Orchestrate:** load stage contract from [refs/slice-pipeline.md](refs/slice-pipeline.md) (full nested skill, plan allowlist, or validate rubric). Do not preload every nested skill. When Task run applies, load [refs/task-run.md](refs/task-run.md) + the phase executor + template; when Isolated step run applies and cursor is inside a task-step, load the step executor + template (do not preload every stage skill into the parent).
4. **execute** — Per mode:
   - **Intake:** situate→peer rr-requirements for 2–4→… per [refs/intake-absorb.md](refs/intake-absorb.md); on stage-3 block stop + peer rr-requirements/rr-discovery; when 1–6 PASS continue into `--feature` (default) or `--adhoc` (urgent).
   - **Feature / Adhoc:** preflight + detect/mint/detail/branch per [refs/feature.md](refs/feature.md) (adhoc via [refs/adhoc.md](refs/adhoc.md)), then the drive×scope loop with hard stop at task-validate (**parent-inline** — not Isolated step run). Refuse if rr stages 2–4 FAIL.
   - **Orchestrate:** apply the drive×scope run loop from [refs/slice-pipeline.md](refs/slice-pipeline.md). Under Task run: loop per [refs/task-run.md](refs/task-run.md). Under Isolated step run: parent **prepare** if needed → spawn step Task → **dirty-tree gate** → parent **ship** on `needs_ship` → parent **pr-validate** when tip pushed → parent **task-validate** / **slice-validate**. Manual gates use AskQuestion (+ Delivery channels fallback). Persist `builder_stage` / `step_index` / step done markers after each done-when.
   - **Handoff:** run only the nested skill loaded in step 3; no drive/scope chaining.
   - **Stop:** handoff does not re-enter orchestrate; feature/adhoc do not enter slice-validate/delivered; plan stage must not edit application source (feature-branch create/checkout is allowed — [refs/feature-branch.md](refs/feature-branch.md)). Ship / validate / forge-landing / pr-validate / last-step stop rules are SoT-owned by [refs/slice-pipeline.md](refs/slice-pipeline.md) (Scope stop boundaries), [refs/ship.md](refs/ship.md), [refs/task-validate.md](refs/task-validate.md) (Forge landing), and [refs/pr-validate.md](refs/pr-validate.md) — do not re-derive them here; route planned **ship** → [refs/ship.md](refs/ship.md) then **s-ci**, post-landing CI → [refs/pr-validate.md](refs/pr-validate.md), and **delivered** → residual **s-ci** only. Review `--ci` handoff may `Read` `skills/s-ci/SKILL.md` after findings.

## Specialist skills (manual @s-* or parent Read)

Lane → path mapping SoT: [refs/routing.md](refs/routing.md) **Handoff load table** (carries each lane's stop notes). Seven specialist skills — s-prepare, s-coder, s-tester, s-security, s-review, s-refactor, s-test-endless — are listed in `plugin.json` for user `@s-*` invoke. **rr-builder** path-loads them via explicit `Read` during orchestrate/handoff; agents must not auto-select.

**Path pattern:** `skills/s-<lane>/SKILL.md` (e.g. `skills/s-coder/SKILL.md`).

All `s-*` skills except **s-git** set `disable-model-invocation: true` (manual user invoke or explicit parent `Read` only). **s-git** is model-invocable for local merge/catch-up, conflict fix, and clean-merged-locals work.

## Shared refs

| Ref | When |
|-----|------|
| [refs/input-resolution.md](refs/input-resolution.md) | Every invocation |
| [refs/routing.md](refs/routing.md) | After resolve (intake + feature + adhoc + handoff table + orchestrate pointers) |
| [refs/intake-absorb.md](refs/intake-absorb.md) | `--intake` pipeline walk |
| [refs/feature.md](refs/feature.md) | `--feature` planned stages 5–7 runner (SoT for mint/run) |
| [refs/adhoc.md](refs/adhoc.md) | `--adhoc` urgent wrap over feature.md |
| `refs/planning/intake.md` | Shared situate + stages 1–7 |
| [refs/slice-pipeline.md](refs/slice-pipeline.md) | Orchestrate + feature/adhoc run loop (stage contracts, cursor, **Isolated step run**; feature/adhoc stop at task-validate) |
| [refs/task-run.md](refs/task-run.md) | Orchestrate `auto` × `task\|slice` at task granularity (cursor, phases, stop boundary) |
| [refs/executors/phase.md](refs/executors/phase.md) | Task run phase Task executor (Caller Load) |
| [refs/templates/phase-task.template.md](refs/templates/phase-task.template.md) | Spawn prompt for phase executor |
| [refs/executors/step.md](refs/executors/step.md) | Isolated step run Task executor (Caller Load) |
| [refs/templates/step-task.template.md](refs/templates/step-task.template.md) | Spawn prompt for step executor |
| [refs/plan-knowledge.md](refs/plan-knowledge.md) | Orchestrate **plan** stage only |
| [refs/feature-branch.md](refs/feature-branch.md) | Plan-stage feature branch name + ensure (via plan-knowledge) |
| [refs/plan-schema.md](refs/plan-schema.md) | Orchestrate **plan** done-when / output shape (incl. **Ship**) |
| [refs/ship.md](refs/ship.md) | Orchestrate **ship** stage (branch/base resolve → s-ci) |
| [refs/task-validate.md](refs/task-validate.md) | Task / step validate stages |
| [refs/pr-validate.md](refs/pr-validate.md) | Post forge-landing **pr-validate** (CI wait/fix via s-ci; opt-in merge via `--merge` / `--smerge` → s-ci `*-pull`) |
| [refs/slice-validate.md](refs/slice-validate.md) | Slice validate stage |
| [refs/anti-overlap.md](refs/anti-overlap.md) | Boundary disputes |

Missing or unreadable required ref (any Read above, or a nested skill's own required refs) → **stop** with a one-line reason; do not invent procedure or contract content from memory. If a companion ref under this pack owns the same contract, Read it and note the substitution in one line; otherwise stop.
