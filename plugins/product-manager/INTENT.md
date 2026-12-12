# Product Manager (product-manager)

A **Discover → Plan** freeze chain for the product manager. It covers why, what, for whom, and how we'll know it worked, and stops where engineering starts.

## Why

PM tooling that drifts into stack choices, architecture, and cost estimates produces documents nobody trusts. The PM guesses at engineering's job, and engineering re-litigates product calls hidden in technical prose. This plugin holds the PM to the risks the PM owns, **value and viability**. UX owns usability; the PM states the UX shape (flows, states, patterns), not visual specs. Engineering owns feasibility and the how.

**Done when:** a frozen business case and a frozen product slice brief exist. Every selected item carries an Effort figure that engineering sourced, and no artifact contains a technology decision.

## What

- **pm-discovery** (ES → MRD → BRD → `business-case.yaml`)
- then **pm-planner** (PRD+, product constitution, feature briefs, product slice brief)
- then engineering, with whatever toolchain it uses

Shared runtime rules live under `refs/planning/`: baselines, challenge layers, progress, output formats. Docs live under `docs/pm/`.

**Out of scope:** code, stack, architecture, tech ADRs, mechanism, data model, integration design, infrastructure, SRE, git/CI, tasks/tickets, and cost estimation. When a technical concern comes up, it is parked as a question for engineering in `docs/pm/eng-handoff.md`, never answered.

## When

### Use when

- Proving a product bet (problem, market, viability, beachhead, GTM) before committing a plan
- Turning a frozen business case into a ranked, testable PRD and a slice engineering can pick up
- Picking up brownfield product knowledge: from product evidence (`--from-product`), or from an engineer's rrraw extraction (`--import`)

### Avoid when

- You need code, architecture, or task breakdown. That is engineering's toolchain.
- You want the PM to size work. Effort comes from engineering, through `skills/pm-planner/refs/effort-request.md`.
- Treating the plugin README as the spec. This file is the spec.

## Philosophy

- **Role discipline over completeness.** The plugin would rather leave a well-phrased question for engineering than produce a plausible-looking tech decision.
- **Proactive deduction over interrogation.** The skill infers and proposes; the PM confirms product calls. Ceremony questions count as failure.
- **Automation over ceremony.** Freeze, pins, and impact fan-out are skill-owned.
- **Goal over artifact.** Documents serve revenue and cheap change; covering every section is not the goal.
- **Layered scrutiny.** Auto-reflection → smells → `--challenge` → `--challenge deep`. Smell-clean does not mean challenged.
- **Honest ranking.** R×I×C ranks until engineering supplies Effort. A slice cannot freeze on unsourced Effort.

## UX

This is the canonical **user is not process-owner** contract. The skill READMEs link here.

### Invoke

Skills take flags or clear natural language. A bare invoke never silently re-runs discovery or composes past an entry gate.

### Intake

Status first: `docs/pm/pm-status.yaml`, then the phase `status.yaml`, then session state. The skill classifies the action and emits a payload before doing any body work.

### Clarify

AskQuestion is for product judgment, binding holds, entry-gate failures, and risk acceptance. It is never used for "which ceremony step comes next", and never for technical choices. Technical choices go to the engineering handoff. When AskQuestion is unavailable, the same options appear as a numbered text list and the skill waits for the answer.

### Output

Cascade and standing docs plus machine handoffs (`business-case.yaml`, `slice-brief.yaml`). Challenge reports are written only for the standard and deep layers.

### Close

The skill owns **Next Up**. It can suggest freeze only once the standard challenge is clear or a risk has been explicitly accepted. It refuses freeze over open quality debt or unsourced Effort.

## Constraints

- Challenge layers: `refs/planning/challenge-layers.md`
- Version and freeze rules: `refs/planning/baselines.md`. These cover the track, docs patch, per-doc rev and pins only. There is no product patch and no ship ceremony.
- Effort: engineering-sourced (`eng:<who>/<YYYY-MM-DD>` in `slice-brief.yaml` `effort_sources`). The validator enforces this with `EFFORT_UNSOURCED`.
- Freezing a child requires frozen parents (`PARENT_UNFROZEN`). Work can advance on a cited solid subset.
- The humanizer plugin's `humanizer:humanizer` skill is required for persisting cascade prose. Claude Code installs it as a declared dependency; Cursor users install it by hand.

## Notes

- Install and quick start: [README.md](README.md)
- Provenance from rrraw: [EXTRACTION.md](EXTRACTION.md)
- Per-skill specs: `skills/pm-discovery/README.md`, `skills/pm-planner/README.md`
