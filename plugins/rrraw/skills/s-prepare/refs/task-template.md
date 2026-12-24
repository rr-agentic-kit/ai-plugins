# Task file template (`{NNNN}.md`)

**Path:** `docs/rr/tasks/{slice_id}/{NNNN}.md` — zero-padded four-digit filename; frontmatter `id` is the integer.

## Frontmatter

```yaml
---
id: 1
slice_id: slice-001
track: "0.1"
depends_on: []
requirement_ids: [PRD-3.1]   # what the task delivers
unlocks: []             # requirement ids it only prepares
files_likely: []
pr_group: null
adr_refs: []
kind: ui                # foundation | ui | other
horizon: H1             # null when there is no kernel and no recorded posture
risk: medium            # low | medium | high
kpi_ids: []             # KPIs this task makes measurable
decision_ids: []        # dec-NNN entries the task rests on
status: detailed
builder_stage: prepare | plan | build | refactor | review | step_validate | ship | pr_validate | task_validate | slice_validate | delivered   # full enum (11 values)
step_index: 0           # 0-based into Steps; 0 in a new task, omitted when not in a task-step stage
step_plan_done: false | true   # current step_index only; reset on step advance
step_build_done: false | true
step_refactor_done: false | true
step_review_done: false | true
step_ship_done: false | true
step_pr_validate_done: false | true   # step-scoped; true when skipped (never/carry-to-next); reset on step advance
step_build_base_sha: null | sha   # set at build start; SoT: skills/rr-builder/refs/slice-pipeline.md Cursor persistence
---
```

Cursor algorithm + `builder_stage` enum SoT: `skills/rr-builder/refs/slice-pipeline.md` **Cursor persistence** — this frontmatter block mirrors that list verbatim; do not add or drop stage values here. `ship` / `pr_validate` / `task_validate` / `slice_validate` / `delivered` are parent-written. Do not infer the `step_*_done` flags from body prose.

| Key | Rule |
|-----|------|
| `unlocks` | Set for a foundation task, a migration or another task that delivers nothing by itself; its `requirement_ids` is then `[]`. A requirement counts as covered only through `requirement_ids` |
| `kind` | `foundation`: builds a part of the foundation. `ui`: builds or changes a screen or component that a person uses in a journey. `other`: everything else |
| `horizon` | The earliest horizon that cannot be reached without this task, at or before `pins.horizon`. A foundation task has the horizon of the first task that uses it |
| `risk` | `low`: nobody's current use changes, and a revert undoes it. `medium`: changes something people or other code already use, and a flag or a revert undoes it. `high`: touches money, access, personal or stored data, or a revert does not undo it |

**Without `docs/rr/`** (`skills/rr-planner/refs/mint.md`): `slice_id`, `track` and `pr_group` are `null`; the file is in `.ai/tasks/{feature_id}/`.

Task files written before these keys and the sections Experience, Emits, Stories and Guardrails existed stay valid. Do not add them afterwards.

## Body sections (required)

In this order. The headings and the labels in bold are exact: `validate_planning.sh --delivery-plan` and later stages look for them. Its codes: `skills/rr-planner/refs/check.md`.

| Section | Content |
|---------|---------|
| **Goal** | One observable outcome for this capability atom (cited prose OK; checklistable only when already discrete criteria) |
| **Obligations** | Constitution cites + **cited tech ADRs** + delta obligations (cited prose OK) |
| **Read-first** | Paths/symbols/docs to open before coding. First `docs/rr/slices/{slice_id}/brief.md`, when it exists |
| **Experience** | What the person meets. § Experience, Emits, Stories, Guardrails |
| **Emits** | Product events the task sends. Same section below |
| **Stories** | Workbench stories the task adds or changes. Same section below |
| **Guardrails** | How a risky change to a live product is held back and undone. Same section below |
| **Steps** | Ordered implementer steps (mechanism-bearing only). Plan stage writes sidecar `{NNNN}-{step}.plan.md` per `skills/rr-builder/refs/plan-schema.md` (`step` = 1-based); after plan, add a one-line pointer on that item (`→ plan: \`{NNNN}-{step}.plan.md\``) — do **not** inline the plan sections here. Optional later: `→ review: \`…\`` / `→ refactor: \`…\`` pointers |
| **Verify / done** | **Markdown checklist** — each criterion is `- [ ] …` (product AC refs OK). See checkbox contract below |
| **Non-goals** | Explicit exclusions for this task |
| **Open risks** | Residual risks / `pending_tech` blockers |

Markdown + YAML only — no XML DSL.

### Experience, Emits, Stories, Guardrails

All four are in every new task. One that does not apply has exactly one line as its body: `n/a: <reason>`.

| Section | Required when | Shape |
|---------|---------------|-------|
| **Experience** | `kind: ui` | Four bullets: `**Flow:**` paths with anchors into `ux-flow.md`, at least one of them an `eac-…`; `**Screens:**` names from `structure.md`; `**States:**` names from its state matrix, plus `filled`; `**Copy:**` copy slot keys, or `none` |
| **Emits** | `kpi_ids` is not empty | Table `Event`, `Where`, `KPI`. One row per event, with its `name` from `metrics.yaml`; the KPI cell lists ids that are in its `feeds_kpi` and in `kpi_ids`. **Where** is the product fact and the place that sends it |
| **Stories** | The task adds or changes a component; check this for every `ui` task | One bullet per story: `Level/Component/State` in backticks (`skills/s-ux/refs/workbench.md` § Stories) |
| **Guardrails** | `pins.posture: brownfield` and `risk` is `medium` or `high` | Four bullets: `**Flag:**` its name and where it is asked; `**Kill switch:**` how to turn the change off without a deploy, and what happens to people in the middle of it; `**Alert:**` the signal, its threshold and who gets it, including the slice's guardrail KPIs; `**Rollback:**` the steps back, and what happens to data written meanwhile. **Flag** and **Kill switch** may be `none: <reason>`, for example for a migration; the other two always apply. What is enough: `skills/rr-planner/refs/guardrails.md` § The six guardrails |

- **A KPI without an event:** it is computed from data the product already has. Its row has `none` as the event and the source under **Where**: `| none | orders table | kpi-repeat-guardrail |`. Every id in `kpi_ids` is in at least one row.
- **No `ux-flow.md`, or one that does not cover the task** (minted alone: `skills/rr-planner/refs/mint.md`): **Flow** says in one to three lines what the person does and sees, and names the screen's path in the code. Screens and states come from the code.
- **No kernel:** the posture comes from `docs/rr/decisions.yaml`. Without that file, `brownfield` when people already use the product.
- Event properties stay in `metrics.yaml`, wording and layout in the UX files. Cite, do not copy.

Example, on a brownfield track, with `kind: ui`, `risk: high`, `kpi_ids: [kpi-guest-completion, kpi-repeat-guardrail]`:

```markdown
## Experience

- **Flow:** `docs/rr/slices/slice-001/ux-flow.md#flow` step 2; `docs/rr/slices/slice-001/ux-flow.md#eac-pay-as-guest`
- **Screens:** `checkout`
- **States:** `filled`, `loading`, `error`, `offline`
- **Copy:** `checkout.pay.submit`, `checkout.pay.error.refused`

## Emits

| Event | Where | KPI |
|-------|-------|-----|
| checkout_started | a guest opens `checkout` with an item in the cart; web client | kpi-guest-completion |
| checkout_completed | the provider accepts the payment; order service | kpi-guest-completion, kpi-repeat-guardrail |

## Stories

- `Pattern/PaymentForm/Filled`
- `Pattern/PaymentForm/Loading`
- `Pattern/PaymentForm/Error`
- `Pattern/PaymentForm/Offline`

## Guardrails

- **Flag:** `guest-checkout`, off by default; asked once, where `cart` links to `checkout`
- **Kill switch:** the same flag. Off hides the guest path; a guest who is already on `checkout` can still finish
- **Alert:** refused payments above 5% for 10 minutes, to the on-call engineer; `kpi-repeat-guardrail` past its kill threshold, to the payments lead
- **Rollback:** flag off, then revert. Guest orders already placed stay valid; no migration to undo
```

### Verify / done (checkbox contract)

**Verify / done** is the markable set for **task-validate** (with Goal / Obligations / Ship gates as additional rubric rows — see `skills/rr-builder/refs/task-validate.md`).

```markdown
## Verify / done

- [ ] AC-3.1 evidenced by integration test green
- [ ] eac-pay-as-guest walked, including its keyboard and failure runs
- [ ] `checkout_completed` asserted in a test, once per accepted payment
- [ ] Stories `Pattern/PaymentForm/*` render, accessibility check clean
- [ ] `guest-checkout` off: the old checkout is unchanged
```

| Rule | Detail |
|------|--------|
| Shape | Each item `- [ ]` or `- [x]`. No free-prose-only Verify section |
| Who marks | **task-validate** (and **step-validate** for plan Verify hooks) flips matching items to `- [x]` on that item’s **PASS**; FAIL and NOT CHECKED leave `- [ ]` and are recorded in the validate report (report is SoT for both) |
| Empty | At least one checkbox required |
| Sections above | One item per Experience AC, event, group of stories and flag that the task has |

## State of a task

Every skill that asks for the state of a task uses this table. First match wins.

| State | When |
|-------|------|
| **closed** | Status `done`, or `{NNNN}.task-validate.md` beside the task file ends with `task-validate: PASS` |
| **started** | `step_plan_done: true`, or `builder_stage` is something other than empty or `prepare` |
| **not started** | Everything else |

`done` has one writer: **rr-planner**, in the row and the file, when the user confirms that a task was built outside **rr-builder** (`skills/rr-planner/refs/mint.md` § Return). It means *not validated here*. **rr-builder** never writes `status`: a task it built stays `detailed` and is closed by its report, also when that has a `not checked:` line. `builder_stage` alone does not show that a task is closed: it stays at `task_validate` or `pr_validate` after a PASS. The script behind `--delivery-plan` does not read the report and counts a closed task as started.

## Id allocation

Mint via `docs/rr/tasks/registry.yaml` `next_id` (global monotonic). Ids start at **1** (never 0).

**Mechanical mint (stdout → value only).** From the project root; prints one integer, the next free id:

```bash
tasks=docs/rr/tasks
{
  sed -n 's/^next_id:[^0-9]*\([0-9][0-9]*\).*/\1/p' "$tasks/registry.yaml" 2>/dev/null | awk '{print $1 - 1}'
  find "$tasks" -name '[0-9]*.md' 2>/dev/null | sed -n 's|.*/\([0-9][0-9]*\)\.md$|\1|p'
  git log --all --format= --name-only -- "$tasks" 2>/dev/null | sed -n 's|.*/\([0-9][0-9]*\)\.md$|\1|p'
  git for-each-ref --format='%(refname)' refs/heads refs/remotes 2>/dev/null | sed -n 's|.*/feat/\([0-9][0-9]*\)-.*|\1|p'
} | awk '$1 + 0 > max { max = $1 + 0 } END { print max + 1 }'
```

The highest number wins, whether it comes from `next_id`, a task file here or on any other branch, or the name of a branch `feat/{NNNN}-*`. Allocate consecutive ids from the printed one, then write `next_id`, the first unused id, to the registry; create the file when it is missing. Emit only the allocated ids. No path listings or registry contents in chat.

Without `docs/rr/`: the same with `tasks=.ai/tasks`, one count for all folders.

Do not invent a second mint algorithm in phase contracts — this section is SoT.
