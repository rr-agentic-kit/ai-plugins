# rr-requirements

The **What** phase: from a frozen `business-case.yaml` to a scoped, sized and frozen slice. Human index only — runtime is [SKILL.md](SKILL.md) + [refs/](refs/).

## Why

Discover proves the bet. This skill then settles what to build: which features, for whom, how well, and what stays out. It proposes options and defaults, so you pick answers instead of sitting through a long interview.

It leaves the stack, the mechanism and the shape of the UI to the How phase. When such a question comes up, it is written to `docs/rr/decisions.yaml` with a proposed default and the point by which someone has to decide. A question about a database index never interrupts a PRD session.

The work succeeds when it raises the odds that the builder reaches the frozen business objective. A frozen slice is a step on that path. Freeze when more planning would no longer change those odds and no red flag or reopened Discover question is left. Complete sections and clean wording alone are not a reason to freeze.

The skill refuses to start without a frozen BRD, to cut requirements from the table to match a slice, to freeze vague acceptance criteria, to run sprint ceremony, and to load oversized plan docs in full.

## What

Owns the PRD, the user journeys (`journeys.md`, written with `s-ux`), feature sizing, KPIs (PRD Measurement section and `metrics.yaml`), acceptance criteria (WWAS), selection, slice freeze (`docs/rr/slices/{slice_id}/slice.yaml`), and research and challenge on those documents. It also keeps the standing **constitution** (product non-negotiables and existing law) and writes a feature delta when a feature-level decision is already settled. Discover (ES→MRD→BRD + business-case) is `rr-discovery`. Cascade `.md` persists only after `skills/rr-discovery/refs/compose-prose.md` → `humanizer:humanizer`.

**Context budget:** `scripts/context_budget.sh` (tiktoken soft≥5k / hard≥8k). Dual-runtime plugin hooks (Cursor `hooks/cursor.json` + Claude `hooks/hooks.json`) inject soft/hard attention receipts when plan docs grow or the prompt mentions `rr-requirements` or `rr-planner`. Skill detect after `standing` and before research/challenge; hard → `CONTEXT_BUDGET_EXCEEDED` + scoped load — not auto-rewrite. SoT: [refs/context-budget.md](refs/context-budget.md). Monorepo hook authoring: `.agents/hooks.md`.

**Explicitly no traditional sprints** (no capacity/velocity theater). Sequencing language: **slice / phase / selected requirements**. Release/version bundling of frozen slices is a later Plan add-on — not this skill’s inventiveness.

**Out of scope:** choosing stack, architecture, mechanism or UX-shape and preparing tasks (How phase: **rr-planner**); coding, ship checks or ticket writing (**rr-builder**).

## Actions

| id | outcome | pick when |
|----|---------|-----------|
| `setup` | docs/ framework bootstrap | Shared setup |
| `prd` | Compose PRD + standing Plan path | Entry gate passed |
| `change` | Patch PRD / delta / AC section | `--change` + section + target |
| `intake` | The idea is in the docs, checked against the rest and selected or parked. No task and no code | `--intake` / idea / coverage / “build X” needing Plan |
| `measure` | Add or repair the KPIs of an existing PRD: Measurement section and `metrics.yaml` | `--measure`; a PRD without Measurement, or metric names that changed in Discover |
| `freeze-slice` | Mint `slice.yaml` + stamp slice | Selected requirements + standard challenge clear or risk-accept (smell-clean alone insufficient); every selected feature has a size with assumptions, and a KPI or a reason for having none |
| `research` | Cited findings on existing docs (scoped load) | Post-compose |
| `challenge` | Technical pre-mortem + red-team (**standard**; add `deep` for exhaustive) | Prefer Plan targets; compact parent summary |
| `optimize` | Suggest rewrite/split/refile alternatives for soft/hard docs | `--optimize` / NL context budget |

`--resume` is a **selector** (continue Plan checkpoint), not a primary action — [input-resolution.md](refs/input-resolution.md).

## When

### Use when

- Frozen BRD + `business-case.yaml` exist and you need Plan (`--prd`, `--change`, `--intake`, `--freeze-slice`)
- Absorb an ad-hoc idea / requirement / “build X” into the docs, before it becomes a task (`--intake`). To end with a planned task instead, use `rr-planner --intake`
- The PRD exists, but it does not say how you will know that a feature worked (`--measure`)
- Research or challenge **Plan** docs (`--research`, `--challenge`) with scoped load
- Plan docs hit soft/hard token tiers (`--optimize`) or ambient hook attention
- Shared `--setup` or continue a paused Plan session (`--resume` selector) — `--setup` does **not** install host planning CI

### Avoid when

- Problem, market, viability, ideation, beachhead → `rr-discovery`
- Starting Plan without freeze + handoff (entry gate)
- Asking for sprint planning / velocity as Plan process
- Asking this skill to invent a release/version plan this pass
- Asking which stack, library or UI pattern to use → `rr-planner`
- Asking this skill to plan a task or to write code → `rr-planner` and `rr-builder`, after the requirement is in the docs
- Expecting silent auto-rewrite of fat docs without AskQuestion
- Expecting the host repo’s Actions to validate planning docs — plugin-runtime only

## Philosophy

- **Goal-likelihood over ceremony** — Plan succeeds when it raises builder→Discover-objective odds; freeze is a gate when marginal Plan work stops moving that likelihood — not the north-star
- **Layered scrutiny** — Auto-reflection → smells → `--challenge` (standard) → `--challenge deep` (`refs/planning/challenge-layers.md`); smell-clean ≠ challenged
- **Ask at the right level** — A round holds at most three decisions, each with options and a recommendation. The rest are defaults you can change at any time
- **Honest sizes** — Features are sized `S`, `M`, `L` or `XL`, and each size says what it assumes. No design is needed first; a wrong assumption means a new size
- **Measure what you would act on** — Each feature names the business metric it should move, with a target and, when it helps, the value at which you would stop. When no value would change what you do, a one-line reason replaces the KPI
- **Light handoff** — The frozen slice says what to achieve, what binds it, which horizon it serves and which metrics it moves. Undecided How questions travel with it in the backlog
- **Context budget** — tiktoken detect; constitution-primary always-load; architecture = tech ADRs only; `--optimize` suggest→AskQuestion→apply
- **Full scope honesty + thin selection** — `_status_:` never deletes the requirement table; entry gate = frozen BRD + valid `business-case.yaml`
- **Nature reflection** — Reflect on product nature → derive what this kind of product owes its users → propose defaults; do not wait for a founder dump or dump a universal checklist

## UX

Process-ownership (user is not process-owner): `INTENT.md` UX. Skill-local chrome below.

### Invoke

Flags (`--setup` / `--prd` / `--change` / `--intake` / `--measure` / `--freeze-slice` / `--research` / `--challenge` / `--challenge deep` / `--optimize` / …) or clear Plan NL; bare invoke never silent-composes without entry gate.

### Intake

Status-first (summary → area `status.yaml` + session-state **via** `scripts/session_state.sh view`); resolve emits payload before Plan body. Entry gate also reads discovery freeze + handoff. `--intake` loads `refs/planning/intake.md` + [intake-absorb.md](refs/intake-absorb.md). Solid-subset Plan body on draft Discover allowed when cited subset is load-bearing-stable — freeze mint still needs frozen parents ([input-resolution.md](refs/input-resolution.md)).

### Clarify

AskQuestion on a product decision that is due now and hard to reverse, entry-gate fail, vague posture/`domain_context`, binding panel `hold`, smell-fail AC, missing freeze fields, optimize alternative pick, or **risk-accept** — do not invent. At most three questions per round (`questions_per_cycle` can lower it).

### Output

PRD with sized features, KPIs, WWAS AC and selection status; `metrics.yaml`; `journeys.md` when the product has a UI; constitution; `docs/rr/decisions.yaml` with the assumed defaults and open How questions; slice freeze kernel when requested; research/challenge reports (standard/deep only); optimize apply after confirm; cascade prose only after humanize.

### Close

Session-state + status stamps written. **Next Up** per `refs/planning/progress.md`: after `--intake` it depends on where the idea went: nothing to build yet when it waits for the next slice or stays in the docs, **rr-planner** when the slice was frozen again, otherwise **rr-builder** `--feature` or `--adhoc`; offer slice freeze only after standard challenge clear (or risk-accept) + auto-reflection / red-flag / Discover-reopen check ([cascade.md](refs/cascade.md), [execute-handoff.md](refs/execute-handoff.md)); after hard budget → `--optimize`; after freeze → `rr-planner` (How); after compose → research/challenge or goal-likelihood gap work — **not** freeze-by-default after smell-clean. Do not incentivize skip.

## Technique index

| Technique | Ref |
|-----------|-----|
| Cascade / Plan gates | [refs/cascade.md](refs/cascade.md) |
| Context budget / optimize | [refs/context-budget.md](refs/context-budget.md) |
| Project posture | [refs/project-posture.md](refs/project-posture.md) |
| Goal anchor / clarify | [refs/goal-anchor.md](refs/goal-anchor.md) |
| Note sessions | [refs/note-sessions.md](refs/note-sessions.md) |
| Expert panel / Gate 7 | [refs/expert-panel.md](refs/expert-panel.md) |
| Domain routing | [refs/domain-routing.md](refs/domain-routing.md) |
| Blind spots | [refs/blind-spots.md](refs/blind-spots.md) |
| Which questions belong here | [refs/altitude-router.md](refs/altitude-router.md) |
| Interview rounds, Coach / Fast | [refs/plan-interview.md](refs/plan-interview.md) |
| When to ask, and the decision backlog | `refs/planning/decision-horizons.md` |
| KPIs, events and rollout guardrails | `refs/planning/measurement.md` |
| User journeys and primary tasks | `skills/s-ux/SKILL.md` (`--journeys`) |
| Nature expectation method | [refs/nature-expectation-packs.md](refs/nature-expectation-packs.md) |
| RICE / RIC / on-demand lenses | [refs/prioritization-lens.md](refs/prioritization-lens.md) |
| Scope boundaries, cost risks, Effort assumptions | [refs/system-design.md](refs/system-design.md) |
| Decision-lite / supersede | [refs/decision-lite.md](refs/decision-lite.md) |
| Constitution (standing law) | [refs/doc-standards/constitution.md](refs/doc-standards/constitution.md) |
| Architecture (tech ADRs) | [refs/doc-standards/architecture.md](refs/doc-standards/architecture.md) |
| Feature deltas | [refs/doc-standards/feature-delta.md](refs/doc-standards/feature-delta.md) |
| WWAS + smell gate | [refs/req-smell.md](refs/req-smell.md) |
| Intake pipeline (shared) | `refs/planning/intake.md` + [refs/intake-absorb.md](refs/intake-absorb.md) |
| Slice freeze kernel | [refs/execute-handoff.md](refs/execute-handoff.md) |
| Technical challenge | [refs/challenge-method.md](refs/challenge-method.md) |
| Research method | [refs/research-method.md](refs/research-method.md) |
| Pre-save proactivity | [refs/proactivity.md](refs/proactivity.md) |

## Constraints

- **Invoke:** Manual `@rr-requirements` / slash — `disable-model-invocation: true`; outcome-first description
- **Gates:** Entry gate (frozen BRD + handoff); humanize before cascade `.md` persist; smell-fail, a size without assumptions, an open product decision that is due, or a hollow slice blocks freeze; hard context budget blocks full-load (`CONTEXT_BUDGET_EXCEEDED`)
- **Paths:** Plugin-root relative only — no `..` in skill/ref markdown
- **Dual-runtime:** Hooks + scripts ship for Cursor and Claude; document any parity gap
- **Eval-first:** Fix FAIL audit ids only; preserve Plan outcome (no redesign)

## Design notes

- **Goal-likelihood vs ceremony** — Freeze when marginal Plan work stops moving builder→OMTM odds; smell-clean / section coverage alone never unlocks freeze-suggest
- **Constitution-primary vs fat PRD** — Always-load INDEX + on-demand deltas/ADRs; refuse corpus dump under hard context budget
- **Suggest-not-auto-rewrite** — `--optimize` and hard-budget paths propose alternatives → AskQuestion → apply; never silent path rewrite

## Notes

- Selectors and depth: [refs/input-resolution.md](refs/input-resolution.md)
- **Version law (Shared):** `refs/planning/baselines.md` — flow skills only; no skill-local version stubs. Non-loaders: humanize, git helpers, rr-test. Index: `refs/planning/README.md`
- Shared ledger / items / setup: plugin `refs/planning/` (link there directly — no skill stubs)
- Technique refs above are skill-local under `skills/rr-requirements/refs/`
- `docs/agent.plan.md` is tripwire only — refuse non-patch; route here or `rr-discovery`
- Lexicon: plugin `GLOSSARY.md` / `ACRONYMS.md` — context budget, DEC, ADR narrowed, spine = constitution
