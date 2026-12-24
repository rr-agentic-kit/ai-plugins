---
title: rrraw delivery redesign — phase skills, decision horizons, UX structure, business measurement
type: refactor
date: 2026-12-23
origin: Claude Code design session 2026-12-23 (rr-planner / s-prepare / rr-builder redesign against omniva-dev plan/preparation + build/implement baseline)
---

## Goal

Make rrraw own delivery from PRD to a working, usable, measurable product. The skill drives the user, asks only the decisions that matter at the current horizon, and picks from proposed options instead of long interviews. rr-* skills each orchestrate one phase (Why → What → How → Do) and delegate specifics to s-* specialists. Docs are named by artifact, not by the phase that writes them.

| Req | Requirement | Steps |
| --- | --- | --- |
| R1 | Rename `rr-planner` → `rr-requirements` (What); free the name `rr-planner` for the new How-phase skill | S1, S7 |
| R2 | Artifact-named `docs/rr/` layout (`business/`, `requirements/`, `solution/`, `slices/`, `tasks/`, `decisions.yaml`, `inbox/`, `_state/`) with an idempotent migration | S2 |
| R3 | Decision horizons: class (structural / parametric / evidence), due horizon, decider, approval, default, reversible; posture-based horizon sets (greenfield H0–H3, brownfield B0–B4); ask rule; codename rule; living `decisions.yaml` backlog | S3 |
| R4 | Requirements altitude: altitude router, propose-from-options, T-shirt Effort, no same-sitting tech interview, nature-expectation packs become defaults | S4 |
| R5 | Business measurement: PRD Measurement section, `metrics.yaml` tracking plan, `--measure`, chained to discovery `north_star` / `input_metrics` / `omtm` | S5 |
| R6 | `s-ux` specialist: design structure (not visual decisions), dogfood usability bar, modes `--journeys` / `--plan` / `--evaluate` / `--inventory`, detect + recommend optional external UI skills | S6 |
| R7 | New `rr-planner` (How): assess (stack fit, build-vs-buy), shape, foundation slice (token architecture, component kit, app shell, component workbench, `track()` seam), slice brief, decisions triage | S7 |
| R8 | `delivery_plan_check` validator for the delivery plan | S8 |
| R9 | `s-prepare`: vertical journey grain, foundation-first sequencing, task sections Experience / Emits / Stories / Guardrails | S7 |
| R10 | Move intake / feature-adhoc mint / prepare routing from `rr-builder` to `rr-planner`; add `--protect` and `--replan` | S9 |
| R11 | Slim `rr-builder` (Do): run ledger with stop classes, context pack budget, `ux-validate`, `--show`, `--to <horizon>`, `--ux` lane, `--no-ux-checkpoint` | S10 |
| R12 | Specialists: `s-review` ux lane + Emits check, `s-coder` refs (workbench, instrumentation, feature flags), `s-tester` emit/story tests, `s-ci` PR body UX + Metrics sections | S11 |
| R13 | Catalog, lexicon, README and four-runtime manifest parity | S1, S6, S7, S12 |

## Conventions

- Follow root `AGENTS.md` hard rules: plugins are self-contained under `plugins/`; plugin markdown paths are plugin-root relative (no `..`); tests live only in `tests/rrraw/`.
- Author skills, refs and READMEs to the context-eng-hero `recipe-context-engineer` bar: Purpose / When to use / When not to use / Procedure with Done-when, a Ref index, Delivery channels (AskQuestion with a text-mode fallback that never stalls), and progressive disclosure (one hop from SKILL.md).
- Skill naming stays: public phase skills `rr-*`, specialists `s-*` with `disable-model-invocation: true` (except `s-git`).
- Directories are named by artifact, never by the skill that writes it. Record the owner in frontmatter or `_state/status.yaml` (`owner:`).
- Use `git mv` for renames and moves so history follows the files.
- A new public skill must be listed in `.claude-plugin/plugin.json` and `.cursor-plugin/plugin.json`; regenerate Codex and Antigravity manifests with `uv run python scripts/codex_plugins.py` and `uv run python scripts/antigravity_plugins.py`.
- Every new or changed Python script under `plugins/rrraw/scripts/` gets tests in `tests/rrraw/unit/` or `tests/rrraw/integration/`.
- Human-facing prose (READMEs) passes `humanizer:humanizer`; agent instructions (SKILL.md, refs) do not.
- Optional external skills (`frontend-design`, `web-design-guidelines`, `ui-ux-pro-max`) are detected and recommended, never required; rrraw refs are the working fallback.
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Verify

- `just ruff`
- `just black --check`
- `just test`
- `just validate-versions`
- `just validate-plugins`

## Deferred to implementation

- Exact token thresholds for the task context pack (soft / hard); start from the existing `context_budget.sh` soft 5k / hard 8k per doc and tune for the assembled pack during dogfood.
- Default component kit and workbench per stack (for example shadcn/Radix + Storybook for React, Histoire for Vue/Svelte); `rr-planner --assess` proposes options, the user picks.
- How each runtime lists installed skills for external-skill detection (Claude Code skill list vs Cursor vs Codex); fall back to asking once and recording the answer.
- Whether `validate_planning.sh` or a new script hosts `delivery_plan_check`; decide by the existing CLI layout in `validate_planning_script/cli.py`.

## Follow-up (not run by implement-plan)

- Dogfood one greenfield and one brownfield project end to end with the new chain (`rr-requirements` → `rr-planner` → `rr-builder`), then run context-eng-hero `--learn` on each miss.
- Bump the plugin version with `uv run python scripts/bump_plugins_version.py rc` after the last step lands.

### S1: Rename rr-planner to rr-requirements
status: done

risk: high

#### Deliverable

The What-phase skill now lives at `plugins/rrraw/skills/rr-requirements/` with name `rr-requirements`, and no live reference to the old name `rr-planner` remains. Behavior is unchanged. Rename with `git mv plugins/rrraw/skills/rr-planner plugins/rrraw/skills/rr-requirements`, set frontmatter `name: rr-requirements` and the description slash form `/rr-requirements`, then update every reference: skill and ref markdown across `plugins/rrraw/` (about 55 files, including `rr-builder`, `s-prepare`, `rr-discovery`, `rr-main/refs/skill-catalog.md`, `rr-main/refs/role-map.md`, `refs/planning/*`, `agents/planning/*`), plugin `GLOSSARY.md` / `ACRONYMS.md` / `README.md` / `INTENT.md`, Python under `plugins/rrraw/scripts/` (`mint_compose_ids.py`, `validate_planning_script/`, `context_budget_script/`), `refs/planning/schemas/items.schema.json`, hook prompt matching in `plugins/rrraw/hooks/`, all four plugin manifests, root `README.md`, and tests under `tests/rrraw/`. The context-budget hook must match the prompt text `rr-requirements`. Leave `plugins/rrraw/skills/.ai/` learning logs untouched.

#### Files

- plugins/rrraw/skills/rr-requirements/
- plugins/rrraw/skills/rr-builder/
- plugins/rrraw/skills/rr-main/refs/skill-catalog.md
- plugins/rrraw/skills/rr-main/refs/role-map.md
- plugins/rrraw/refs/planning/
- plugins/rrraw/agents/planning/
- plugins/rrraw/scripts/
- plugins/rrraw/hooks/
- plugins/rrraw/.claude-plugin/plugin.json
- plugins/rrraw/.cursor-plugin/plugin.json
- plugins/rrraw/.codex-plugin/plugin.json
- plugins/rrraw/.antigravity-plugin/plugin.json
- tests/rrraw/

#### Done when

- The diff shows `skills/rr-planner/` moved to `skills/rr-requirements/`, and no file outside `.ai/` learning logs still names `rr-planner`.
- Every manifest lists `./skills/rr-requirements/`.
- All plan Verify commands pass.

#### Out of scope

- Creating the new `rr-planner` skill (S7).
- Any behavior or doc-layout change.

### S2: Artifact-named docs/rr layout and migration
status: done

depends: S1
risk: high

#### Deliverable

rrraw writes and reads the new project layout, and existing projects migrate idempotently:

```
docs/rr/
  status.yaml            # was rrr-status.yaml
  decisions.yaml         # living decision backlog (schema in S3)
  inbox/                 # future.md, tech.md, later.md
  {track}/
    business/            # was discovery/: executive-summary, mrd, brd, business-case.yaml
    requirements/        # was plan/: prd.md (+ metrics.yaml, journeys.md later)
    solution/            # constitution.md, architecture.md, deltas/ (moved from plan/)
    {area}/_state/       # status.yaml, session-state.json, items.json, *.notes.yaml,
                         # raw-history/, *.challenge.report.md, decision-ledger.yaml
  slices/{slice_id}/slice.yaml   # was {track}/plan/execute-slice.yaml
  tasks/                 # unchanged: registry.yaml + {slice_id}/
```

Update the layout SoT `plugins/rrraw/refs/planning/output-formats.md` (Layout tree, doc-type table, Tasks section), `baselines.md`, `setup.md`, `agent-config.md` and every skill ref that names an old path (`rr-requirements`, `rr-discovery`, `rr-builder`, `s-prepare`, `rr-main/refs/situate.md`). Update path constants and logic in `validate_planning_script/constants.py`, `workspace.py`, `setup.py`, `sync_status.py`, `validate.py`, `session_state_cli.py` and `context_budget_script/` (walk roots and hook path matching). Extend `validate_planning_script/layout_migrate.py` with a migration from the `{track}/{discovery|plan}/` layout to the new one. It must be idempotent (a second run reports `already migrated`), support a dry run that lists moves without writing, and leave `tasks/` in place. Expose it through the existing `validate_planning.sh` migrate entry point.

#### Files

- plugins/rrraw/refs/planning/output-formats.md
- plugins/rrraw/refs/planning/baselines.md
- plugins/rrraw/refs/planning/setup.md
- plugins/rrraw/scripts/validate_planning_script/
- plugins/rrraw/scripts/session_state_cli.py
- plugins/rrraw/scripts/context_budget_script/
- plugins/rrraw/skills/rr-requirements/refs/
- plugins/rrraw/skills/rr-discovery/refs/
- plugins/rrraw/skills/rr-builder/refs/
- tests/rrraw/integration/test_layout_migrate.py

#### Done when

- `output-formats.md` Layout shows the tree above, and no skill ref names `{track}/plan/` or `{track}/discovery/` as a write target.
- New tests in `tests/rrraw/integration/test_layout_migrate.py` cover: legacy → new move, idempotent re-run, dry run writes nothing, and `tasks/` untouched. They pass under `just test`.
- All plan Verify commands pass.

#### Out of scope

- The `decisions.yaml` schema and content (S3).
- `metrics.yaml`, `journeys.md` and `solution-brief.md` content (S5, S6, S7).

### S3: Decision horizons and decision backlog
status: done

depends: S2

#### Deliverable

A shared ref `plugins/rrraw/refs/planning/decision-horizons.md` and a living backlog `docs/rr/decisions.yaml` that every rr-* skill uses to decide what to ask and when. The ref defines:

- **Classes:** `structural` (shapes code organization: stack, library vs build, data boundaries, auth model, token/component architecture), `parametric` (a value behind a seam: token values, timeouts, retries, names, copy), `evidence` (needs real use: dogfood or canary metrics).
- **Horizon sets by posture** (posture comes from the existing s-prepare posture token): greenfield `H0 skeleton → H1 dogfood → H2 MVP → H3 go-live`; brownfield `B0 characterize → B1 dark → B2 canary → B3 GA → B4 cleanup`.
- **Decider and approval:** `agent` (parametric or reversible; approval `notify`), `user` (product-facing or irreversible structural; approval `confirm` via pick-from-options), `<role>` (tech lead, SRE, owning team, designer; the skill writes a short brief and blocks only dependent tasks), `evidence` (metric threshold plus a named owner).
- **Ask rule:** ask only when class is structural, `due` is at or before the current horizon, and a wrong default is expensive to reverse. Otherwise propose a default, record it, and list it under "assumed defaults (change anytime)".
- **Codename rule:** product names and public naming are parametric; work proceeds under a codename.
- **Pick-from-options delivery:** 2–3 options with a recommendation first, plus what each option implies.

Add a JSON schema `plugins/rrraw/refs/planning/schemas/decisions.schema.json` with fields `id`, `question`, `class`, `due`, `decider`, `approval`, `default`, `chosen`, `reversible`, `status` (`open` | `assumed` | `decided` | `superseded`), `track`, `owner_skill`, and an optional `rationale_ref` pointing into the existing `decision-ledger.yaml`. Add a check to `validate_planning_script` that validates `docs/rr/decisions.yaml` against the schema when the file exists. Link the ref from `refs/planning/README.md`, and keep `decision-ledger.md` as the evidence/rationale graph (state the boundary in both refs).

#### Files

- plugins/rrraw/refs/planning/decision-horizons.md
- plugins/rrraw/refs/planning/schemas/decisions.schema.json
- plugins/rrraw/refs/planning/decision-ledger.md
- plugins/rrraw/refs/planning/README.md
- plugins/rrraw/scripts/validate_planning_script/
- tests/rrraw/unit/test_decisions_schema.py

#### Done when

- The ref holds all classes, both horizon sets, the decider/approval table, the ask rule and the codename rule.
- `tests/rrraw/unit/test_decisions_schema.py` covers a valid file, a bad `class`, a bad `due` for the posture, and a missing `decider`, and passes under `just test`.
- All plan Verify commands pass.

#### Out of scope

- Wiring the ask rule into individual skills (S4, S7, S10).

### S4: Requirements altitude, propose-from-options, lighter freeze
status: done

depends: S3

#### Deliverable

`rr-requirements` asks only What-altitude questions and proposes options instead of running long interviews:

- New `skills/rr-requirements/refs/altitude-router.md`. Every candidate question is tagged with its owning layer (business / requirements / solution / build / live config) and a decision class (per `refs/planning/decision-horizons.md`). Questions that are not requirements-altitude go to `docs/rr/decisions.yaml` with a due horizon and are never asked here (example: a database index question in a PRD session goes to the backlog for the How phase, decider `agent`).
- `refs/cascade.md` and `refs/plan-interview.md`: drop the same-sitting tech interview ("dual-lens"). Effort becomes a T-shirt size (`S` / `M` / `L` / `XL`) with stated assumptions. Interview rounds become pick-from-options with at most 3 load-bearing decisions per round, plus a list of assumed defaults.
- `refs/system-design.md`: keep only the requirements-altitude parts (scope boundaries, cost-relevant risks). Mechanism, stack and UX-shape detail move to the How phase (note the hand-off to `rr-planner` `--assess` / `--shape`).
- `refs/nature-expectation-packs.md`: packs produce proposed defaults in `decisions.yaml` (class, due, decider) instead of questions.
- `refs/doc-standards/prd.md`, `feature-delta.md`, `decision-lite.md`: Effort without same-sitting Decision is allowed when it is a T-shirt size with assumptions. UX-shape is no longer required at this layer.
- `refs/execute-handoff.md` (`--freeze-slice`): the kernel adds `horizon`, `posture` and `metrics` pins and drops the mandatory Decision / Effort-driver / UX-shape gates. Freeze writes `docs/rr/slices/{slice_id}/slice.yaml`. Update `refs/planning/output-formats.md` kernel field table to match.
- `SKILL.md` and `README.md` reflect the What-phase purpose, list the changed refs, and Next Up points to `rr-planner` (How).

#### Files

- plugins/rrraw/skills/rr-requirements/SKILL.md
- plugins/rrraw/skills/rr-requirements/README.md
- plugins/rrraw/skills/rr-requirements/refs/altitude-router.md
- plugins/rrraw/skills/rr-requirements/refs/cascade.md
- plugins/rrraw/skills/rr-requirements/refs/plan-interview.md
- plugins/rrraw/skills/rr-requirements/refs/system-design.md
- plugins/rrraw/skills/rr-requirements/refs/nature-expectation-packs.md
- plugins/rrraw/skills/rr-requirements/refs/execute-handoff.md
- plugins/rrraw/skills/rr-requirements/refs/doc-standards/
- plugins/rrraw/refs/planning/output-formats.md

#### Done when

- The diff shows `altitude-router.md` added, and `cascade.md` / `plan-interview.md` no longer require a same-sitting system-design pass.
- The freeze fail table no longer refuses a slice for a missing UX-shape or Effort drivers, and the kernel table lists `horizon`, `posture` and `metrics`.
- `validate_planning_script` tests are updated for the kernel fields and pass.
- All plan Verify commands pass.

#### Out of scope

- PRD Measurement and `metrics.yaml` (S5).
- The How-phase skill itself (S7).

### S5: Business measurement in requirements
status: done

depends: S4

#### Deliverable

Business observability is part of requirements:

- New shared ref `plugins/rrraw/refs/planning/measurement.md` describes the chain. Discovery `business-case.yaml` (`north_star`, `input_metrics`, `omtm`) feeds the PRD **Measurement** section. That section, for each feature, names the metric it moves, the KPI formula, the segment, the target or kill threshold, and the horizon by which it must be measurable. Measurement then feeds `docs/rr/{track}/requirements/metrics.yaml`, which the How phase instruments. The ref states which layer owns which link, and covers brownfield guardrail business metrics as canary rollout gates.
- Schema `refs/planning/schemas/metrics.schema.json`: events with `name`, `trigger`, `properties`, `pii_class`, `feeds_kpi`, `due`; KPIs with `id`, `formula`, `metric_ref`, `segment`, `target`, `kill_threshold`, `due`.
- `skills/rr-requirements/refs/doc-standards/prd.md` gains a required Measurement section for features with a non-decorative metric link.
- New action `--measure` in `rr-requirements` (SKILL.md action table, `refs/input-resolution.md` flag parsing) adds or repairs Measurement and `metrics.yaml` on an existing PRD.
- `validate_planning_script` validates `metrics.yaml` against the schema and checks that each `metric_ref` resolves to a `business-case.yaml` metric.

#### Files

- plugins/rrraw/refs/planning/measurement.md
- plugins/rrraw/refs/planning/schemas/metrics.schema.json
- plugins/rrraw/skills/rr-requirements/SKILL.md
- plugins/rrraw/skills/rr-requirements/refs/input-resolution.md
- plugins/rrraw/skills/rr-requirements/refs/doc-standards/prd.md
- plugins/rrraw/scripts/validate_planning_script/
- tests/rrraw/unit/test_metrics_schema.py

#### Done when

- `--measure` appears in the rr-requirements action table and input resolution.
- `tests/rrraw/unit/test_metrics_schema.py` covers a valid file, an unresolved `metric_ref`, and an event without `feeds_kpi`, and passes under `just test`.
- All plan Verify commands pass.

#### Out of scope

- Instrumentation code, Emits task sections and emit checks (S7, S10, S11).

### S6: s-ux specialist skill
status: done

depends: S2

#### Deliverable

A new specialist skill at `plugins/rrraw/skills/s-ux/` that owns **design structure, not visual design decisions**. Its goal is a dogfood that is usable without redoing the UI/UX.

Modes:
- `--journeys`: requirements altitude; journeys and primary tasks.
- `--plan`: writes `docs/rr/{track}/solution/ux/structure.md` and per-slice `docs/rr/slices/{slice_id}/ux-flow.md`.
- `--evaluate`: dogfood usability bar, heuristics and automated checks.
- `--inventory`: brownfield; maps the existing design system and components and flags drift.

Refs:
- `structure-template.md`: journeys, IA and navigation, screen inventory and layout regions, component taxonomy (primitives → composites → patterns), state matrix (empty, loading, error, partial, permission, offline), interaction patterns, copy slots / i18n readiness, responsive strategy, Experience AC (walkthrough scripts).
- `dogfood-bar.md`: checklist that blocks dogfood. One clear primary action per screen; state matrix rendered; inline form validation; primary task completable without help; no unstyled raw elements; two breakpoints not broken; accessibility minimums.
- `heuristics-nielsen.md`, `wcag-floor.md`, `mobile.md`: adapted from the omniva-dev ux-skill content; written fresh in rrraw, no cross-plugin path.
- `interaction-patterns.md`: forms, focus, loading, confirm vs undo, feedback; rules distilled from the Vercel Web Interface Guidelines.
- `token-architecture.md`: three tiers (primitive → semantic → component), naming, no values; values are parametric and applied in one task before go-live.
- `workbench.md`: Storybook / Ladle / Histoire by stack; stories per component × state matrix; a11y addon feeds evaluate.
- `brownfield-inventory.md`.
- `external-skills.md`: detect `frontend-design`, `web-design-guidelines`, `ui-ux-pro-max`; use when present; when missing, one awareness note with what it adds and how to install; record the user's choice in project config so it is not asked again.

Script `scripts/contrast.py`: WCAG contrast ratio for hex pairs, JSON stdout, exit 2 on a bad color. Tests go in `tests/rrraw/unit/test_contrast.py`.

Wire `--journeys` into `rr-requirements` (`--prd` flow and `refs/doc-standards/prd.md` journeys pointer at `docs/rr/{track}/requirements/journeys.md`). Add `s-ux` to both hand-authored manifests and regenerate Codex and Antigravity manifests.

#### Files

- plugins/rrraw/skills/s-ux/SKILL.md
- plugins/rrraw/skills/s-ux/README.md
- plugins/rrraw/skills/s-ux/refs/
- plugins/rrraw/skills/s-ux/scripts/contrast.py
- plugins/rrraw/skills/rr-requirements/SKILL.md
- plugins/rrraw/skills/rr-requirements/refs/doc-standards/prd.md
- plugins/rrraw/.claude-plugin/plugin.json
- plugins/rrraw/.cursor-plugin/plugin.json
- plugins/rrraw/.codex-plugin/plugin.json
- plugins/rrraw/.antigravity-plugin/plugin.json
- tests/rrraw/unit/test_contrast.py

#### Done when

- `skills/s-ux/` exists with the four modes, all listed refs, and `disable-model-invocation: true`.
- No s-ux ref prescribes token values, colors or fonts.
- `test_contrast.py` covers a passing pair, a failing pair, `#rgb` shorthand, and exit 2 on a bad input, and passes under `just test`.
- All four manifests list `./skills/s-ux/`.
- All plan Verify commands pass.

#### Out of scope

- Calling `s-ux` from rr-planner and rr-builder (S7, S10).
- The s-review ux lane (S11).

### S7: New rr-planner (How phase) and s-prepare changes
status: done

depends: S5, S6
risk: high

#### Deliverable

A new public skill at `plugins/rrraw/skills/rr-planner/` (name `rr-planner`, How phase, the omniva "preparation" analog). It turns a requirements scope into a delivery plan. The default flow is assess → shape → prepare → check → Next Up `rr-builder`.

Actions:
- `--assess`: stack fit, build-vs-buy library scan (research agent), existing repo patterns, foundation needs. Writes `docs/rr/{track}/solution/solution-brief.md`. Asks only H0/B0 structural decisions from `decisions.yaml`, as pick-from-options.
- `--shape`: calls `s-ux --plan` (greenfield) or `--inventory` (brownfield). Specifies the **foundation slice**: three-tier tokens with neutral values, component kit, app shell, component workbench, `track()` analytics seam; brownfield adds a flag / kill-switch seam.
- `--prepare`: calls `s-prepare`.
- `--decisions`: lists decisions due now for the posture's horizon set; pick-from-options; records `decider`.

Refs: `assess.md`, `shape.md`, `foundation.md`, `decisions.md`, `slice-brief.md`, `input-resolution.md`.

`slice-brief.md` defines `docs/rr/slices/{slice_id}/brief.md`, the shared overview every task reads (target ≤ ~4k tokens): goal and why, scope and non-goals, condensed flow, architecture sketch, task map with dependencies, decisions taken, KPIs.

`s-prepare` changes:
- `refs/task-grain.md`: vertical journey grain for UI work; walking skeleton first.
- `refs/sequencing.md`: foundation slice before the first UI task; decision checkpoints placed at their horizon.
- `refs/task-template.md`: new body sections **Experience** (ux-flow anchors, states, copy), **Emits** (events from `metrics.yaml`), **Stories** (workbench stories per new or changed component × state), **Guardrails** (brownfield: flag, kill switch, alert, rollback). Tasks also cite `brief.md` in Read-first.
- `SKILL.md`: parent is now `rr-planner`.

Add rr-planner to both hand-authored manifests, regenerate the Codex and Antigravity manifests, and update `rr-main/refs/skill-catalog.md` and `role-map.md` with the four phases (Why / What / How / Do).

#### Files

- plugins/rrraw/skills/rr-planner/SKILL.md
- plugins/rrraw/skills/rr-planner/README.md
- plugins/rrraw/skills/rr-planner/refs/
- plugins/rrraw/skills/s-prepare/SKILL.md
- plugins/rrraw/skills/s-prepare/refs/task-grain.md
- plugins/rrraw/skills/s-prepare/refs/sequencing.md
- plugins/rrraw/skills/s-prepare/refs/task-template.md
- plugins/rrraw/skills/rr-main/refs/skill-catalog.md
- plugins/rrraw/skills/rr-main/refs/role-map.md
- plugins/rrraw/.claude-plugin/plugin.json
- plugins/rrraw/.cursor-plugin/plugin.json
- plugins/rrraw/.codex-plugin/plugin.json
- plugins/rrraw/.antigravity-plugin/plugin.json

#### Done when

- `skills/rr-planner/` exists with the actions and refs listed.
- The s-prepare task template has the four new sections.
- All four manifests list `./skills/rr-planner/` and `./skills/rr-requirements/`.
- rr-main catalog shows the four phases.
- All plan Verify commands pass.

#### Out of scope

- `delivery_plan_check` (S8).
- Moving intake / feature / adhoc out of rr-builder (S9).

### S8: delivery_plan_check validator
status: done

depends: S7

#### Deliverable

A deterministic checker for the delivery plan, invoked as `sh plugins/rrraw/scripts/validate_planning.sh --delivery-plan <slice_id>` (or a sibling script if the CLI layout makes that cleaner). It prints JSON `{ok, issues[{task, code, message}]}`. Issue codes:

- `dag_cycle`, `unknown_depends`
- `requirement_unmapped`: a kernel requirement id has no task
- `brief_missing`, `brief_over_budget`: measured with the existing context-budget tokenizer
- `ui_task_missing_experience`, `ui_task_missing_stories`
- `kpi_task_missing_emits`
- `decision_open_before_due`: a decision with `due` at or before the task's horizon is still `open`
- `guardrails_missing`: brownfield task at or above the risk tier
- `foundation_after_ui`: the foundation slice does not come before the first UI task

`rr-planner` SKILL.md runs it as its gate before Next Up (fix issues by code; max 2 cycles; then stop and list what remains).

#### Files

- plugins/rrraw/scripts/validate_planning_script/
- plugins/rrraw/scripts/validate_planning.sh
- plugins/rrraw/skills/rr-planner/SKILL.md
- tests/rrraw/unit/test_delivery_plan_check.py
- tests/rrraw/fixtures/

#### Done when

- `tests/rrraw/unit/test_delivery_plan_check.py` has one fixture per issue code plus one clean plan, and passes under `just test`.
- rr-planner SKILL.md names the gate and its fix loop.
- All plan Verify commands pass.

#### Out of scope

- Builder-side runtime checks (S10).

### S9: Move intake and minting from rr-builder to rr-planner
status: done

depends: S8

#### Deliverable

Planning work leaves rr-builder:

- `git mv plugins/rrraw/skills/rr-builder/refs/intake-absorb.md plugins/rrraw/skills/rr-planner/refs/intake-absorb.md`.
- Move the mint and detail parts of `rr-builder/refs/feature.md` and `adhoc.md` into `rr-planner/refs/mint.md`. rr-builder keeps thin `feature.md` / `adhoc.md` wrappers: they invoke rr-planner SKILL.md through a Task for mint and detail, then execute up to task-validate.
- Remove `--intake` and `--prepare` routing from `rr-builder/refs/routing.md`, `input-resolution.md`, `SKILL.md` and `README.md`. Add them to rr-planner.
- New `rr-planner` actions:
  - `--protect`: takes an incident or postmortem as input and produces guardrail tasks via the new `refs/guardrails.md` (flag, kill switch, alert, rollback plan, idempotency, backward compatibility; brownfield rollout B1–B4).
  - `--replan`: reads `docs/rr/slices/{slice_id}/show-{n}.md` feedback and re-plans the remaining tasks; documented in the new `refs/replan.md`.
- Update `refs/planning/intake.md` stage owners.

#### Files

- plugins/rrraw/skills/rr-planner/SKILL.md
- plugins/rrraw/skills/rr-planner/refs/intake-absorb.md
- plugins/rrraw/skills/rr-planner/refs/mint.md
- plugins/rrraw/skills/rr-planner/refs/guardrails.md
- plugins/rrraw/skills/rr-planner/refs/replan.md
- plugins/rrraw/skills/rr-builder/SKILL.md
- plugins/rrraw/skills/rr-builder/README.md
- plugins/rrraw/skills/rr-builder/refs/routing.md
- plugins/rrraw/skills/rr-builder/refs/input-resolution.md
- plugins/rrraw/skills/rr-builder/refs/feature.md
- plugins/rrraw/skills/rr-builder/refs/adhoc.md
- plugins/rrraw/refs/planning/intake.md

#### Done when

- The diff shows `intake-absorb.md` moved, rr-builder SKILL.md has no `--intake` / `--prepare`, and rr-planner SKILL.md lists `--intake`, `--prepare`, `--feature`, `--adhoc`, `--protect` and `--replan`.
- All plan Verify commands pass.

#### Out of scope

- New builder execution features (S10).

### S10: Slim rr-builder into the Do phase
status: done

depends: S9
risk: high

#### Deliverable

rr-builder executes a checked delivery plan, the omniva "implement" analog:

- `refs/run-ledger.md`: `docs/rr/tasks/{slice_id}/ledger.md` with one block per unit. Stops are classified **recoverable** (forge or network down, pipeline not terminal, partial refactor with zero remaining fixes; auto-resume at most 3 times) or **terminal** (ask: continue after I intervene / abort / skip). Finish prints all blocks plus every recorded decision.
- `refs/context-pack.md`: each task Task gets `brief.md` + `{NNNN}.md` + only the cited ux-flow / delta / ADR sections + read-first code on demand. Measure the pack with `context_budget.sh` before spawning: soft limit trims anchors, hard limit stops with "split task or trim brief". Update `refs/task-run.md`, `refs/executors/phase.md`, `refs/executors/step.md` and both templates to load the pack.
- `refs/ux-validate.md`: for UI tasks, run the app and the workbench, walk the Experience AC, screenshot each state, and run `s-ux --evaluate`. Critical findings block; Major findings are logged against the next horizon. Writes `{NNNN}.ux-validate.md` and slice-level `docs/rr/slices/{slice_id}/ux-validate.md`.
- `refs/show.md`: `--show` runs the demo (app, workbench stories, screenshots, metric readout from emitted events), writes `docs/rr/slices/{slice_id}/show-{n}.md`, and Next Up is `rr-planner --replan`. Preview checkpoints run after the walking skeleton and at slice-validate, by default under `--auto` for UI slices; `--no-ux-checkpoint` turns them off.
- `--to <horizon>` scope: run until a horizon boundary.
- Before starting a task, stop only on `decisions.yaml` entries that are open, due at or before the task's horizon, and needed by that task.
- `--ux` lane hands off to `skills/s-ux/SKILL.md`.
- `refs/task-validate.md` adds rows for Experience, Emits (event emitted and asserted) and Stories.
- `refs/slice-validate.md` adds the Experience AC walkthrough and checks that each KPI is computable from emitted events. Paths move to `docs/rr/slices/{slice_id}/validate.md`.
- `refs/plan-schema.md` adds Experience and Emits to step plans.
- `slice-pipeline.md`, `routing.md`, `input-resolution.md`, `SKILL.md` and `README.md` are updated to match.

#### Files

- plugins/rrraw/skills/rr-builder/SKILL.md
- plugins/rrraw/skills/rr-builder/README.md
- plugins/rrraw/skills/rr-builder/refs/run-ledger.md
- plugins/rrraw/skills/rr-builder/refs/context-pack.md
- plugins/rrraw/skills/rr-builder/refs/ux-validate.md
- plugins/rrraw/skills/rr-builder/refs/show.md
- plugins/rrraw/skills/rr-builder/refs/task-run.md
- plugins/rrraw/skills/rr-builder/refs/slice-pipeline.md
- plugins/rrraw/skills/rr-builder/refs/task-validate.md
- plugins/rrraw/skills/rr-builder/refs/slice-validate.md
- plugins/rrraw/skills/rr-builder/refs/plan-schema.md
- plugins/rrraw/skills/rr-builder/refs/routing.md
- plugins/rrraw/skills/rr-builder/refs/input-resolution.md
- plugins/rrraw/skills/rr-builder/refs/executors/
- plugins/rrraw/skills/rr-builder/refs/templates/

#### Done when

- The diff shows the four new refs, and the SKILL.md flag table lists `--to`, `--show`, `--ux` and `--no-ux-checkpoint`.
- task-validate and slice-validate rubrics have the Experience, Emits and Stories rows.
- No builder ref writes `solution/`, mints tasks, or runs intake.
- All plan Verify commands pass.

#### Out of scope

- Specialist lane content (S11).

### S11: Specialist updates for UX, workbench and instrumentation
status: done

depends: S6, S10

#### Deliverable

The s-* specialists support the new task sections:

- `s-review`: new `ux` lane that assesses UI diffs with `skills/s-ux/SKILL.md` `--evaluate` scoped to changed components and stories. The code lane checks that each Emits event in the task is implemented. Update `refs/params.md` lane enum and the default lanes for UI diffs.
- `s-coder`: new refs `workbench.md` (stories per component × state, a11y addon), `instrumentation.md` (`track()` seam, event naming from `metrics.yaml`, provider behind the seam, log sink until a provider is chosen), `feature-flags.md` (flag, kill switch, expand/contract). Index them in SKILL.md.
- `s-tester`: emit assertions (event fired with schema properties) and story/interaction tests in its refs.
- `s-ci`: the PR body template gains **UX** (story links or screenshots, ux-validate verdict) and **Metrics** (events added, KPI fed) sections when the task has them.

#### Files

- plugins/rrraw/skills/s-review/SKILL.md
- plugins/rrraw/skills/s-review/refs/
- plugins/rrraw/skills/s-coder/SKILL.md
- plugins/rrraw/skills/s-coder/refs/workbench.md
- plugins/rrraw/skills/s-coder/refs/instrumentation.md
- plugins/rrraw/skills/s-coder/refs/feature-flags.md
- plugins/rrraw/skills/s-tester/SKILL.md
- plugins/rrraw/skills/s-tester/refs/
- plugins/rrraw/skills/s-ci/SKILL.md
- plugins/rrraw/skills/s-ci/refs/

#### Done when

- The s-review lane enum includes `ux`.
- The three s-coder refs exist and are indexed.
- The s-tester refs describe emit and story tests.
- The s-ci PR body includes the UX and Metrics sections.
- All plan Verify commands pass.

#### Out of scope

- Visual regression tooling (parametric, due H2; leave a pointer in `workbench.md` only).

### S12: Lexicon, READMEs and parity close-out
status: validating

depends: S11
risk: trivial

#### Deliverable

Docs and parity catch up with the redesign:

- Plugin `GLOSSARY.md` and `ACRONYMS.md` define: horizon, decider, decision class, EAC (Experience AC), DUB (dogfood usability bar), slice brief, foundation slice, context pack, run ledger, Why/What/How/Do phases.
- Plugin `README.md`, `INTENT.md` and root `README.md` describe the four-phase chain and the new layout.
- Each new or changed skill README is passed through `humanizer:humanizer`.
- Any runtime-specific gap (for example external-skill detection, or browser walkthrough availability) is documented in the plugin README with a tracked follow-up, per the AGENTS.md multi-runtime parity rule.

#### Files

- plugins/rrraw/GLOSSARY.md
- plugins/rrraw/ACRONYMS.md
- plugins/rrraw/README.md
- plugins/rrraw/INTENT.md
- README.md

#### Done when

- Every term in the list above has a GLOSSARY entry.
- The plugin README phase table shows rr-discovery / rr-requirements / rr-planner / rr-builder with their artifact directories.
- All plan Verify commands pass.

#### Out of scope

- Dogfood runs and the version bump (see Follow-up).
