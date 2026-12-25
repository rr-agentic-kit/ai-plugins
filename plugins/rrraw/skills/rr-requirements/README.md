# rr-requirements

The **What** phase: from a frozen `business-case.yaml` to a scoped, sized and frozen slice. The refs of this skill call the phase Plan. This page is for people; at runtime the skill reads [SKILL.md](SKILL.md) and [refs/](refs/).

## Why

Discover proves the bet. This skill then settles what to build: which features, for whom, how well, and what stays out. It proposes options and defaults, so you pick answers instead of sitting through a long interview.

It leaves the stack, the mechanism and the shape of the UI to the How phase. When such a question comes up, it is written to `docs/rr/decisions.yaml` with a proposed default and the point by which someone has to decide. A question about a database index never interrupts a PRD session.

The work succeeds when it raises the odds that the builder reaches the frozen business objective. A frozen slice is a step on that path. Freeze when more planning would no longer change those odds and no red flag or reopened Discover question is left. Complete sections and clean wording alone are not a reason to freeze.

The skill refuses to start without a frozen BRD, to cut requirements from the table to match a slice, to freeze vague acceptance criteria, to run sprint ceremony, and to load oversized plan docs in full.

## What

Owns the PRD, the user journeys (`journeys.md`, written with `s-ux`), feature sizing, KPIs (PRD Measurement section and `metrics.yaml`), acceptance criteria (WWAS), selection, slice freeze (`docs/rr/slices/{slice_id}/slice.yaml`), and research and challenge on those documents. It also keeps the standing **constitution** (product non-negotiables and existing law) and writes a feature delta when a feature-level decision is already settled. Discover (ES→MRD→BRD + business-case) is `rr-discovery`. A cascade `.md` is saved only after `skills/rr-discovery/refs/compose-prose.md` has run it through `humanizer:humanizer`.

**Context budget:** `scripts/context_budget.sh` counts the tokens of the docs in `requirements/` and `solution/` with tiktoken: soft from 5k, hard from 8k. The skill checks after the `standing` phase and before research or challenge. On hard it reports `CONTEXT_BUDGET_EXCEEDED` and loads only the parts in scope. It never rewrites a document by itself. Plugin hooks give the same warning, by name and size only:

| Runtime | The hook checks |
|---------|-----------------|
| Claude Code (`hooks/hooks.json`), Cursor (`hooks/cursor.json`) | After an edit of one of these docs, and when a prompt mentions `rr-requirements` or `rr-planner`. Cursor may ignore the note after an edit |
| Antigravity (`hooks.json`) | Only when a prompt mentions one of the two skills |
| Codex | The plugin declares no hook for Codex, and what Codex does with the one for Claude Code is not tested. The check inside the skill runs in any case |

Thresholds and rules: [refs/context-budget.md](refs/context-budget.md).

**No traditional sprints:** no capacity and no velocity. Work is ordered by **slice, phase and selected requirements**. Bundling frozen slices into a release or version may be added later; this skill does not invent it.

**Out of scope:** choosing stack, architecture, mechanism or UX-shape and preparing tasks (How phase: **rr-planner**); coding, ship checks or ticket writing (**rr-builder**).

## Actions

| id | outcome | pick when |
|----|---------|-----------|
| `setup` | The `docs/` framework is created or repaired | Shared setup |
| `prd` | The PRD and the standing docs are written | Entry gate passed |
| `change` | One section of the PRD, a delta or the AC is changed | `--change` + section + target |
| `intake` | The idea is in the docs, checked against the rest and selected or parked. No task and no code | `--intake` / idea / coverage / “build X” when the requirement is not in the docs yet |
| `measure` | Add or repair the KPIs of an existing PRD: Measurement section and `metrics.yaml` | `--measure`; a PRD without Measurement, or metric names that changed in Discover |
| `freeze-slice` | `slice.yaml` is written and the slice is frozen | Requirements are selected, and the standard challenge is clear or its risk accepted (passing the smell checks is not enough). Every selected feature has a size with assumptions, and a KPI or a reason for having none |
| `research` | Findings with sources on existing docs; only the parts in scope are loaded | After the docs are written |
| `challenge` | Technical pre-mortem and red-team (**standard**; add `deep` for exhaustive), with a short summary | You want the documents of this phase attacked before you freeze |
| `optimize` | Alternatives for docs over the soft or hard limit: rewrite, split or move | `--optimize`, or a request about the context budget |

`--resume` is a **selector**: it continues from the last checkpoint and is no action of its own ([input-resolution.md](refs/input-resolution.md)).

## When

### Use when

- A frozen BRD and `business-case.yaml` exist, and you need to say what to build (`--prd`, `--change`, `--intake`, `--freeze-slice`)
- An idea, a requirement or “build X” has to get into the docs before it becomes a task (`--intake`). To end with a planned task instead, use `rr-planner --intake`
- The PRD exists, but it does not say how you will know that a feature worked (`--measure`)
- You want the documents of this phase researched or challenged (`--research`, `--challenge`)
- They have reached the soft or hard token limit (`--optimize`), or a hook says so
- You want the shared `--setup`, or to continue a paused session (`--resume`). `--setup` does **not** install planning checks in the CI of your repo

### Avoid when

- Problem, market, viability, ideation, beachhead → `rr-discovery`
- Discover is not frozen or its handoff is missing (entry gate)
- You want sprint planning or velocity
- You want a release or version plan
- You ask which stack, library or UI pattern to use → `rr-planner`
- You want a task planned or code written → `rr-planner` and `rr-builder`, after the requirement is in the docs
- You expect oversized docs to be rewritten without being asked
- You expect the Actions of your repo to validate planning docs. Only the plugin does that, when it runs

## Philosophy

- **Better odds, not more ceremony.** The phase succeeds when it raises the odds that the builder reaches the Discover objective. Freeze is a gate for the moment when more planning no longer moves those odds. It is not the goal.
- **Layered scrutiny.** Auto-reflection comes first, then smells, `--challenge` (standard) and `--challenge deep` (`refs/planning/challenge-layers.md`). Passing the smell checks does not count as challenged.
- **Ask at the right level.** A round holds at most three decisions, each with options and a recommendation. The rest are defaults you can change at any time.
- **Honest sizes.** Features are sized `S`, `M`, `L` or `XL`, and each size says what it assumes. No design is needed first; a wrong assumption means a new size.
- **Measure what you would act on.** Each feature names the business metric it should move, with a target and, when it helps, the value at which you would stop. When no value would change what you do, a one-line reason replaces the KPI.
- **Light handoff.** The frozen slice says what to achieve, what binds it, which horizon it serves and which metrics it moves. Undecided How questions travel with it in the backlog.
- **Context budget.** Only the constitution is always loaded. `architecture.md` holds tech ADRs and nothing else. `--optimize` suggests, asks, and then applies what you picked.
- **Full scope, thin selection.** A `_status_:` never deletes a row from the requirement table. The entry gate is a frozen BRD with a valid `business-case.yaml`.
- **Nature reflection.** The skill works out what a product of this kind owes its users and proposes that as defaults. It does not wait for the founder to list everything, and it does not paste in a universal checklist.

## UX

The skill owns the process, not the user: plugin `INTENT.md` UX. What follows is specific to this skill.

### Invoke

Flags (`--setup` / `--prd` / `--change` / `--intake` / `--measure` / `--freeze-slice` / `--research` / `--challenge` / `--challenge deep` / `--optimize` / …) or a clear request in words. Without either it never starts writing before the entry gate has passed.

### Intake

It looks at the status first: the summary, then the `status.yaml` of the area and the session state, read **through** `scripts/session_state.sh view`. The entry gate also reads the freeze and handoff of `business/`. `--intake` loads `refs/planning/intake.md` and [intake-absorb.md](refs/intake-absorb.md).

Work can start on a draft Discover when the facts it cites are stable enough to build on (the solid subset). A freeze still needs frozen parents ([input-resolution.md](refs/input-resolution.md)).

### Clarify

It asks, and does not invent, in these cases: a product decision that is due now and hard to reverse, a failed entry gate, a vague posture or `domain_context`, a binding panel `hold`, AC that fail the smell check, missing freeze fields, a choice between `--optimize` alternatives, or a **risk-accept**. A round has at most three questions (`questions_per_cycle` can lower it).

### Output

- PRD with sized features, KPIs, WWAS AC and selection status, and `metrics.yaml`
- `journeys.md` when the product has a UI
- The constitution, and `docs/rr/decisions.yaml` with the assumed defaults and open How questions
- `slice.yaml` when you freeze a slice
- Research reports, and challenge reports for the standard and deep layers

Cascade prose is saved only after the humanizer pass, and `--optimize` changes only after you confirm.

### Close

Session state and status are saved. The skill then offers one **Next Up** per `refs/planning/progress.md`:

| After | Next Up |
|-------|---------|
| `--intake` | It depends on where the idea went: nothing to build yet, a slice freeze, **rr-planner** when the slice has no tasks or they have to be compared again, or **rr-builder** `--feature` / `--adhoc` for one task ([intake-absorb.md](refs/intake-absorb.md) § Next Up) |
| Writing the docs | Research, challenge, or whatever raises the odds most. Passing the smell checks alone never leads to a freeze offer |
| Challenge clear or risk accepted, with auto-reflection, red flags and Discover reopen checked | Slice freeze ([cascade.md](refs/cascade.md), [execute-handoff.md](refs/execute-handoff.md)) |
| A hard context budget | `--optimize` |
| Slice freeze | `rr-planner` (How) |

It does not offer skipping a step as the easy way.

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

- **Invoke:** Manual `@rr-requirements` / slash (`disable-model-invocation: true`)
- **Gates:** The entry gate needs a frozen BRD and the handoff. A cascade `.md` goes through the humanizer before it is saved. A freeze is blocked by AC that fail the smell check, a size without assumptions, an open product decision that is due, or a hollow slice. A hard context budget blocks loading documents in full (`CONTEXT_BUDGET_EXCEEDED`)
- **Paths:** Relative to the plugin root, without `..`, in skill and ref markdown
- **Runtimes:** The scripts are the same everywhere; the hooks differ as in the table under **What**
- **Maintenance:** Fix only audit ids that FAIL, and keep the outcome of the skill as it is

## Design notes

- **Odds before ceremony.** Freeze when more planning no longer moves the odds of reaching the OMTM. Clean smells or complete sections alone never unlock the offer to freeze
- **Constitution before a fat PRD.** The INDEX is always loaded, deltas and ADRs on demand. Under a hard context budget the skill refuses to load everything
- **Suggest, never rewrite silently.** `--optimize` and a hard budget lead to alternatives, a question, and then the change

## Notes

- Selectors and depth: [refs/input-resolution.md](refs/input-resolution.md)
- **Version law:** `refs/planning/baselines.md`, loaded by `rr-discovery` and `rr-requirements`; there are no copies of it in a skill. Index: `refs/planning/README.md`
- Shared ledger, items and setup are in the plugin's `refs/planning/`
- Technique refs above are in `skills/rr-requirements/refs/`
- `docs/rr/agent.plan.md` only guards the version fields. It refuses anything but a patch and points here or to `rr-discovery`
- Lexicon: plugin `GLOSSARY.md` / `ACRONYMS.md` (context budget, DEC, ADR for tech only, spine = constitution)
