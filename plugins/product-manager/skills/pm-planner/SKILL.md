---
name: pm-planner
description: /pm-planner — trustworthy product Plan after Discover freeze; PRD, product constitution, feature briefs, WWAS AC, RICE with engineering-sourced Effort, slice brief freeze.
disable-model-invocation: true
---

# pm-planner

**Human overview:** [README.md](README.md)

## Purpose

Produce a **trustworthy product Plan** from a **frozen business case**: PRD+ (full feature requirement sets, scored backlog, WWAS AC, selection status), a standing **product constitution** (product principles, global UX baseline, product non-goals), per-feature **feature briefs** (product/UX Decision + UX-shape), **RICE** whose Effort is **engineering-sourced** ([effort-request.md](refs/effort-request.md)), and a compact **product slice brief** freeze ([slice-brief.md](refs/slice-brief.md)). Lenses = **product + UX**. PM owns value + viability; UX-shape states flows, states, and patterns (never visual specs); engineering owns feasibility and how — tech questions park in `docs/pm/eng-handoff.md` as Engineering handoff (out of PM scope). **Success** = raises the odds the slice reaches the frozen Discover objective / OMTM — sourced Effort + a complete slice brief are **necessary preconditions**, not the finish line. Freeze only when further Plan work stops moving that likelihood **and** no open standing red flag / Discover-reopen blocks it — **not** product-doc section coverage or smell-clean ceremony. Discover (ES→MRD→BRD + `business-case.yaml`) is owned by `pm-discovery`. This skill owns Plan Q&A and routing. Compose, research, and challenge run as non-interactive `Task` agents under `agents/planning/*`. Cascade prose persists only after `skills/pm-discovery/refs/compose-prose.md` → `humanizer:humanizer`.

## When to use

- Bootstrap or repair the docs framework (`--setup`) — does not start Plan
- Compose or change PRD / standing Plan docs (`--prd`, `--change`) after Discover freeze
- Absorb ad-hoc product intent into Plan docs + selection (`--intake`) — stages 1–4 only
- Select requirements and freeze a slice brief (`--freeze-slice` / NL)
- Resume a paused Plan session (`--resume`)
- Research or challenge **existing** Plan docs (PRD, constitution, feature briefs, AC)

## When not to use

- Problem, market, viability, ideation, GTM framing, or BRD work → `pm-discovery`
- Traditional sprint / capacity / velocity ceremony → refuse; reframe as slice selection
- Release/version bundling of slices → deferred; do not invent those artifacts this pass
- Feasibility, sizing, system design, implementation, or ticket writing → Engineering handoff (out of PM scope): park in `docs/pm/eng-handoff.md`; hand the frozen slice brief to engineering
- Artifact-type advice (skill vs command, process checklist) that is not a product to plan
- Inventing docs to run research or challenge — those actions require existing docs ([input-resolution.md](refs/input-resolution.md))
- Starting Plan without frozen BRD + `business-case.yaml` — [input-resolution.md](refs/input-resolution.md) Entry gate
- Expecting host-repo PR/Actions to validate `docs/pm/` — that is plugin-runtime only (`validate_planning.sh` when skills run)

## Procedure

TodoWrite `merge: false` before step 1 with stable ids matching [cascade.md](refs/cascade.md) Happy path (Plan): `resolve` → `setup?` → `entry-gate` → `posture` → `standing` → `interview-score` → `requirements` → `compose` → `humanize` → `select` → `exit-gates` → `product-challenge` → `slice-freeze` → `write`. Mark `completed` before advancing. Omit Plan-body todos when `action` is `research` or `challenge` (only `resolve` → research/challenge → `write`). When `action` is `setup`: only `resolve`, `setup`. When `action` is `freeze-slice` with selection already done: `resolve` → `entry-gate` → `exit-gates` → `product-challenge?` → `slice-freeze` → `write`. When `action` is `intake`: `resolve` → `entry-gate` → intake-absorb (stages 1–4) → `write`.

Phrases: `refs/planning/progress.md` on every invocation.

1. **resolve** — Load [input-resolution.md](refs/input-resolution.md). Prefer `--prd` / `--change` / `--intake` / `--freeze-slice` / `--research` / `--challenge` / `--setup` / `--resume`. Discover flags/NL → stop and route to `pm-discovery`. Sprint/capacity/velocity → refuse and reframe as slice selection. Status-first: `docs/pm/pm-status.yaml` then `docs/pm/{track}/plan/status.yaml` + **session-state via** `sh scripts/session_state.sh view --path {output_dir}/session-state.json` (never full-file `Read`). Entry gate also reads discovery detail. Rewrite/sync via `refs/planning/setup.md` / `refs/planning/agent-config.md`. Done: payload emitted; resume/status-first tool output includes a session-state projection.

| `payload.action` | Next | Todos after `resolve` |
|------------------|------|------------------------|
| `setup` | step 2 (completes `write`). Stop. | `setup` |
| `prd`, `change` | step 3 → Plan body → write | Happy path: `entry-gate` through `write` |
| `intake` | step 3 → [intake-absorb.md](refs/intake-absorb.md) → write | `entry-gate` → intake stages → `write` |
| `freeze-slice` | step 3 → truncated freeze path → write | `entry-gate` → `exit-gates` → `product-challenge?` → `slice-freeze` → `write` |
| `research`, `challenge` | step 5 (completes `write`) | `write` only |

2. **setup** — Load `refs/planning/setup.md`. Run `sh scripts/validate_planning.sh --setup --repo-root <PROJECT_ROOT>`. Completes `write`. Do not start Plan compose. Do **not** install host CI/Actions for planning validation — validate only when the plugin runs `validate_planning.sh`. Default `output_dir` = `docs/pm/{track}/plan/`.

3. **entry-gate** — Enforce [input-resolution.md](refs/input-resolution.md) Entry gate. On fail → AskQuestion (migrate brownfield | run `pm-discovery` | abort). Do not silent-compose. For `intake`, also load `refs/planning/intake.md`.

3b. **intake** — When `action: intake`: load [intake-absorb.md](refs/intake-absorb.md). Drive stages 1–4 (situate → docs absorb → challenge/impact → select). Completes `write` with Next Up per that ref (slice freeze when ready, or Effort request to engineering when unsourced). On Discover reopen / unfreeze → route per absorb wrapper.

4. **Plan body** — Load [cascade.md](refs/cascade.md) Happy path / Side paths; for `prd` / `change` / `freeze-slice` run phases in that order (truncated per Side paths). Before marking any phase todo `completed`, run [goal-anchor.md](refs/goal-anchor.md) **Standing self-challenge** (auto-reflection — `refs/planning/challenge-layers.md`). Invariants only: product + UX lens in `interview-score`; Effort engineering-sourced ([effort-request.md](refs/effort-request.md)) — never PM-estimated; humanize-before-select order per cascade; freeze bar per [slice-brief.md](refs/slice-brief.md). Done: cascade Advancing vs stopping or pause checkpoint.

5. **research / challenge** — Load `refs/planning/contracts.md`. Research: obey [research-method.md](refs/research-method.md). Challenge: obey Plan [challenge-method.md](refs/challenge-method.md) + [blind-spots.md](refs/blind-spots.md) + `refs/planning/decision-ledger.md` + `refs/planning/challenge-layers.md` (inject challenge-method into challenge `Task`; Discover stems → Discover challenge-method). Scoped load: one target doc + named contradiction candidates — never a corpus dump. **Before founder-facing post-report / cheaper-first clarifications:** Read probe `docs/GLOSSARY.md` (+ `docs/ACRONYMS.md` when present) per `refs/planning/project-lexicon.md`. **Dogfood:** classify forks demo-blocking vs volume/edge per challenge-layers § Dogfood scope filter — auto-defer non-demo-blocking with report note; do not queue. **Delivery:** honor **effective** `payload.question_mode` on post-report, cheaper-first, and risk-accept paths (`ask` → `AskQuestion`; `text` → inline; `adaptive` → per-question heuristic in [goal-anchor.md](refs/goal-anchor.md)). Record `delivery` on each clarification. Completes `write`.

6. **write** — Apply `refs/planning/success-criteria.md`, pre-save ([proactivity.md](refs/proactivity.md)), persist `session-state.json` **via** `scripts/session_state.sh` mutators + `docs/pm/{track}/plan/status.yaml` + refresh `pm-status.yaml`. **Pending clarifications:** normalize to `refs/planning/output-formats.md` schema (`question`, `context`, `delivery`, optional `dogfood_recommendation`; `options[]` only when `delivery: ask`); surface per item `delivery` — `text` / auto-long inline in chat, not AskQuestion-shaped queue. Multi-doc absorb → **batch** parallel mutators / compose `Task` (do not serial-invent across many files). First compose: emit `docs/pm/agent.plan.md` + sync root SoT. Next Up / freeze-suggest: `refs/planning/progress.md` + `refs/planning/challenge-layers.md`. Done: session-state + statuses written (no full-file checkpoint `Read`).

## Shared refs (load on demand)

| Ref | When |
|-----|------|
| [input-resolution.md](refs/input-resolution.md) | Every invocation |
| [intake-absorb.md](refs/intake-absorb.md) | `action: intake` |
| `refs/planning/intake.md` | Intake situate + pipeline stages |
| `refs/planning/progress.md` | Every invocation |
| `refs/planning/challenge-layers.md` | Challenge / freeze-suggest / auto-reflection |
| `refs/planning/setup.md` / `refs/planning/baselines.md` / `refs/planning/agent-config.md` | Setup; **version law** (freeze / open-next); sync |
| [cascade.md](refs/cascade.md) / [project-posture.md](refs/project-posture.md) | Plan body |
| [plan-interview.md](refs/plan-interview.md) / [prioritization-lens.md](refs/prioritization-lens.md) | `interview-score` (product + UX lens) |
| [effort-request.md](refs/effort-request.md) | Feature scored on R×I×C and Effort pending; recording engineering's answer |
| [nature-expectation-packs.md](refs/nature-expectation-packs.md) | Interview / nature reflection (reflect → derive → elicit; not a pack fire-table) |
| [doc-standards/prd.md](refs/doc-standards/prd.md) / [constitution.md](refs/doc-standards/constitution.md) / [feature-brief.md](refs/doc-standards/feature-brief.md) | Compose standing + PRD |
| [decision-lite.md](refs/decision-lite.md) | Co-load with feature-brief / constitution shards |
| [req-smell.md](refs/req-smell.md) / [slice-brief.md](refs/slice-brief.md) | Pre-freeze / slice freeze (freeze bar SoT = slice-brief) |
| [challenge-method.md](refs/challenge-method.md) / [blind-spots.md](refs/blind-spots.md) | Challenge / stage-exit |
| [research-method.md](refs/research-method.md) | Research action |
| [proactivity.md](refs/proactivity.md) | Pre-save / write |
| [goal-anchor.md](refs/goal-anchor.md) / [expert-panel.md](refs/expert-panel.md) | Plan pass / Gate 2; Gate 7 / resume viability |
| [note-sessions.md](refs/note-sessions.md) | After every Q&A; Plan level entry |
| [domain-routing.md](refs/domain-routing.md) | Challenge / blind-spot domain placement; access-axis placement |
| `skills/pm-discovery/refs/compose-prose.md` | Every cascade `.md` persist |
| `refs/planning/project-lexicon.md` | After compose-prose (lexicon harvest); **before** founder-facing challenge clarifications (Read probe when `docs/GLOSSARY.md` exists) |
| `skills/pm-discovery/refs/business-case-handoff.md` | Entry gate |
| `refs/planning/contracts.md` | Before any `Task` |
| `scripts/session_state.README.md` | resolve / resume / write session-state (run CLI; do not load `.py`) |
| Shared package | plugin `refs/planning/` (link there directly — no skill stubs). Versioning SoT: `refs/planning/baselines.md` only. |

No matching technique ref → stop + AskQuestion; do not invent procedure.

## Agent delegation

Set `model` per `refs/agent-model-classes.md` at plugin root when spawning `Task`.

| Agent | Path | Model class | Contract |
|-------|------|-------------|----------|
| compose | `agents/planning/compose.md` | `author` | `refs/planning/contracts.md` — allowlist `prd` |
| research | `agents/planning/research.md` | `judge` | `refs/planning/contracts.md` |
| challenge | `agents/planning/challenge.md` | `judge` | `refs/planning/contracts.md` + Plan [challenge-method.md](refs/challenge-method.md) inject; compact `parent_summary` |

Compose does **not** own humanize — skill runs `skills/pm-discovery/refs/compose-prose.md` after draft receipt.
