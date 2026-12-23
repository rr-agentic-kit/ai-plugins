---
name: rr-requirements
description: /rr-requirements — what to build after Discover freeze; PRD with sized features, slice freeze, challenge, intake. No stack or design questions.
disable-model-invocation: true
---

# rr-requirements

**Human overview:** [README.md](README.md)

## Purpose

Settle **what** to build from a **frozen business case**, and hand a slice to the How phase. The skill proposes options and defaults; the user picks. It asks only requirements questions: stack, mechanism, UX-shape and configuration values go to the decision backlog `docs/rr/decisions.yaml` ([altitude-router.md](refs/altitude-router.md)).

Artifacts: full feature requirement sets, a backlog scored with Effort sizes (`S`/`M`/`L`/`XL`, assumptions stated), WWAS AC, KPIs per feature (PRD Measurement + `metrics.yaml`), user journeys (`journeys.md`), standing constitution, deltas for decisions already settled, and a slice kernel (`slice.yaml`). **Success** = raises the odds the builder reaches the frozen Discover objective / OMTM; a pin-complete kernel is a **precondition**, not the finish line. Freeze only when further Plan work stops moving that likelihood **and** no open standing red flag / Discover-reopen blocks it — **not** product-doc section coverage or smell-clean ceremony. Discover (ES→MRD→BRD + `business-case.yaml`) is owned by `rr-discovery`. This skill owns Plan Q&A and routing. Compose, research, and challenge run as non-interactive `Task` agents under `agents/planning/*`. Cascade prose persists only after `skills/rr-discovery/refs/compose-prose.md` → `humanizer:humanizer`. Ambient context-budget hooks (Cursor + Claude) inject soft/hard attention when the plugin is installed — [context-budget.md](refs/context-budget.md).

## When to use

- Bootstrap or repair the docs framework (`--setup`) — does not start Plan
- Compose or change PRD / standing Plan docs (`--prd`, `--change`) after Discover freeze
- Absorb ad-hoc product intent into Plan docs + selection (`--intake`) — stages 1–4 only; no code
- Add or repair the KPIs of an existing PRD (`--measure`): Measurement section + `metrics.yaml`
- Select requirements and freeze a slice (`--freeze-slice` / NL)
- Resume a paused Plan session (`--resume`)
- Research or challenge **existing** Plan docs (PRD, constitution, deltas, AC)
- Optimize oversized Plan docs (`--optimize`) — suggest → AskQuestion → apply

## When not to use

- Problem, market, viability, ideation, GTM framing, or BRD work → `rr-discovery`
- Traditional sprint / capacity / velocity ceremony → refuse; reframe as slice selection
- Release/version bundling of slices → deferred; do not invent those artifacts this pass
- Choosing stack, architecture, mechanism or UX-shape → How phase: `rr-planner`, or `rr-builder --prepare` while the installed plugin does not have it
- Implementation, Execute, ship-check, code review, or ticket writing that is not cascade planning → **rr-builder**
- Artifact-type advice (skill vs command, process checklist) that is not a product to plan
- Inventing docs to run research or challenge — those actions require existing docs ([input-resolution.md](refs/input-resolution.md))
- Starting Plan without frozen BRD + `business-case.yaml` — [input-resolution.md](refs/input-resolution.md) Entry gate
- Expecting host-repo PR/Actions to validate `docs/rr/` — that is plugin-runtime only (`validate_planning.sh` when skills run)

## Procedure

TodoWrite `merge: false` before step 1 with stable ids matching [cascade.md](refs/cascade.md) Happy path (Plan): `resolve` → `setup?` → `entry-gate` → `posture` → `standing` → `interview` → `requirements` → `compose` → `humanize` → `journeys` → `select` → `exit-gates` → `tech-challenge` → `slice-freeze` → `write`. Mark `completed` before advancing. Omit Plan-body todos when `action` is `research` or `challenge` (only `resolve` → detect → research/challenge → `write`). When `action` is `setup`: only `resolve`, `setup`. When `action` is `optimize`: `resolve` → optimize loop → `write`. When `action` is `measure`: `resolve` → `entry-gate` → `measure` → `compose` → `humanize` → `write`. When `action` is `freeze-slice` with selection already done: `resolve` → `entry-gate` → `exit-gates` → `tech-challenge?` → `slice-freeze` → `write`. When `action` is `intake`: `resolve` → `entry-gate` → intake-absorb (stages 1–4 + open-task sync) → `write`.

Phrases: `refs/planning/progress.md` on every invocation.

1. **resolve** — Load [input-resolution.md](refs/input-resolution.md). Prefer `--prd` / `--change` / `--intake` / `--measure` / `--freeze-slice` / `--research` / `--challenge` / `--optimize` / `--setup` / `--resume`. Discover flags/NL → stop and route to `rr-discovery`. Sprint/capacity/velocity → refuse and reframe as slice selection. Status-first: `docs/rr/status.yaml` then `docs/rr/{track}/requirements/_state/status.yaml` + **session-state via** `sh scripts/session_state.sh view --path {output_dir}/_state/session-state.json` (never full-file `Read`). An older layout present (`refs/planning/setup.md` § Migrate an older layout) → run that migration procedure before any write. Entry gate also reads the `business/` area status. Rewrite/sync via `refs/planning/setup.md` / `refs/planning/agent-config.md`. Done: payload emitted; resume/status-first tool output includes a session-state projection.

| `payload.action` | Next | Todos after `resolve` |
|------------------|------|------------------------|
| `setup` | step 2 (completes `write`). Stop. | `setup` |
| `prd`, `change` | step 3 → Plan body → write | Happy path: `entry-gate` through `write` |
| `intake` | step 3 → [intake-absorb.md](refs/intake-absorb.md) → write | `entry-gate` → intake stages → `write` |
| `measure` | step 3 → step 4b → write | `entry-gate` → `measure` → `compose` → `humanize` → `write` |
| `freeze-slice` | step 3 → truncated freeze path → write | `entry-gate` → `exit-gates` → `tech-challenge?` → `slice-freeze` → `write` |
| `optimize` | step 5b (completes `write`) | `write` only |
| `research`, `challenge` | step 5 (completes `write`) | `write` only |

2. **setup** — Load `refs/planning/setup.md`. Older layout present → its § Migrate an older layout first (dry run, show, confirm). Run `sh scripts/validate_planning.sh --setup --repo-root <PROJECT_ROOT>`. Completes `write`. Do not start Plan compose. Do **not** install host CI/Actions for planning validation — validate only when the plugin runs `validate_planning.sh`. Default `output_dir` = `docs/rr/{track}/requirements/`; standing docs and deltas go to the sibling `docs/rr/{track}/solution/`.

3. **entry-gate** — Enforce [input-resolution.md](refs/input-resolution.md) Entry gate. On fail → AskQuestion (migrate brownfield | run `rr-discovery` | abort). Do not silent-compose. For `intake`, also load `refs/planning/intake.md`.

3b. **intake** — When `action: intake`: load [intake-absorb.md](refs/intake-absorb.md). Drive stages 1–4 (situate → docs absorb → challenge/impact → select) + open-task stub sync. **Never code.** Completes `write` with Next Up peer **rr-builder** `--feature` (default) or `--adhoc` (urgent) for stages 5–7 when ready — invoke `skills/rr-builder/SKILL.md` + purpose (Task or Read SKILL); do not Read builder refs. On Discover reopen / unfreeze → route per absorb wrapper (block builder code).

4. **Plan body** — Load [cascade.md](refs/cascade.md) Happy path / Side paths; for `prd` / `change` / `freeze-slice` run phases in that order (truncated per Side paths). Before marking any phase todo `completed`, run [goal-anchor.md](refs/goal-anchor.md) **Standing self-challenge** (auto-reflection — `refs/planning/challenge-layers.md`). Invariants only: interview rounds of at most 3 decisions with options ([plan-interview.md](refs/plan-interview.md)); humanize-before-select order per cascade; `journeys` after `humanize`, by path load of `skills/s-ux/SKILL.md` with `--journeys`, inside this skill's rounds and `question_mode`; scoped load per [context-budget.md](refs/context-budget.md); freeze bar per [execute-handoff.md](refs/execute-handoff.md). Done: cascade Advancing vs stopping or pause checkpoint.

4b. **measure** — When `action: measure`: no PRD → `MISSING_DOCS`. Run `refs/planning/measurement.md` § Procedure: propose KPIs as options and defaults ([plan-interview.md](refs/plan-interview.md) rounds), then compose `Task` (`doc_type: prd`) for the Measurement section → `skills/rr-discovery/refs/compose-prose.md` → write `metrics.yaml`. Dirty the PRD challenge attestation and classify the patch as for `--change` (`refs/planning/baselines.md`). `prd` and `change` run the same procedure from `interview` to `humanize`, `intake` in its stage 2. Done: every feature in scope of the action has a row or a reason; no `METRICS_*` error.

5. **research / challenge** — Load `refs/planning/contracts.md`. Pre-Task: context-budget detect per [context-budget.md](refs/context-budget.md). Research: obey [research-method.md](refs/research-method.md). Challenge: obey Plan [challenge-method.md](refs/challenge-method.md) + [blind-spots.md](refs/blind-spots.md) + `refs/planning/decision-ledger.md` + `refs/planning/challenge-layers.md` (inject challenge-method into challenge `Task`; Discover stems → Discover challenge-method). **Before founder-facing post-report / cheaper-first clarifications:** Read probe `docs/GLOSSARY.md` (+ `docs/ACRONYMS.md` when present) per `refs/planning/project-lexicon.md`. **Dogfood:** classify forks demo-blocking vs volume/edge per challenge-layers § Dogfood scope filter — auto-defer non-demo-blocking with report note; do not queue. **Delivery:** honor **effective** `payload.question_mode` on post-report, cheaper-first, and risk-accept paths (`ask` → `AskQuestion`; `text` → inline; `adaptive` → per-question heuristic in [goal-anchor.md](refs/goal-anchor.md)). Record `delivery` on each clarification. Completes `write`.

5b. **optimize** — Load [context-budget.md](refs/context-budget.md) `--optimize` procedure. Completes `write`.

6. **write** — Apply `refs/planning/success-criteria.md`, pre-save ([proactivity.md](refs/proactivity.md)), persist `session-state.json` **via** `scripts/session_state.sh` mutators + `docs/rr/{track}/requirements/_state/status.yaml` + refresh the summary `docs/rr/status.yaml`. **Pending clarifications:** normalize to `refs/planning/output-formats.md` schema (`question`, `context`, `delivery`, optional `dogfood_recommendation`; `options[]` only when `delivery: ask`); surface per item `delivery` — `text` / auto-long inline in chat, not AskQuestion-shaped queue. Multi-doc absorb → **batch** parallel mutators / compose `Task` (do not serial-invent across many files). First compose: emit `docs/rr/agent.plan.md` + sync root SoT. List the `assumed` backlog entries of this run under "assumed defaults (change anytime)". Next Up / freeze-suggest: `refs/planning/progress.md` + `refs/planning/challenge-layers.md`; after a slice freeze → `rr-planner` (How), per [execute-handoff.md](refs/execute-handoff.md) Next Up. Done: session-state + statuses written (no full-file checkpoint `Read`).

## Shared refs (load on demand)

| Ref | When |
|-----|------|
| [input-resolution.md](refs/input-resolution.md) | Every invocation |
| [intake-absorb.md](refs/intake-absorb.md) | `action: intake` |
| `refs/planning/intake.md` | Intake situate + pipeline stages |
| `refs/planning/progress.md` | Every invocation |
| `refs/planning/challenge-layers.md` | Challenge / freeze-suggest / auto-reflection |
| `refs/planning/setup.md` / `refs/planning/baselines.md` / `refs/planning/agent-config.md` | Setup; **version law** (freeze / open-next / ship); sync |
| [cascade.md](refs/cascade.md) / [project-posture.md](refs/project-posture.md) | Plan body |
| [altitude-router.md](refs/altitude-router.md) | Before every question to the user; layer and class of each candidate |
| `refs/planning/decision-horizons.md` | Ask rule; adding or settling an entry in `docs/rr/decisions.yaml` |
| `refs/planning/measurement.md` | `action: measure`; proposing KPIs in `interview`; writing `metrics.yaml`; `pins.metrics` at slice freeze |
| [plan-interview.md](refs/plan-interview.md) / [prioritization-lens.md](refs/prioritization-lens.md) / [system-design.md](refs/system-design.md) | `interview`: rounds, scoring, scope boundaries + cost risks |
| [nature-expectation-packs.md](refs/nature-expectation-packs.md) | Interview / nature reflection (reflect → derive → propose defaults; not a pack fire-table) |
| [doc-standards/prd.md](refs/doc-standards/prd.md) / constitution / architecture / feature-delta | Compose standing + PRD |
| [decision-lite.md](refs/decision-lite.md) | Co-load with feature-delta / architecture / standing shards |
| [context-budget.md](refs/context-budget.md) | After standing; pre research/challenge Task; `--optimize`; plugin hooks; scoped-load SoT |
| `skills/s-ux/SKILL.md` `--journeys` | `journeys` phase; intake stage 2 when a user-facing feature changes |
| [req-smell.md](refs/req-smell.md) / [execute-handoff.md](refs/execute-handoff.md) | Pre-freeze / slice freeze (freeze bar SoT = execute-handoff) |
| [challenge-method.md](refs/challenge-method.md) / [blind-spots.md](refs/blind-spots.md) | Challenge / stage-exit |
| [research-method.md](refs/research-method.md) | Research action |
| [proactivity.md](refs/proactivity.md) | Pre-save / write |
| [goal-anchor.md](refs/goal-anchor.md) / [expert-panel.md](refs/expert-panel.md) | Plan pass / Gate 2; Gate 7 / resume viability |
| [note-sessions.md](refs/note-sessions.md) | After every Q&A; Plan level entry |
| [domain-routing.md](refs/domain-routing.md) | Challenge / blind-spot domain placement; access-axis placement |
| `skills/rr-discovery/refs/compose-prose.md` | Every cascade `.md` persist |
| `refs/planning/project-lexicon.md` | After compose-prose (lexicon harvest); **before** founder-facing challenge clarifications (Read probe when `docs/GLOSSARY.md` exists) |
| `skills/rr-discovery/refs/business-case-handoff.md` | Entry gate |
| `refs/planning/contracts.md` | Before any `Task` |
| `scripts/session_state.README.md` | resolve / resume / write session-state (run CLI; do not load `.py`) |
| Shared package | plugin `refs/planning/` (link there directly — no skill stubs). Versioning SoT: `refs/planning/baselines.md` only — future Execute loads the same file. |

No matching technique ref → stop + AskQuestion; do not invent procedure.

## Agent delegation

Set `model` per `refs/agent-model-classes.md` at plugin root when spawning `Task`.

| Agent | Path | Model class | Contract |
|-------|------|-------------|----------|
| compose | `agents/planning/compose.md` | `author` | `refs/planning/contracts.md` — allowlist `prd` |
| research | `agents/planning/research.md` | `judge` | `refs/planning/contracts.md` |
| challenge | `agents/planning/challenge.md` | `judge` | `refs/planning/contracts.md` + Plan [challenge-method.md](refs/challenge-method.md) inject; compact `parent_summary` |

Compose does **not** own humanize — skill runs `skills/rr-discovery/refs/compose-prose.md` after draft receipt.
