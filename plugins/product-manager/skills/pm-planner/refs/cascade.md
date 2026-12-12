# cascade

**Owner:** Plan level order, inheritance/narrowing, freeze/remap, per-level cycle variants and gates. Orchestration is SKILL Procedure step 4. Discover cascade (ES→MRD→BRD + business-case) is owned by `pm-discovery`.

## Happy path (Plan)

Canonical order for `--prd` / first Plan. Todo ids match SKILL Procedure. Auto-reflection ([goal-anchor.md](goal-anchor.md)) runs at every phase transition — not its own step.

**Hard rule:** `compose`/`humanize` after requirements facts are ready, **before** select / exit-gates / product-challenge / slice-freeze. Never after freeze.

**Hard rule:** `interview-score` sits the **product + UX lens**. Effort is engineering-sourced ([effort-request.md](effort-request.md)) — PM never estimates it; until sourced, features rank on R×I×C with “Effort pending (eng)”.

```mermaid
flowchart TD
  resolve[resolve] --> entryGate[entry-gate]
  entryGate --> posture[posture]
  posture --> standing[standing]
  standing --> interviewScore[interview-score]
  interviewScore -.->|Effort pending| effortRequest[Effort request to engineering]
  interviewScore --> requirements[requirements]
  requirements --> compose[compose-prd]
  compose --> humanize[humanize]
  humanize --> select[select]
  select --> exitGates[exit-gates]
  exitGates --> challenge[product-challenge]
  challenge --> sliceFreeze[slice-freeze]
  sliceFreeze --> write[write]
```

| Phase | Todo id | What happens | Stop / gate |
|-------|---------|--------------|-------------|
| 1 | `resolve` | Status-first + payload | Discover flags → route out |
| 2 | `entry-gate` | Frozen BRD + `business-case.yaml` | Fail → AskQuestion; no silent compose |
| 3 | `posture` | PRD-shape + Coach/Fast once | Confirm before mint |
| 4 | `standing` | Product constitution INDEX; skill-owned mint + humanize | Draft rev OK |
| 5 | `interview-score` | Interview (product + UX lens); RIC/RICE; feature briefs with UX-shape on UI-facing; Effort request for scored features | Refuse PM-estimated Effort; unsourced Effort stays “pending (eng)” |
| 6 | `requirements` | Full P1–P3 retained in facts | Do not shrink table |
| 7 | `compose` → `humanize` | Compose `Task` (`doc_type: prd`) then `compose-prose` | Gate 4; mandatory humanize |
| 8 | `select` | Thin `_status_:` subset for a coherent slice | Selection ≠ delete rows |
| 9 | `exit-gates` | WWAS + req-smell; Gate 6 stage-exit; Gate 7 if premise-critical | Freeze bar: [slice-brief.md](slice-brief.md) |
| 10 | `product-challenge` | Standard challenge (cheaper-first ladder first) | Open queues → drain, do not spawn |
| 11 | `slice-freeze` | Mint product slice brief (`slice-brief.md` + `slice-brief.yaml`) | Only after challenge clear / risk-accept + goal-likelihood stop + Effort sourced on every selected item |
| 12 | `write` | session-state + `status.yaml` + Next Up | Always |

### Side paths (not the happy path)

| Action | Sequence |
|--------|----------|
| `setup` | `resolve` → `setup` → stop |
| `research` / `challenge` alone | `resolve` → research/challenge (scoped load: one target + named contradiction candidates) → `write` |
| `freeze-slice` (selection already done) | `resolve` → `entry-gate` → `exit-gates` (smell) → `product-challenge?` → `slice-freeze` → `write` |
| `intake` | `resolve` → `entry-gate` → [intake-absorb.md](intake-absorb.md) stages 1–4 → `write`. Stage 3 may spawn challenge / Discover reopen per `refs/planning/intake.md` |
| `change` | Same spine, section-scoped; re-enter at affected phase, not full replay from posture unless redirect. **Stop-rule:** any constitution / PRD / feature-brief prose persist → mandatory `compose-prose` humanize + dirty challenge attestation **before** any challenge `Task` |

## Entry gate (before Plan)

SoT: [input-resolution.md](input-resolution.md) Entry gate (frozen BRD + `business-case.yaml`; brownfield = one AskQuestion). Do not restate conditions here. Phase id: `entry-gate`.

## Pre-Plan: posture

Before minting PRD / standing structure, run [project-posture.md](project-posture.md) **PRD-shape** (existence/commitment already confirmed in Discover). Offer Coach/Fast once ([plan-interview.md](plan-interview.md)). Do not re-run Discover posture/ideation. Phase id: `posture`.

## Level order (Plan)

Same spine as Happy path (Plan) above — do not invent a shorter order:

```
resolve → entry-gate → posture → standing → interview-score → requirements → compose → humanize → select → exit-gates → product-challenge → slice-freeze → write
```

Parents are frozen Discover docs — do not recompose them in Plan. Item identity: `refs/planning/doc-standards/item-schema.md`. Standing docs: [constitution.md](doc-standards/constitution.md), [feature-brief.md](doc-standards/feature-brief.md).

## Inheritance model

| Artifact | Inherits from | Narrows to |
|----------|---------------|------------|
| prd | Frozen ES + MRD + BRD + handoff | Capabilities, full requirements, WWAS AC, selection |
| feature briefs | Discover constraints + PRD capabilities | Product/UX Decision + UX-shape per feature |
| constitution | Discover constraints + product non-negotiables | Always-load INDEX (product principles, global UX baseline, product non-goals) |

### Inheritance rules

1. **No contradiction** — Plan facts align with frozen parents and handoff. Conflict → [goal-anchor.md](goal-anchor.md).
2. **No orphan items** — item-schema; verified by `validate_planning.sh`.
3. **Explicit narrowing** — record as a decision in `session-state.json`.
4. **Unknown vs off-level** — [note-sessions.md](note-sessions.md). Market/viability reopen → park and route to `pm-discovery`. Tech concern → park in `docs/pm/eng-handoff.md`.
5. **Selection ≠ shrink** — `_status_:` only; never delete deferred requirements to “match the slice.”
6. **Backward-chain challenge** — If current parents cannot support slice→Discover-objective (wrong Musts, Cost vs WWAS drift, obligation lies), Plan must challenge Discover: emit ranked Plan→Discover reopen candidates and route `ask-discover` — do not silent-unfreeze or bury as Plan-only HOLD ([goal-anchor.md](goal-anchor.md)).

## Per-level cycle

Orchestration owns the skill (SKILL Procedure step 4). For `prd` / `change` / `freeze-slice`, apply only Plan-variant work. Phase ids match Happy path (Plan):

| Phase id | Variant (Plan) |
|----------|----------------|
| Load | [prd.md](doc-standards/prd.md) + item-schema + [plan-interview.md](plan-interview.md) |
| `entry-gate` + `posture` | Re-decision sweep (`refs/planning/decision-ledger.md`); [note-sessions.md](note-sessions.md) sidecar; handoff summary; then Pre-Plan posture above |
| `standing` | Product constitution; skill-owned mint + humanize ([constitution.md](doc-standards/constitution.md), [feature-brief.md](doc-standards/feature-brief.md), [decision-lite.md](decision-lite.md)) |
| `interview-score` | Product + UX lens; [plan-interview.md](plan-interview.md) → [prioritization-lens.md](prioritization-lens.md); feature briefs (UX-shape on UI-facing) when scoring; Effort request per [effort-request.md](effort-request.md); mint ledger rationale on ranked leaves; after Q&A → notes + raw-history; reflect → [proactivity.md](proactivity.md). |
| `requirements` | Full P1–P3 set retained in facts — never shrink the table |
| `compose` → `humanize` | Compose `Task` (`doc_type: prd` only) → **mandatory** `skills/pm-discovery/refs/compose-prose.md`; clarification loop (`refs/planning/contracts.md`); dirty challenge attestation when clean (`refs/planning/baselines.md`). **Before** select / exit / challenge / freeze. |
| `select` | Thin `_status_:` subset for a coherent slice — prefer shorter Plan cycles over doc-only breadth; defer with status — do not delete rows or invent a “docs-complete” slice ([slice-brief.md](slice-brief.md)) |
| `exit-gates` | WWAS + [req-smell.md](req-smell.md); Gate 6 stage-exit; Gate 7 if premise-critical. Freeze bar: [slice-brief.md](slice-brief.md). |
| `product-challenge` | Standard challenge (inject Plan [challenge-method.md](challenge-method.md); compact `parent_summary`); cheaper-first ladder first; open queues → drain, do not spawn |
| `slice-freeze` | [slice-brief.md](slice-brief.md) mint; whole-PRD freeze = optional structure lock only |

Stop / resume: leave drafts on disk; checkpoint `session-state.json` with `checkpoint.status: paused`. Resume: `pm-planner --resume --output-dir <same-dir>`. Do not rewrite Discover docs.

## Per-level completion gates

| Gate | Owner | Done when |
|------|-------|-----------|
| 1 Section coverage | this file | Required PRD sections resolved or assumed `blocking: false` |
| 2 Goal anchor | [goal-anchor.md](goal-anchor.md) | That ref's conditions **including Standing self-challenge (auto-reflection)** at phase transitions |
| 3 Inheritance integrity | `refs/planning/success-criteria.md` | Static + judgment |
| 4 Compose acceptance | contracts + prd standard | Compose ok/accepted partial; humanize done |
| 5 Proactivity | [proactivity.md](proactivity.md) | Product + UX lens sat; Effort engineering-sourced before freeze ([effort-request.md](effort-request.md)) |
| 6 Stage-exit | [blind-spots.md](blind-spots.md) | Product-plan row (constitution + feature briefs + UX-shape complete); premise-critical → Gate 7 |
| 7 Viability | [expert-panel.md](expert-panel.md) | Advisory weight vs Discover binding — still required |
| Slice | [slice-brief.md](slice-brief.md) + req-smell + challenge-layers | Slice brief mint; selection intact; freeze-suggest = standard-clear or risk-accept |

## Freeze and remap

| Event | Rule |
|-------|------|
| First compose of PRD | Mint dense sibling IDs. Frontmatter `doc_rev: "?"`. |
| Slice freeze | Primary handoff — product slice brief (`slice-brief.md` + `slice-brief.yaml`) + `slice:` stamp; constitution may be `draft`. |
| Whole-PRD structure lock | Optional — add `prd` to `frozen_levels` + docs-patch mint. |
| Later insert on frozen PRD | Append next integer. Do not renumber. |
| Explicit re-compose | Allowed with remap; obligation-preserving → lock-target. |
| `--change` | Section + target. Skill classifies patch vs redirect vs open-next vs unfreeze. |

Unlock / patch-only-current: `refs/planning/baselines.md`.

## Advancing vs stopping

| Condition | Action |
|-----------|--------|
| Smell-clean (or holds); constitution present; selection intact; Effort engineering-sourced on every selected item; **and** auto-reflection clear; **and** no open standing red flag / Discover-reopen (or founder accept); **and** nature Done-when met or per-axis HOLD; **and** standard challenge clear **or** risk-accept — freeze bar SoT [slice-brief.md](slice-brief.md) + `refs/planning/challenge-layers.md` | Skill may **auto-suggest** slice freeze; mint slice brief on confirm |
| Selected item with Effort pending | Next Up = send / chase the [Effort request](effort-request.md) — do not offer freeze |
| Standing red flag / Discover-reopen open | Do **not** offer freeze as Next-Up; route `ask-discover` or record founder accept ([note-sessions.md](note-sessions.md)) |
| Smell-clean alone | **Anti-trigger** — per [slice-brief.md](slice-brief.md); run auto-reflection + standard challenge (or risk-accept) first |
| Open quality debt, user says freeze | **Quality veto** — refuse unless risk-accept AskQuestion → `dirty-accepted` |
| Draft Discover / solid subset | Work advance allowed when cited subset load-bearing-stable; freeze mint still needs frozen parents |
| Pending clarifications or gate gaps | Surface question → re-compose |
| Gate 7 `hold` / `pivot` / `kill` | expert-panel verdict ladder |
| Sprint/capacity language | Refuse; reframe as slice selection |
| Market/viability reopen | Route to `pm-discovery` — do not silent-unfreeze Discover |

Next Up close habits: `refs/planning/progress.md`. Process-ownership: `INTENT.md` UX.

## Session state

Persist: `refs/planning/output-formats.md`. Skill updates `level_facts`, `item_registry`, `frozen_levels`, `composed_docs`, ledger, `status.yaml` (incl. `slice:`). Compose writes `prd.md` + `items.json`; skill owns standing docs mint paths (constitution-primary) and the slice brief.
