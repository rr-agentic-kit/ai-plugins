# Plan-stage output schema

**Audience:** `rr-builder` orchestrate **plan** stage. **No** application source edits.

**Outcome:** Keep task + **build** context small — one step plan per file so build does not load every step’s plan.

## Persist path (canonical)

Write the eight required sections to:

`{artifact_root}/{NNNN}-{step}.plan.md`

Default `artifact_root` = `docs/rr/tasks/{slice_id}/`. When `payload.feature.artifact_root` or `payload.adhoc.artifact_root` is set, use that root instead — see [slice-pipeline.md](slice-pipeline.md) Artifact root.

| Token | Meaning |
|-------|---------|
| `{NNNN}` | Zero-padded task id (same stem as `{NNNN}.md`) |
| `{step}` | **1-based** Steps list item (`step_index + 1`). Cursor `step_index` on `{NNNN}.md` stays **0-based**. |

After writing the sidecar, add a one-line pointer on that Steps item in `{NNNN}.md` (e.g. `→ plan: \`{NNNN}-{step}.plan.md\``). Do **not** paste the sections into the task body.

Optional frontmatter on the plan file: `task_id`, `step`, `step_index`, `slice_id`.

## Required sections

| Section | Content |
|---------|---------|
| **Goal of step** | One observable outcome for this step only (prose OK) |
| **Approach** | Mechanism-bearing plan (files/symbols/seams); cite allowlist refs used (prose OK) |
| **Experience** | What this step builds of the experience: which `eac-…`, screens, states and stories of the task. Nothing → `n/a: <reason>` |
| **Emits** | The events this step sends: name, where in the code, and the test that asserts it; or the data source of a KPI without an event. Nothing → `n/a: <reason>` |
| **Risks** | Residual risks / unknowns that could block build (prose OK) |
| **Verify hooks** | **Markdown checklist only** — each hook is `- [ ] …` (commands, assertions, AC ids). Not free-prose bullets. See checkbox contract below |
| **Non-goals** | Explicit exclusions for this step (prose OK) |
| **Ship** | Mid-slice / task ship intent — see table below (required; use `ship_after: never` when the step is **not shippable**) |

### Verify hooks (checkbox contract)

**Verify hooks** is the markable set for **step-validate**. The other sections stay prose; only Verify is checkboxes. Each event in **Emits** and each story in **Experience** has a hook here too.

```markdown
## Verify hooks

- [ ] `pytest tests/foo -q` exits 0
- [ ] AC-3.1: create returns 201 with body id
- [ ] `npm test -- checkout.events` asserts `checkout_started` with its properties
```

| Rule | Detail |
|------|--------|
| Shape | Each item `- [ ]` (unchecked) or `- [x]` (checked). No bare `-` bullets in this section |
| Who marks | **step-validate** flips matching items to `- [x]` on that item’s **PASS**; FAIL leaves `- [ ]` and records FAIL in the validate report ([task-validate.md](task-validate.md) — report is SoT for FAIL evidence) |
| Empty | At least one checkbox required; empty Verify section = plan incomplete |

**Browser:** a hook that needs a browser which is not there is reported as not checked, not as passed ([task-validate.md](task-validate.md) § Verdicts).

### Ship (required)

Record after feature-branch ensure. Do **not** invent a second branch naming scheme — `branch` is the settled HEAD / `feat/{NNNN}-{step}-{short-desc}` from [feature-branch.md](feature-branch.md).

| Field | Values | Meaning |
|-------|--------|---------|
| `branch` | Exact branch name string | Feature branch this step builds on (and ships on when shippable) |
| `ship_after` | `step_validate` \| `task_validate` \| `never` | **Shippable** (`step_validate` / `task_validate`): forge open via **ship** before that validate can PASS. **`never`:** non-shippable — skip ship stage and Forge/PR gate; still run Goal/Verify |
| `base` | `default` \| `prior_open_pr` | PR/MR base: default branch, or tip of latest **still-open** PR in the same `pr_group` ship chain or of the task branch this one was made from (ignored when `never`) |

**Auto tip-chain default:** When `drive: auto` and [feature-branch.md](feature-branch.md) just created `TARGET` from a prior same-task `feat/{NNNN}-*` tip (not from `main`/`master`), or from the branch of another task whose PR is not merged, set `base: prior_open_pr` unless the engineer already recorded `default` or `ship_after: never`. First step branched from `main`/`master` keeps `base: default`.

**Deferred-ship stop-rule:** If Goal / Approach / Risks / Non-goals name shipping later (`ship at task_validate`, `ship later`, `open PR at task-validate`, or equivalent) while `ship_after: never`, the Ship block is **incomplete** — set `ship_after: task_validate` (or AskQuestion once under `drive: manual`: keep `never` \| set `task_validate` \| abort). Do **not** park deferred-ship prose under `never` and hope task-validate catches it.

**Last-step shippable default (`drive: auto`):** On the **final** task-step, when no earlier same-task plan has `ship_after: step_validate` or `task_validate`, default this step’s `ship_after` to `task_validate` (not `never`) unless the engineer explicitly confirmed non-shippable (`never` with no deferred-ship prose and no `pr_group` / product forge intent). Mid-task scaffolding steps may still use `never` when they truly will not open a PR **and** do not claim deferred ship.

**Ship-intent review (plan stage):** `never` is valid when this step will not open a PR **and** does not claim deferred ship. If Goal/Approach/pr_group clearly imply a forge open **this** step, or deferred-ship stop-rule fires: under `drive: auto` apply the coerce above (no AskQuestion); under `drive: manual` AskQuestion once: keep `never` \| set `step_validate` or `task_validate` \| abort — do not silently coerce under manual.

## Task plan variant

**Audience:** Task run **plan** phase (`pipeline_granularity: task`, [task-run.md](task-run.md)). One plan per task, not per step; every rule above applies except where this section overrides it.

Path: `{artifact_root}/{NNNN}.plan.md` (no `{step}`). Frontmatter: `task_id`, `slice_id`, `unit_count` (number of **Build units**).

| Section | Content |
|---------|---------|
| **Goal** | The task outcome plus a verified **state of the world** (what exists on the settled branch: files, symbols, consumers) so build units do not re-explore |
| **Build units** | Ordered `### Unit N — <title>`; each has **Goal**, **Seams / files** (≤ ~15 files, test files included) and **Unit hooks** as `- [ ]` checkboxes. Order units so the committed tree stays green after each one (additive first, behavior flips later) |
| **Experience** / **Emits** | As above, for the whole task, and each entry names the unit that builds it |
| **Verify hooks** | Task-level `- [ ]` checklist for **task-validate** (same checkbox contract as above); maps to task Goal/AC, not to units |
| **Risks** / **Non-goals** | As above, scoped to the task |
| **Ship** | One block. `branch` is the settled `feat/{NNNN}-{short-desc}` ([feature-branch.md](feature-branch.md) **Task-run branch**); `ship_after` is `task_validate` unless `never` |

**Hook rule:** every Unit hook and Verify hook is a command that fails when the thing it checks is absent. A command that can exit 0 while matching nothing (a package filter that names no package, a glob with no files) is not a hook — write the real invocation, including working directory and runner.

**Done-when (task plan):** branch settled; file exists and `unit_count` equals the number of `### Unit` headings; every unit within the file budget; Experience and Emits are filled or `n/a: <reason>`; Verify hooks and all Unit hooks are checkboxes; Ship present; then set `task_plan_done: true` and `pipeline_granularity: task` on `{NNNN}.md`. **Stop:** a unit over budget → split it; do not set `task_plan_done` with an oversized unit.

## Done-when

0. Feature branch settled per [feature-branch.md](feature-branch.md) (**before** writing the sidecar).
1. Sidecar `{NNNN}-{step}.plan.md` exists at the path above.
2. All **eight** sections present and non-empty (Ship may set `ship_after: never`; Experience and Emits may be `n/a: <reason>`); assessment is enough for **build** to start without inventing scope.
3. `{NNNN}.md` Steps item has the pointer only (no inlined plan body).
4. **No** application source edits this stage (git branch create/checkout for the step is allowed — not application source).
5. Then set `step_plan_done: true` on `{NNNN}.md` (see [slice-pipeline.md](slice-pipeline.md) cursor persistence).

**Older sidecar:** one that was finished with six sections, without Experience and Emits, stays complete. Take the two from the task.

**Probe:** Do not set `step_plan_done: true` from prose inside `{NNNN}.md` alone — the sidecar must exist with the required sections **and** the feature-branch gate must have passed.

## Anti-patterns

- Dumping the plan sections into `{NNNN}.md` body or an adjacent `### Plan` block (bloated task context)
- Pasting full language matrices or implement Procedures into the plan body
- Editing application source “to explore”
- Omitting **Verify hooks** or writing them as free prose instead of `- [ ]` checkboxes (pushes invent into build; breaks step-validate marking)
- Using 0-based `{step}` in the filename (filename step is always 1-based)
- Writing the plan (or setting `step_plan_done`) while still on `main`/`master` without creating `feat/{NNNN}-{step}-{short-desc}`
- Inventing non-conforming branch names (`feat/<prose>`, slice-only prefixes)
- Leaving **Experience** or **Emits** out, or `n/a` without a reason
- Omitting **Ship** (or leaving `branch` / `ship_after` / `base` blank)
- Setting `Ship.branch` to something other than the settled feature-branch name
- Using `ship_after: never` for a step that is intended to open a PR this step (wrong non-shippable label)
- Writing “ship later / at task_validate” (or equivalent) in Goal/Approach/Risks/Non-goals while leaving `ship_after: never` (deferred-ship stop-rule)
- Ending a multi-step task under `drive: auto` with every step `never` when the tip carries product forge work and no step owns `task_validate` / `step_validate`
- Requiring an open PR when `ship_after: never` was confirmed (inventing a forge gate for non-shippable work)
