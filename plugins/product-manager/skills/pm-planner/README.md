# pm-planner

Flag-driven **product Plan**: honest RICE + a product slice brief from a frozen `business-case.yaml`. Human index only — runtime is [SKILL.md](SKILL.md) + [refs/](refs/).

## Why

Specify what to build after Discover proved the bet — through a **product + UX lens** — so priorities are trustworthy and engineering receives a clear, bounded slice brief. Effort comes from engineering, never from PM guesses. Refuse PM-estimated Effort, Effort without engineering provenance, requirement-table shrink-to-ship, smell-fail AC, sprint ceremony, and silent PRD inventiveness when BRD is not frozen. **Success** = raises the odds the slice reaches the frozen Discover objective / OMTM — sourced Effort + a complete slice brief are necessary preconditions, not the finish line. Freeze only when further Plan work stops moving that likelihood and no open standing red flag / Discover-reopen blocks it — **not** product-doc section coverage or smell-clean ceremony.

## What

Owns Plan Q&A, PRD compose/change, standing product **constitution** (always-load INDEX: product principles, global UX baseline, product non-goals), per-feature **feature briefs** (product/UX Decision, UX-shape, Consequences, Rejections), WWAS AC, selection status, **Effort requests** to engineering, slice brief freeze (`slice-brief.md` + `slice-brief.yaml`), research, and product challenge (pre-mortem + red-team). Discover (ES→MRD→BRD + business-case) is `pm-discovery`. Cascade `.md` persists only after `skills/pm-discovery/refs/compose-prose.md` → `humanizer:humanizer`.

**Explicitly no traditional sprints** (no capacity/velocity theater). Sequencing language: **slice / phase / selected requirements**. Release/version bundling of frozen slices is a later Plan add-on — not this skill’s inventiveness.

**Out of scope:** feasibility, sizing, system design, implementation, and ticket writing — Engineering handoff (out of PM scope). Tech questions that surface during Plan park in `docs/pm/eng-handoff.md`, phrased as questions or constraints for engineering.

## Actions

| id | outcome | pick when |
|----|---------|-----------|
| `setup` | docs/ framework bootstrap | Shared setup |
| `prd` | Compose PRD + standing Plan path | Entry gate passed |
| `change` | Patch PRD / feature brief / AC section | `--change` + section + target |
| `intake` | Situate + docs absorb + cohesion/challenge + select | `--intake` / idea / coverage / “build X” needing Plan |
| `freeze-slice` | Mint product slice brief + stamp slice | Selected requirements + standard challenge clear or risk-accept (smell-clean alone insufficient) + engineering-sourced Effort on every selected item |
| `research` | Cited findings on existing docs (scoped load) | Post-compose |
| `challenge` | Product pre-mortem + red-team (**standard**; add `deep` for exhaustive) | Prefer Plan targets; compact parent summary |

`--resume` is a **selector** (continue Plan checkpoint), not a primary action — [input-resolution.md](refs/input-resolution.md).

## When

### Use when

- Frozen BRD + `business-case.yaml` exist and you need Plan (`--prd`, `--change`, `--intake`, `--freeze-slice`)
- Absorb an ad-hoc idea / requirement / “build X” into docs+selection (`--intake`)
- Research or challenge **Plan** docs (`--research`, `--challenge`) with scoped load
- Shared `--setup` or continue a paused Plan session (`--resume` selector) — `--setup` does **not** install host planning CI

### Avoid when

- Problem, market, viability, ideation, beachhead → `pm-discovery`
- Starting Plan without freeze + handoff (entry gate)
- Asking for sprint planning / velocity as Plan process
- Asking this skill to invent a release/version plan this pass
- Asking this skill to size work, pick technology, or design the system — Engineering handoff (out of PM scope)
- Expecting the host repo’s Actions to validate planning docs — plugin-runtime only

## Philosophy

- **Goal-likelihood over ceremony** — Plan succeeds when it raises slice→Discover-objective odds; freeze is a gate when marginal Plan work stops moving that likelihood — not the north-star
- **Layered scrutiny** — Auto-reflection → smells → `--challenge` (standard) → `--challenge deep` (`refs/planning/challenge-layers.md`); smell-clean ≠ challenged
- **Honest Effort = engineering-sourced** — PM never estimates cost. Features rank on R×I×C with “Effort pending (eng)” until engineering answers an [Effort request](refs/effort-request.md); `_effort_:` carries provenance `eng:<who>/<YYYY-MM-DD>`
- **Product slice brief** — Why / Capabilities / Constraints / Non-goals / Success signal + selected items + WWAS AC + Effort sources; constraints cite constitution and feature briefs, never mechanism
- **Full scope honesty + thin selection** — `_status_:` never deletes the requirement table; entry gate = frozen BRD + valid `business-case.yaml`
- **Nature reflection** — Reflect on product nature → derive expectations for this project → elicit; do not wait for a founder dump or dump a universal checklist

## UX

Process-ownership (user is not process-owner): `INTENT.md` UX. Skill-local chrome below.

### Invoke

Flags (`--setup` / `--prd` / `--change` / `--intake` / `--freeze-slice` / `--research` / `--challenge` / `--challenge deep` / …) or clear Plan NL; bare invoke never silent-composes without entry gate.

### Intake

Status-first (`pm-status` → phase `status.yaml` + session-state **via** `scripts/session_state.sh view`); resolve emits payload before Plan body. Entry gate also reads discovery freeze + handoff. `--intake` loads `refs/planning/intake.md` + [intake-absorb.md](refs/intake-absorb.md). Solid-subset Plan body on draft Discover allowed when cited subset is load-bearing-stable — freeze mint still needs frozen parents ([input-resolution.md](refs/input-resolution.md)).

### Clarify

AskQuestion on entry-gate fail, vague posture/`domain_context`, binding panel `hold`, smell-fail AC, missing freeze fields, or **risk-accept** — do not invent. Cap stays `questions_per_cycle`.

### Output

PRD + standing constitution / feature briefs + WWAS AC + selection status; Effort requests to engineering; product slice brief when requested; research/challenge reports (standard/deep only); cascade prose only after humanize.

### Close

Session-state + status stamps written. **Next Up** per `refs/planning/progress.md`: Effort pending → send the [Effort request](refs/effort-request.md) to engineering; offer slice freeze only after standard challenge clear (or risk-accept) + auto-reflection / red-flag / Discover-reopen check + every selected item Effort-sourced ([cascade.md](refs/cascade.md), [slice-brief.md](refs/slice-brief.md)); after freeze → hand the slice brief to engineering (any toolchain); after compose → research/challenge or goal-likelihood gap work — **not** freeze-by-default after smell-clean. Do not incentivize skip.

## Technique index

| Technique | Ref |
|-----------|-----|
| Cascade / Plan gates | [refs/cascade.md](refs/cascade.md) |
| Project posture | [refs/project-posture.md](refs/project-posture.md) |
| Goal anchor / clarify | [refs/goal-anchor.md](refs/goal-anchor.md) |
| Note sessions | [refs/note-sessions.md](refs/note-sessions.md) |
| Expert panel / Gate 7 | [refs/expert-panel.md](refs/expert-panel.md) |
| Domain routing | [refs/domain-routing.md](refs/domain-routing.md) |
| Blind spots | [refs/blind-spots.md](refs/blind-spots.md) |
| Coach / Fast interview | [refs/plan-interview.md](refs/plan-interview.md) |
| Nature expectation method | [refs/nature-expectation-packs.md](refs/nature-expectation-packs.md) |
| RICE / RIC / on-demand lenses | [refs/prioritization-lens.md](refs/prioritization-lens.md) |
| Effort request to engineering | [refs/effort-request.md](refs/effort-request.md) |
| Decision-lite / supersede | [refs/decision-lite.md](refs/decision-lite.md) |
| Constitution (product standing law) | [refs/doc-standards/constitution.md](refs/doc-standards/constitution.md) |
| Feature briefs | [refs/doc-standards/feature-brief.md](refs/doc-standards/feature-brief.md) |
| WWAS + smell gate | [refs/req-smell.md](refs/req-smell.md) |
| Intake pipeline (shared) | `refs/planning/intake.md` + [refs/intake-absorb.md](refs/intake-absorb.md) |
| Product slice brief | [refs/slice-brief.md](refs/slice-brief.md) |
| Product challenge | [refs/challenge-method.md](refs/challenge-method.md) |
| Research method | [refs/research-method.md](refs/research-method.md) |
| Pre-save proactivity | [refs/proactivity.md](refs/proactivity.md) |

## Constraints

- **Invoke:** Manual `@pm-planner` / slash — `disable-model-invocation: true`; outcome-first description
- **Gates:** Entry gate (frozen BRD + handoff); humanize before cascade `.md` persist; freeze requires engineering-sourced Effort on every selected item (`SLICE_REFUSED: effort_unsourced`); smell-fail / hollow slice brief blocks freeze
- **Paths:** Plugin-root relative only — no `..` in skill/ref markdown
- **Eval-first:** Fix FAIL audit ids only; preserve Plan outcome (no redesign)

## Design notes

- **Goal-likelihood vs ceremony** — Freeze when marginal Plan work stops moving slice→OMTM odds; smell-clean / section coverage alone never unlocks freeze-suggest
- **Constitution-primary vs fat PRD** — Always-load INDEX + on-demand feature briefs; one target doc per research/challenge, never a corpus dump
- **PM ≠ engineering** — PM states properties and UX-shape; engineering answers feasibility, size, and how

## Notes

- Selectors and depth: [refs/input-resolution.md](refs/input-resolution.md)
- **Version law (Shared):** `refs/planning/baselines.md` — flow skills only; no skill-local version stubs. Index: `refs/planning/README.md`
- Shared ledger / items / setup: plugin `refs/planning/` (link there directly — no skill stubs)
- Technique refs above are skill-local under `skills/pm-planner/refs/`
- `docs/agent.plan.md` is tripwire only — refuse non-patch; route here or `pm-discovery`
- Lexicon: plugin `GLOSSARY.md` / `ACRONYMS.md` — DEC, constitution, feature brief, slice brief
