# Extraction record: rrraw → product-manager

This document explains where every file in this plugin came from, what was removed and why. It also covers how to bring later rrraw improvements across. The source was `plugins/rrraw` at version `0.3.0-rc-5`. rrraw itself was not changed.

## Why a copy and not a split

rr-discovery and rr-requirements share fourteen `refs/planning/*` files, three planning agents and three scripts with rr-builder. rr-requirements also reads several files from inside discovery's folder. Splitting them in place would have meant rewriting rrraw's main pipeline. A copy keeps rrraw stable and lets this plugin cut much harder than rrraw could. The cost is drift: the copies don't follow rrraw automatically (see [Keeping in sync](#keeping-in-sync)).

## Where the PM role stops

The cut follows Marty Cagan's four product risks:

| Risk | Owner | In this plugin |
|------|-------|----------------|
| Value (will customers want it) | Product manager | Owned |
| Viability (does it work for the business: legal, sales, cost position) | Product manager | Owned |
| Usability (can people use it) | Designer | The PM states the **UX-shape** (flows, states, patterns); visual design is out |
| Feasibility (can we build it, how, at what cost) | Engineering | Out. Handed off as questions; Effort comes back with provenance |

That matches the common working split in which the PM defines the why and the what and engineering decides the how. One practical consequence: at extraction time, rrraw's rr-requirements wouldn't accept a RICE Effort score without an architecture pass in the same sitting, which is engineering work. Here, Effort is an input from engineering, recorded as `eng:<who>/<YYYY-MM-DD>`. Features rank on R×I×C until it arrives, and a slice can't freeze without it.

Sources:

- [SVPG: product risk taxonomies](https://svpg.com/product-risk-taxonomies)
- [Aha!: the product manager vs. the engineering manager](https://www.aha.io/blog/the-product-manager-vs-the-engineering-manager)
- [N-iX: product risks and who owns them](https://www.n-ix.com/product-risks/)
- [Thoughtworks: building what matters with Marty Cagan](https://www.thoughtworks.com/insights/articles/building-what-matters-with-marty-cagan)

## Decisions taken during extraction

| Topic | Decision | Where it lives |
|-------|----------|----------------|
| Effort | Engineering-sourced and required before slice freeze. R×I×C ranking until then | `skills/pm-planner/refs/effort-request.md`, `refs/planning/doc-standards/item-schema.md`, validator `EFFORT_UNSOURCED` |
| Docs root | `docs/pm/` with `pm-status.yaml`, so it never collides with rrraw's `docs/rr/` | `scripts/pm_validate/constants.py`, `refs/planning/output-formats.md` |
| Freeze output | Product slice brief (`slice-brief.md` plus `slice-brief.yaml`), with no task tree | `skills/pm-planner/refs/slice-brief.md` |
| Versioning | Track, docs patch, per-doc rev and pins. The product patch, ship ceremony, `product`, `product_status` and `docs_shipped` are gone | `refs/planning/baselines.md` |
| Brownfield | `--from-product` reads product evidence only. `--import <path>` takes an engineer's rrraw docs read-only, with tech removed | `skills/pm-discovery/refs/from-product.md`, `skills/pm-discovery/refs/import-rrraw.md` |
| Tech concerns | Parked as questions in `docs/pm/eng-handoff.md` (this replaces rrraw's `tech.md`) and never answered | `refs/planning/output-formats.md` |
| Expert seats | SRE, QA, staff engineer, engineer and architect seats replaced by Ops/Support, Compliance/Legal, Data/Analytics and a "feasibility proxy" who asks engineering | `skills/*/refs/blind-spots.md`, `skills/pm-discovery/refs/ideation.md` |

## File provenance

Verdicts: **KEEP** = copied, with renames only. **STRIP** = copied, then engineering content removed. **REWRITE** = same job, new body. **NEW** = written for this plugin. Paths on the left are in this plugin; on the right, in `plugins/rrraw`.

### pm-discovery ← skills/rr-discovery

| File | Verdict | What changed |
|------|---------|--------------|
| `SKILL.md`, `README.md` | STRIP | `--from-code` replaced by `--from-product` and `--import`. Host-CI lines and the `tech.md` non-goal removed |
| `refs/from-product.md` ← `refs/from-code.md` | REWRITE | Sources are product evidence instead of modules, entrypoints and config. Weak-OK policy, contradiction-only questions and maturity promotion kept |
| `refs/import-rrraw.md` | NEW | Read-only import of rrraw docs: source map, strip list, landing as drafts, provenance |
| `refs/input-resolution.md` | STRIP | Git defaults (commit, push, fix, skip_hooks) and legacy path fallbacks removed. New flags `--from-product` and `--import` |
| `refs/project-posture.md` | STRIP | Repo-scan signals (git history, `src/`, package manifests) replaced by docs-only signals |
| `refs/domain-routing.md`, `refs/blind-spots.md`, `refs/cascade.md`, `refs/note-sessions.md`, `refs/proactivity.md` | STRIP | Mechanism and `tech.md` parking moved to the engineering handoff. Engineering seats and infrastructure examples removed |
| `refs/ideation.md` | STRIP | "Engineer" seat replaced by the feasibility proxy |
| `refs/doc-standards/executive-summary.md`, `mrd.md`, `brd.md` | STRIP | `p95 < 200ms` example replaced by a product constraint. from-code references updated |
| `refs/business-case-handoff.md` | STRIP | `product` stamp field removed |
| `refs/expert-panel.md`, `refs/goal-anchor.md` | STRIP (light) | SRE error-budget example and "repo scan" wording removed |
| `refs/challenge-method.md`, `refs/compose-prose.md`, `refs/interview-method.md`, `refs/strategy-lenses.md`, `refs/gtm-framing.md` | KEEP | Already PM-only |

### pm-planner ← skills/rr-requirements

| File | Verdict | What changed |
|------|---------|--------------|
| `SKILL.md`, `README.md` | STRIP | The product+system lens became product+UX. `--optimize`, context-budget hooks, tech ADRs and the rr-builder handoff removed |
| `refs/slice-brief.md` ← `refs/execute-handoff.md` | REWRITE | Product slice brief (Why / Capabilities / Constraints / Non-goals / Success signal plus selected items, AC and Effort sources). No `execute-slice.yaml`, `delta_paths` or `architecture_rev` |
| `refs/effort-request.md` | NEW | How the PM asks engineering for Effort and records the answer |
| `refs/doc-standards/feature-brief.md` ← `refs/doc-standards/feature-delta.md` | REWRITE | Product/UX decision plus UX-shape. Mechanism, integration points, data model and Effort drivers removed |
| `refs/doc-standards/constitution.md` | STRIP | Product principles, global UX baseline and product non-goals only. `arch_doc_mode` and tech rows removed |
| `refs/doc-standards/prd.md` | STRIP | Only product-facing NFRs kept. Effort is requested from engineering, not scored against architecture |
| `refs/cascade.md`, `refs/input-resolution.md` | STRIP | The tech-challenge phase became product-challenge. Gate 5 is the Effort-sourced gate; Gate 6 is a product-plan row. Budget, optimize and builder routes removed |
| `refs/plan-interview.md`, `refs/prioritization-lens.md`, `refs/proactivity.md`, `refs/decision-lite.md` | STRIP | Product+UX lens, Effort sourced from engineering, `DEC-n` product decisions only |
| `refs/challenge-method.md` | STRIP | Technical pre-mortem replaced by a product pre-mortem and red-team. The altitude-misfile check is kept: tech found in the PRD gets reworded as a property |
| `refs/nature-expectation-packs.md` | STRIP | Access/identity kept as user journeys. The operations family (caching, logging, metrics) removed |
| `refs/research-method.md` | STRIP | Technology landscape removed. Market, competitive, standards and customer research kept |
| `refs/intake-absorb.md` | STRIP | Stages 1–4 only (situate, absorb, challenge, select). Task creation and code stages removed |
| `refs/blind-spots.md`, `refs/domain-routing.md`, `refs/expert-panel.md`, `refs/note-sessions.md`, `refs/project-posture.md`, `refs/req-smell.md`, `refs/goal-anchor.md` | STRIP | Engineering seats and columns moved to the engineering handoff. `arch_doc_mode` removed |
| `refs/doc-standards/architecture.md`, `refs/system-design.md`, `refs/context-budget.md` | DROP | Engineering-only content |

### Shared (plugin root)

| File | Verdict | What changed |
|------|---------|--------------|
| `refs/planning/baselines.md` | STRIP (heavy) | Product patch, ship ceremony, tasks/architecture/deltas layout and `tech.md` removed. Slice freeze now produces the slice brief |
| `refs/planning/output-formats.md` | STRIP | §Tasks, §tech.md, §Standing tech docs and §execute-slice removed. Added §slice-brief.yaml, §eng-handoff.md and §Import provenance |
| `refs/planning/intake.md` | STRIP | Stages 1–4 only |
| `refs/planning/doc-standards/item-schema.md` | STRIP | The Effort provenance rule is now the engineering-sourced rule |
| `refs/planning/{contracts,challenge-layers,progress,setup,success-criteria,project-lexicon,agent.plan}.md`, `doc-standards/dual-audience.md`, `README.md` | STRIP | Execute, builder and architecture targets removed; paths renamed |
| `refs/planning/{decision-ledger,agent-config}.md`, `schemas/items.schema.json` | KEEP | Paths, `$id` and title only |
| `refs/shared/auto-policy.md` | STRIP | Planning-only safety floor (no force-push, merge, deploy or CI rows) |
| `refs/shared/params.md` | DROP | Git and commit flags. Skills declare `auto` and `dry_run` inline |
| `refs/agent-model-classes.md` | STRIP | `judge` and `author` (writing model) only |
| `agents/planning/compose.md`, `research.md` | STRIP | Never write tech content; technical questions come back as engineering-handoff clarifications |
| `agents/planning/challenge.md` | KEEP | Paths and the standing-target name only |
| `INTENT.md`, `README.md`, `GLOSSARY.md`, `ACRONYMS.md` | NEW | Written for this plugin. The glossary keeps only PM terms |
| `hooks/*`, `scripts/context_budget*`, `scripts/git_branch_guard*`, `scripts/endless_test_helpers`, every `s-*` skill, rr-builder, rr-main | DROP | Engineering or tooling only |

### Scripts

| File | Verdict | What changed |
|------|---------|--------------|
| `scripts/pm_validate/` ← `scripts/validate_planning_script/` | STRIP | `RR_DIR` is now `pm`; status file is `pm-status.yaml`. Removed: the tasks dir, `check_execute_slice`, `layout_migrate.py`, `shape_migrate.py`, the `tech.md` parking name, and the product, `product_status` and `docs_shipped` status fields. Added `check_slice_brief` with `EFFORT_UNSOURCED` |
| `scripts/validate_planning.sh` | KEEP | Launcher now points at `pm_validate` |
| `scripts/pm_session_state.py` ← `scripts/session_state_cli.py` | KEEP | Renamed so it doesn't shadow rrraw's module on the shared test path |
| `scripts/pm_mint_ids.py` ← `scripts/mint_compose_ids.py` | KEEP | Renamed for the same reason |

Tests live in `tests/product-manager/`. They were copied from `tests/rrraw/` for the code paths kept here and retargeted to the renamed modules. The helpers package became `pm_helpers`. Tests for execute-slice, tasks, layout migration and shape migration were dropped, and `unit/test_pm_slice_brief.py` was added.

## Known gaps

- **Cursor dependency:** Cursor manifests can't declare that `humanizer` is required, so Cursor users install it by hand.
- **Drift:** fixes made to rrraw's discovery, requirements, shared refs or validator don't flow here automatically.
- **Validator value name:** extraction drafts still carry `maturity: code-extraction`, because the validator checks that exact value. The docs call it an "extraction draft".
- **No ship tracking:** this plugin doesn't record whether a slice shipped. That belongs to engineering's toolchain.

## Keeping in sync

When rrraw changes something this plugin copied:

1. List what changed: `git log --stat -- plugins/rrraw/skills/rr-discovery plugins/rrraw/skills/rr-requirements plugins/rrraw/refs/planning plugins/rrraw/agents/planning plugins/rrraw/scripts/validate_planning_script plugins/rrraw/scripts/session_state_cli.py plugins/rrraw/scripts/mint_compose_ids.py`.
2. Find the target file using the provenance tables above. Skip anything marked DROP.
3. Port the PM-relevant part only, applying the same strip rules: no stack, architecture, mechanism, git, CI, tasks or cost estimation.
4. For validator changes, port them into `scripts/pm_validate/` and copy the matching tests into `tests/product-manager/`, keeping the `pm_` module names.
5. Run `uv run pytest tests/product-manager`, `just validate-versions` and `just validate-plugins`. Then run this residual check and confirm every hit is a refusal or "not this" line:

   ```bash
   rg -n -i 'architect|tech\.md|\bstack\b|execute-slice|rr-builder|s-coder|s-prepare|tasks/|context.budget|arch_doc_mode|docs/rr|delta_paths|product patch' plugins/product-manager \
     -g '!EXTRACTION.md' -g '!**/import-rrraw.md'
   ```
