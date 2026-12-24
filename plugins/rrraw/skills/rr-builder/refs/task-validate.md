# Task validate rubric

**Audience:** `rr-builder` orchestration for **step-validate** (per task-step) and **task-validate** (after all steps). Assessment only — no application source edits.

## Persist paths (canonical)

Resolve under **`artifact_root`** when `payload.feature.artifact_root` or `payload.adhoc.artifact_root` is set; otherwise `docs/rr/tasks/{slice_id}/` ([slice-pipeline.md](slice-pipeline.md) Artifact root).

| Scope | Path |
|-------|------|
| **step-validate** | `{artifact_root}/{NNNN}-{step}.validate.md` (default root: `docs/rr/tasks/{slice_id}/`) |
| **task-validate** | `{artifact_root}/{NNNN}.task-validate.md` |
| UI walk of a `kind: ui` task | `{artifact_root}/{NNNN}.ux-validate.md`, written first ([ux-validate.md](ux-validate.md)) |

`{step}` is **1-based** (same as plan sidecar). Write the report **before** advancing cursor on PASS.

## Inputs

| Input | Source |
|-------|--------|
| Task artifact | `{artifact_root}/{NNNN}.md` |
| Goal / Obligations / Verify / Experience / Emits / Stories | Task body (task-validate) or current step plan Goal / **Verify hooks** checkboxes / **Experience** / **Emits** (step-validate) |
| Ship block | Current `{NNNN}-{step}.plan.md` **Ship** (step-validate); any step with pending `ship_after: task_validate` (task-validate) |
| Events | `docs/rr/{track}/requirements/metrics.yaml`: name and properties of each event the task sends |
| Evidence | Diffs, test results (what counts for events and stories: `skills/s-tester/refs/emit-tests.md`, `skills/s-tester/refs/story-tests.md`), step notes from build/refactor/review; the ux-validate report; forge probe when shippable |

## Validation plan (derive checklist)

Build the report’s **Validation plan** from:

| Scope | Source items |
|-------|--------------|
| **step-validate** | Plan **Verify hooks** (`- [ ]` items) + Goal of step + Obligations (if cited for the step) + **Emits** and **Stories**, only for what the step plan lists + **Forge / PR** when shippable + **Ship intent** when `never` |
| **task-validate** | Task **Verify / done** checkboxes + Goal + Obligations + Open risks / Non-goals gates + **Experience** + **Emits** + **Stories** + **Forge / PR** for any pending `ship_after: task_validate` + **Ship intent** review when `never` |

Do **not** invent criteria absent from plan/task. Each plan/task checkbox becomes one report row. A checkbox that names an `eac-…`, an event or a story is judged in the row **Experience**, **Emits** or **Stories**, and does not count in the row Verify. Step-validate has no Experience row: there a hook that names an `eac-…` stays in Verify.

## Rubric

| Check | PASS when | FAIL when |
|-------|-----------|-----------|
| **Goal** | Observable Goal outcome is met in the working tree / runnable verify | Goal unmet or only partially delivered without explicit Non-goals carve-out |
| **Verify hooks / Verify / done** | Every checklist criterion is evidenced (command output, artifact, or cited proof) | Any Verify item missing, skipped, or contradicted |
| **Obligations** | Cited constitution / tech ADR / delta obligations still hold for changed surfaces | Obligation violated or silently ignored |
| **Non-goals** | Non-goals were not implemented as scope creep | Non-goal work shipped as if in-scope |
| **Experience** (task-validate) | Last line of the [ux-validate.md](ux-validate.md) report is `ux-validate: PASS` | It is `ux-validate: FAIL` |
| **Emits** | Each event is sent where the table says, and a test asserts its name and properties as in `metrics.yaml`. Event `none` → the data source under Where exists and holds what the formula needs | Not sent, sent elsewhere, no test, or other properties; the data source is missing |
| **Stories** | Each listed story exists and renders, and its accessibility check is clean | The file is missing, it does not render, or the check reports a violation |
| **Open risks** | Residual risks either closed or explicitly carried with owner | Blocking `pending_tech` / open risk ignored as if done |
| **Forge / PR** (shippable only) | `ship_after` ≠ `never` **and** an open PR/MR exists whose head is `Ship.branch` (probe via **s-ci** preflight / forge CLI — do not invent flags in builder) | Shippable and no matching open PR/MR |
| **Ship intent** (`never` review) | `ship_after: never` fits a non-shippable step (no forge open intended this step; no deferred-ship prose) | `never` contradicts shippable intent (forge this step, deferred “ship at task_validate”, or last-step tip with product work and no prior shippable Ship) — under `drive: auto`: set `ship_after: task_validate` (or `step_validate` when the contradicting intent was this-step forge) on the offending plan, persist, and continue (same authorization posture as [ship.md](ship.md) auto forge — **no** AskQuestion). Under `drive: manual`: AskQuestion once: keep `never` \| set `step_validate`/`task_validate` \| abort. Do **not** invent a PR requirement for a confirmed `never` with no contradicting intent |

**Changed after the start:** the part of an AC that a task depending on this one, directly or through others, delivers, or that `task-summary.md` lists under **Goes on as planned**, does not count in any row here.

**Shippable** means plan `ship_after` is `step_validate` or `task_validate`. When `never`, skip the **Forge / PR** row entirely — Goal/Verify/Obligations/Non-goals/Open risks + **Ship intent** review only.

## Verdicts

| Verdict | When |
|---------|------|
| `PASS` \| `FAIL` | As in § Rubric |
| `N/A` | Only a section whose body is `n/a: <reason>`. The reason is the evidence. Experience and Stories of a task from before these sections: when its diff has no UI file, which is the evidence |
| `NOT CHECKED` | **Experience**, **Emits** and **Stories**: ux-validate says `NOT CHECKED`, the means to check are missing, or the task was written before these sections existed and the row `N/A` does not fit. A **Verify** item: only when it needs a browser or an app that is not there; one that can run is run. Say which, and what is needed. Never write it as `PASS` or `N/A` |

**`n/a` that is not true** → `FAIL`: the diff contradicts the reason given. A changed UI file or a new component is where to look, not the verdict: a shell, tokens or an unchanged primitive of the kit can be built without a story and before anybody meets them in a journey. Always untrue: `kind: ui` with Experience `n/a`, and filled `kpi_ids` with Emits `n/a`.

**Overall:** `PASS` when no row is `FAIL`. With a `NOT CHECKED` row, the line right above the final one is `not checked: <rows, each with its reason>`. Task-validate takes over what the step reports of the task left unchecked and it could not check either. Repeat the line wherever the result is reported: the return, the ledger, Finish, the hand-off to **s-ci**, slice-validate. The task is closed and the run goes on; the slice is not delivered before slice-validate has settled the row.

## Report body

```markdown
# Step validate — {NNNN} step {step}
# (or) # Task validate — {NNNN}

## Validation plan
- [ ] <derived item 1>
- [ ] <derived item 2>
…

## Results

| Item | Verdict | Evidence |
|------|---------|----------|
| <Verify hooks / done text or rubric row> | PASS \| FAIL \| N/A \| NOT CHECKED | <cite proof> |
…

not checked: <rows, each with its reason>   # only with a NOT CHECKED row

step-validate: PASS | FAIL
# (or) task-validate: PASS | FAIL
```

- Per-item column has one of the four of § Verdicts (no soft grades).
- Final line must be exactly `step-validate: PASS | FAIL` or `task-validate: PASS | FAIL`.

## Checkbox marking

On each item **PASS** that maps to a plan **Verify hooks** or task **Verify / done** checkbox → flip that source item to `- [x]` in `{NNNN}-{step}.plan.md` or `{NNNN}.md`.

On item **FAIL** or **NOT CHECKED** → leave source `- [ ]`; the evidence or the reason lives in this report (report is SoT for both).

Do not mark Goal/Obligations/Non-goals prose as checkboxes unless those sections already use checklist items.

## Verdict / cursor

On **FAIL**:
- Leave `builder_stage` at `step_validate` or `task_validate`; do **not** advance `step_index` / next task / slice validate.
- If FAIL is **Forge / PR** only and `ship_after` matches this validate scope → next ready stage is **ship** ([ship.md](ship.md)); under `drive: auto`, enter **ship** then re-enter this validate stage.
- Other FAIL reasons → hard stop for `scope: step|task|slice` chaining (do not auto-ship).

On **PASS** with `ship_after: never`: treat `step_ship_done` as satisfied for advance (nothing to ship).

### Forge landing (shippable PASS)

**SoT for forge-landing rules** (tip resolution, "both sidecars" final-task-step close, carry-to-next) — slice-pipeline.md, ship.md, routing.md, SKILL.md, and README point here; update this section first.

Validate writes the report **after** the forge-miss → **ship** → re-validate loop. Disk persist alone is not enough — sidecars + Verify checkbox flips must **land on forge** or be **carried to the next ship**.

**Tip resolution (which PR head):**

| Validate scope | Prefer tip |
|----------------|------------|
| **step-validate** | Current step plan `Ship.branch` when shippable; else `active_ship_branch` from `task-summary.md` |
| **task-validate** | Any pending `ship_after: task_validate` plan’s `Ship.branch`; **else** (all steps used `step_validate` / `never`) → **last open step Ship PR** = `active_ship_branch` or the latest still-open PR whose head matches a step `Ship.branch` in this task |

| Situation | Required action before advancing `step_index` / next task / declaring `scope: step\|task` complete |
|-----------|-----------------------------------------------------------|
| Open PR/MR whose head matches tip resolution above | Hand off **s-ci** update/push so the validate sidecar(s) written this stage (with `{NNNN}.ux-validate.md`), flipped Verify checkboxes, and cursor frontmatter are on that tip, and the description says what the reports say now (`refs/ci/pr-mr-templates.md` § UX and Metrics). **Final task-step / task-validate:** tip **must** receive **both** `{NNNN}-{step}.validate.md` (last step) **and** `{NNNN}.task-validate.md` (+ cursor) before scope stop — push in one s-ci handoff when both are dirty. **This push is itself a new commit** — on repos where CI listens to `synchronize`, it can start a new run. A sidecar-only landing push follows the **Closing commit** rule in [pr-validate.md](pr-validate.md) (skip token when its safety probe passes; otherwise the run it starts must reach PASS before the scope boundary is declared closed). |
| No open PR (e.g. already merged) and those paths are dirty/uncommitted | **Carry-to-next:** leave them dirty (or note them); next [feature-branch.md](feature-branch.md) ensure **must** carry them onto the new `feat/…` branch; next **ship** **must** include them in the s-ci commit set. Do **not** invent a dedicated PR solely for validate docs |

**Probe (done-when):** tip contains the required sidecar(s) for this stage **or** carry-to-next was applied and announced, **and** the CI run triggered by that sidecar-landing push (if any) reached a terminal PASS. For last-step / task close under `scope: step` or `task`: tip (or carry set) includes `{NNNN}.task-validate.md` **and** the final `{NNNN}-{step}.validate.md`.

**Stop-rule:** Do **not** treat shippable step/task-validate as closed (do **not** advance cursor / stop `--step`/`--task`) while the validate sidecar(s) (+ matching Verify checkbox flips) are uncommitted **and** absent from the open PR tip **and** carry-to-next was not applied. Also do **not** close while a CI run triggered by the sidecar-landing push itself (no skip token) is still pending or unresolved — re-check `pre-merge-status` (or the forge run list) against the **current** HEAD SHA before declaring PASS-complete; a poll taken before that push is not evidence for the tip that now exists.

**Anti-trigger:** Do **not** claim PASS-complete from chat alone when forge tip lacks the validate sidecar. Do **not** skip task-validate forge landing because no step had `ship_after: task_validate` — use tip resolution above. Do **not** treat a cached/stale merge-state field (e.g. `gh pr view --json mergeable`) as proof the sidecar-landing push's own CI run is clean — confirm via `pre-merge-status`.

Chat: announce the persisted path (`…validate.md` or `…task-validate.md`) **and** whether landing was **pushed** or **carry-to-next**.

**Next stage:** When landing was **pushed** to an open tip → **pr-validate** ([pr-validate.md](pr-validate.md)). When `never` or carry-to-next → skip pr-validate and advance per [slice-pipeline.md](slice-pipeline.md).

### Isolation-cell exception (`auto` × `task` \| `slice`)

**SoT for the dirty-porcelain / carry-to-next isolation exception** — slice-pipeline.md Dirty-tree gate, ship.md, and routing.md point here.

Under **Isolated step run** ([slice-pipeline.md](slice-pipeline.md)):

- **Dirty porcelain is a hard-stop** — parent must not advance / spawn the next step Task while `git status --porcelain` is non-empty. Carry-to-next does **not** waive this gate in this cell (other drive×scope cells keep carry-to-next).
- **Parent owns** task-validate (and post-`needs_ship` step-validate re-run) **and pr-validate** when an open tip was landed. After parent ship + inline re-validate, parent **commits** cursor/validate sidecars so the dirty-tree gate can PASS before the next spawn.
- Executor-owned step-validate may return `needs_ship` with a committed forge-miss report; forge POST stays in parent via [ship.md](ship.md).

## Out of scope

- Slice-level AC / execute-slice outcome → [slice-validate.md](slice-validate.md)
- Re-running full s-review (already done at review stage)
- Inventing new acceptance criteria not in the task / step plan
- Opening PR/MR inside builder — **s-ci** via **ship** only
- Rewriting Forge/PR PASS to mean “merged historically” instead of open tip or carry-to-next
- PR/MR pipeline wait/fix after tip push → [pr-validate.md](pr-validate.md)
