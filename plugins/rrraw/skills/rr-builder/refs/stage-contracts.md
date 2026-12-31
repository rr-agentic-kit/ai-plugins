# Stage contracts (executor & pipeline SoT)

**Audience:** `rr-builder` phase/step executors (`executors/phase.md`, `executors/step.md`) and parent-inline modes (`--step`, `--next`, `--manual`, `--feature`, `--adhoc`). Single SoT for durable artifact paths, per-stage contracts, and refactor build-touched scope. Parent-only orchestration (plan gate, decision gate, branch/plan commit, cursor algorithm, horizon limit, readiness set, run loop) lives in [slice-pipeline.md](slice-pipeline.md).

## Artifact root (durable paths)

Default (orchestrate on an rr-project slice): `docs/rr/tasks/{slice_id}/`.

When `payload.feature.artifact_root` or `payload.adhoc.artifact_root` is set (feature/adhoc mode, including `non_rr`), resolve all durable task/step sidecars under `{artifact_root}` instead:

| Kind | Under `artifact_root` |
|------|------------------------|
| Task | `{NNNN}.md` |
| Step sidecars | `{NNNN}-{step}.{plan,refactor,review,validate,pr-validate}.md` |
| Task sidecars | `{NNNN}.{plan,refactor,review,task-validate,ux-validate,pr-validate}.md` |
| Run ledger | `ledger.md` ([run-ledger.md](run-ledger.md)) |
| Summary / registry (`rr` only) | `task-summary.md`, `docs/rr/tasks/registry.yaml` |

Slice-level reports live beside the slice kernel in `docs/rr/slices/{slice_id}/` (`validate.md`, `ux-validate.md`, `show-{n}.md`). Scratch stays `.ai/review/<runId>/`, `.ai/refactor/<runId>/`, `.ai/ux/` (never committed, never relocated). Feature and adhoc mode never reach slice-validate or delivered.

## Stage contracts

| Stage | Loads (parallel when co-named) | Inputs & source edits | Durable output | Done-when | Hard-stops |
|-------|-------------------------------|-----------------------|----------------|-----------|------------|
| **plan** | [plan-knowledge.md](plan-knowledge.md) (incl. [feature-branch.md](feature-branch.md), [plan-schema.md](plan-schema.md)). Knowledge allowlist only — do **not** run s-coder/s-tester implement procedures | `{NNNN}.md` Steps item (step) or remaining steps (task); slice kernel if needed. **No** app source edits (git branch create/checkout OK after [feature-branch.md](feature-branch.md) + [slice-pipeline.md](slice-pipeline.md) § Branch and plan) | `{NNNN}-{step}.plan.md` (+ Steps pointer `→ plan: \`…\``) or `{NNNN}.plan.md` (task-run) | Branch settled; all required sections present per [plan-schema.md](plan-schema.md); **Verify hooks** are `- [ ]` checkboxes; **Ship** block present; `step_plan_done: true` (or `task_plan_done: true`) | Still on `main`/`master` without ensure; missing Ship; Verify as free prose |
| **build** | Current `{NNNN}-{step}.plan.md` (or `{NNNN}.plan.md` unit excerpt — do **not** Read other steps' plans) + `skills/s-coder/SKILL.md` **and** `skills/s-tester/SKILL.md` in **one parallel** turn | Plan Goal/Approach/Verify hooks; thin task Goal/Obligations if needed. **Yes** (code + tests; prefer step/unit Verify hooks over full tester flag-routing) | Application source + tests (no new task sidecar required) | Step/unit code+tests land; Verify hooks runnable; `step_build_base_sha` / `task_build_base_sha` recorded (`git rev-parse HEAD` before first build commit); `step_build_done: true` (or `build_unit_index` incremented) | Missing plan sidecar; inventing scope beyond Non-goals |
| **refactor** | `skills/s-refactor/SKILL.md`; scope per § Refactor scope below | MR ∩ **build-touched** paths; `epoch_cap: 5`. Inline fix path only (no Task fix worker) | Lean `{NNNN}-{step}.refactor.md` or `{NNNN}.refactor.md` (scratch `.ai/refactor/<runId>/` optional, not SoT) | Empty intersection → skip note + `*_refactor_done: true`; else converge/skip + lean note + `*_refactor_done: true`. `partial` with `confirmation_pending` → recoverable `refactor_partial` ([run-ledger.md](run-ledger.md)). Mid-flight migration: if `step_review_done: true` on entry, reset `step_review_done: false` | Missing `*_build_base_sha` when build ran; collector/verify unrecoverable stop |
| **review** | `skills/s-review/SKILL.md`; force **`--fix --all --endless`** (`max_epochs: 5`) regardless of user omission | Step/task MR scope; brief sources. Via review fix path (nested s-coder/s-tester/s-security; s-ux for UI diff) | `{NNNN}-{step}.review.md` or `{NNNN}.review.md` (scratch `.ai/review/<runId>/`) | Endless success (`clear` or `warnings-only`, residual probe clean per `skills/s-review/refs/endless.md`) **and** durable review sidecar on disk; **then** set `*_review_done: true` | Epoch cap without clear; review `blocked` by Critical UX flow defect → `rr-planner --replan`; unchallenged report; empty allowlist; missing review sidecar |
| **step-validate** / **task-validate** | [task-validate.md](task-validate.md); task-validate of `kind: ui` also [ux-validate.md](ux-validate.md) (walk UI first) | Plan/task Verify checkboxes, Goal/Obligations, Ship block, prior evidence. **No** source edits (assessment; forge probe via s-ci preflight when shippable) | `{NNNN}-{step}.validate.md` or `{NNNN}.task-validate.md` (+ `{NNNN}.ux-validate.md` for `ui`); flip passing `- [x]` checkboxes | Report written with plan + per-item verdict; overall PASS only if no item FAILs ([task-validate.md](task-validate.md) § Verdicts); **shippable:** forge landing satisfied (push to open PR tip or carry-to-next) before cursor advance | Non-forge FAIL; forge-miss → **ship** then re-enter; advancing with orphaned validate sidecar |
| **ship** | [ship.md](ship.md) then `skills/s-ci/SKILL.md` (never invent forge CLI in builder) | Plan **Ship** (`branch`, `ship_after`, `base`). Via **s-ci** only | Open PR/MR via s-ci; parent mirrors `active_ship_branch` / `ship_base_branch` on `task-summary.md` | [ship.md](ship.md) done-when; `step_ship_done: true` / `task_ship_done: true`; re-enter validate | s-ci failure / missing branch |
| **pr-validate** | [pr-validate.md](pr-validate.md) then `skills/s-ci/SKILL.md` (never invent forge wait/merge CLI in builder) | Open tip after forge landing push; prior validate sidecars on tip. Via s-ci / ad-hoc fix (executor leaf under Task run) | `{NNNN}-{step}.pr-validate.md` or `{NNNN}.pr-validate.md` | [pr-validate.md](pr-validate.md) done-when; `step_pr_validate_done: true` / `task_pr_validate_done: true`; skip on `never`/carry-to-next; when `payload.merge`, s-ci `*-pull` after CI PASS or manual skip | Epoch cap (5); non-Sonar unrecoverable; engineer decline; merge/pull error. Wait timeout / unreachable forge → recoverable ([run-ledger.md](run-ledger.md)) |
| **slice validate** | [slice-validate.md](slice-validate.md); slice with UI also [ux-validate.md](ux-validate.md) | Kernel + `task-summary.md` + all `{NNNN}.task-validate.md` PASS + PRD Measurement / `metrics.yaml`. **No** source edits | `docs/rr/slices/{slice_id}/validate.md`, `docs/rr/slices/{slice_id}/ux-validate.md` | Report PASS → `builder_stage: delivered` | Any rubric FAIL or INCOMPLETE → leave `slice_validate` |

Explicit lane flags bypass these stage contracts — see [routing.md](routing.md) **Handoff load table**.

## Refactor scope rule (orchestrate)

When stage is **refactor** (not `--refactor` handoff):

1. Resolve MR file list (s-review MR recipe in `skills/s-review/refs/params.md`).
2. Narrow to files touched during build only, using `step_build_base_sha` (step granularity) or `task_build_base_sha` (task granularity) captured at build start. **Do not** intersect with review-touched paths.
3. **Empty intersection** → skip refactor with lean `*.refactor.md` (status `skipped`); set `step_refactor_done: true` / `task_refactor_done: true` — do not stop the slice.
4. Pass resolved scope as `payload.refactor.paths` + `scope: MR` + `epoch_cap: 5` to **s-refactor**.

```bash
# Requires step_build_base_sha (or task_build_base_sha) from {NNNN}.md frontmatter.
comm -12 \
  <(git diff --name-only "${BUILD_BASE_SHA}...HEAD" | sort -u) \
  <(printf '%s\n' "${MR_PATHS[@]}" | sort -u)
```

Missing `*_build_base_sha` when build ran → hard-stop cursor gap; do not recompute the base from prose or guesses.

## Mid-flight migration (review-before-refactor → refactor-before-review)

If cursor shows `step_review_done: true` and `step_refactor_done: false` (legacy order mid-flight):

1. Run **refactor** per § Refactor scope rule above.
2. After refactor done-when (or skip), **reset** `step_review_done: false`.
3. Next probe picks **review** so review re-runs on cleaned code.
