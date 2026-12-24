# RRRaw (rrraw)

Flag-driven chain of four phases, **Why → What → How → Do**, that owns process and quality so humans own product judgment — plus specialists for test, review, CI and git that also work alone.

## Why

Meta-dev frameworks fail when humans become process owners: freeze-by-say-so with open quality debt, smell-clean mistaken for challenge, ceremony Next-Up that incentivizes skip, Plan-only self-challenge while Discover stays gate theater, and design questions asked before anyone needs the answer. RRRaw exists so skills own next step, quality layers, version impact, and challenge cadence — and so the builder→objective likelihood rises, not the wiki.

**Done when:** Across all four phases, the skill drives advance, freeze, challenge and checks; the user confirms product calls, decisions that are due, and explicit risk acceptance; what could not be checked is named, never passed; artifacts stay instruments of revenue and cheap change.

## What

| Phase | Skill | Hands over |
|-------|-------|------------|
| Why | **rr-discovery** (ES→MRD→BRD) | Frozen `business-case.yaml` |
| What | **rr-requirements** (PRD, constitution, slice) | Frozen `slice.yaml` |
| How | **rr-planner** (stack fit, UI structure, foundation, tasks) | Checked tasks |
| Do | **rr-builder** (build, check, ship) | Delivered slice; feedback goes back to How |

Refs call the What phase "Plan" and the Why phase "Discover". Side path: the `s-*` specialists, which never touch planning versions. Shared runtime law lives under `refs/planning/` (baselines, challenge layers, decision horizons, measurement, output formats, progress).

**Out of scope:** Company process replacement; stuffing Spec into the plugin overview README; challenge layers for the specialists.

## When

### Use when

- Proving a bet before requirements, then freezing, planning and building a slice from the frozen case
- Planning or building a single task, also in a project without `docs/rr/`
- Needing mechanical freeze/pins plus layered scrutiny without human process memory
- Running one specialist alone: tests, review, UX, CI, local git

### Avoid when

- Ambient “review the repo” with no phase or specialist in mind
- Expecting the human to remember freeze gates, challenge cadence, or version fan-out
- Treating plugin `README.md` as Spec (that file is overview/install only)

## Philosophy

- **Proactive deduction over interrogation** — infer and propose; ceremony questions are failure
- **Automation over ceremony** — freeze, pins, impact fan-out are skill-owned
- **Goal over artifact ceremony** — docs/code serve revenue and cheap change; section coverage is not done
- **Layered scrutiny** — auto-reflection → smells → `--challenge` (standard) → `--challenge deep`; smell-clean ≠ challenged
- **Backward-chain** — when the current level cannot support the real goal given parents, challenge **upstream** (Discover: MRD↔ES, BRD↔MRD; Plan: Plan→Discover reopen) — do not bury as HOLD
- **Decide late, on record** — ask a person only what is due at this horizon and expensive to reverse; every other decision runs on a recorded default
- **Structure before look** — UI flows, screens and states are planned before they are built; token values wait for one task before go-live
- **Not checked is not passed** — a check that could not run is reported as a gap that a person closes or accepts

## UX

Canonical **User is not process-owner** contract for the plugin. Skill READMEs link here; they keep invoke chrome local.

### Invoke

Skills via flags or clear NL. No slash-command process. Bare invoke never silent-rediscovers or silent-composes past entry gates. Bare rr-builder never builds past the plan gate.

### Intake

Status-first (summary `docs/rr/status.yaml` → area `_state/status.yaml` + session-state). Skill classifies action and emits payload before body work.

### Clarify

AskQuestion for product judgment, decisions due now, binding holds, entry-gate fail, and **risk acceptance** — not for “which ceremony step next.” Cap `questions_per_cycle`. Assumption auto-close: one plausible alternative → skill may close with recorded reasoning; two+ peers → ask. That rule is for assumptions and challenge findings; design decisions follow the horizon rule.

### Output

Cascade/standing docs, briefs, tasks and check reports + machine handoffs; challenge reports only for standard/deep layers; auto-reflection is one-line / session — no fourth report format. Smells stay inline / gate tables.

### Close

Skill owns **Next Up**. Do not incentivize skip (“just move on” as freeze escape). Advance-without-finishing is allowed when the skill judges a **solid subset** load-bearing-stable — skill auto-marks downstream impact on upstream change. **Freeze mint** still requires frozen parents (`PARENT_UNFROZEN`). Skill may **auto-suggest freeze** only after **standard** challenge is clear for load-bearing stems **or** explicit **risk-accept** (AskQuestion → `dirty-accepted` stamp). Quality veto: refuse freeze-by-user-say-so over open quality debt.

## Constraints

Facts that regenerate shared law + skill Specs:

- Challenge layers SoT: `refs/planning/challenge-layers.md` (auto-reflection / smells / standard / deep)
- Version + freeze mint SoT: `refs/planning/baselines.md` — mint independent of attestation for CI; skill auto-suggest freeze requires standard-clear or risk-accept
- Work advance on draft upstream allowed for cited solid subset; full parent freeze required to **mint** frozen child
- Attestation map: standard → `clean-shallow`; deep → `clean-deep`; risk-accept → `dirty-accepted` (validator may still see legacy `clean` — docs own the mode map)
- Process-ownership UX SoT = this file’s **UX**; do not restate essay in plugin README or skill READMEs
- When to ask, and the decision backlog SoT: `refs/planning/decision-horizons.md`
- File layout SoT: `refs/planning/output-formats.md`; directories are named by artifact, not by skill
- Plan gate SoT: `skills/rr-builder/refs/slice-pipeline.md` — rr-builder cuts and details no tasks, and a slice run builds only on tasks cut from the slice as it is now
- What a run may retry by itself SoT: `skills/rr-builder/refs/run-ledger.md`
- `s-tester` and `s-test-endless` are side paths — out of challenge-layer scope unless later smell reuse
- Runtime gaps are named in `README.md` § Runtime differences, never hidden

## Notes

- Install / quick start / skills table: [README.md](README.md)
- Interactive UX entry (orient / situate / suggest / confirm-handoff): `skills/rr-main/` — not Spec; this file stays spine-focused
- Per-skill Spec: `skills/rr-discovery/README.md`, `skills/rr-requirements/README.md`, `skills/rr-planner/README.md`, `skills/rr-builder/README.md`, `skills/rr-main/README.md`
- Runtime: `refs/planning/` + skill `refs/`
