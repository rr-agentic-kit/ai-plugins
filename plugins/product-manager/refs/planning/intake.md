# intake

**Owner:** Shared situate + absorb pipeline for ad-hoc product intent (new idea, coverage check, “add requirement X”) on a project with `docs/pm/`. Stages **1–4** only: situate, docs absorb, challenge / impact, select.

**Load when:** Any `pm-planner --intake` / NL idea / coverage check; the planner wrapper.

**Wrapper:** `skills/pm-planner/refs/intake-absorb.md` (the only wrapper).

**Does not:** Replace Plan compose ceremony (`--prd` / `--change`); invent `docs/pm/` where it is absent; decide how anything gets built. Build work is engineering-owned and starts from a frozen product slice brief, not from intake.

## Process pipeline (locked)

Even when the user’s goal is “just add it,” the docs absorb and cohesion check happen before anything is selected.

```mermaid
flowchart TD
  situate[1 situate] --> docs[2 docs absorb]
  docs --> challenge{"3 cohesive with Discover + constitution?"}
  challenge -->|drift / conflict| challengePath[challenge + address impact]
  challengePath --> docs
  challenge -->|ok| select[4 select / slice posture if needed]
  select --> done[stop — Next Up per progress.md]
```

| Stage | Must happen before the next | Owns |
|-------|-----------------------------|------|
| **1. Situate** | Match class + evidence | Shared this file |
| **2. Docs absorb** | PRD (± WWAS) + feature brief when a product/UX Decision or UX-shape is required; selection `_status_` | `pm-planner` (`--intake` / `--change`) |
| **3. Challenge / impact** | If the PRD / feature-brief change is **not cohesive** with frozen Discover (ES/MRD/BRD/business-case) or standing **constitution** → Plan challenge (cheaper-first) and/or Discover reopen candidates; mark downstream impact per [baselines.md](baselines.md); **block advance** until resolved, risk-accepted, or correctly routed | `pm-planner` challenge path; Discover reopen routes to `pm-discovery` |
| **4. Select / slice** | Requirement selected (or open-slice posture consistent); no shrink-table cheats. **When a frozen slice exists** and absorb would change `slice-brief.yaml` or extend the freeze set: **Ask** whether to include on the **current slice**, park for a **next cut**, or keep **docs-only** — do not silent-include. | `pm-planner` |

**Hard stops:** missing docs absorb; open Discover/Plan challenge that blocks; unaddressed obligation impact.

**Forbidden:** “docs later”; selecting a requirement whose product Decision / UX-shape is still missing; answering feasibility or implementation questions — park those in `docs/pm/eng-handoff.md` as questions for engineering.

**What “fast” means:** walk stages 1→4 in **one session** when changes are additive and no challenge block — not omit stages.

## Cohesion + challenge (stage 3)

- Docs absorb alone is insufficient if the new/changed PRD surface **contradicts or orphans** Discover parents or the product constitution.
- Situate step 5 (Discover parents + constitution) feeds stage 3.
- Stage 3 outcomes:
  - **Remediate in Plan** (feature-brief / constitution cite, AC, selection) and continue
  - **Plan→Discover reopen** ranked candidates → `pm-discovery`
  - **Unfreeze / redirect-to-next** per baselines Ask
  - **Risk-accept** only via existing Plan challenge/risk-accept UX
- All impact fan-out (downstream stems, frozen pins, a frozen slice brief) addressed or explicitly queued before stage 4 closes.

## Situate (stage 1)

Run in order; record evidence. Report **pipeline stage reached** and **first blocking stage**.

**Evidence default = read-only.** Snapshot / load / `session_state.sh view` are fine. Do **not** mutate live product/demo state to “prove” situate — Ask first if a mutation is the only way to gather evidence.

| Step | Probe | Output |
|------|-------|--------|
| 1 | `docs/pm/` present? (`pm-status.yaml` preferred) | present → continue; absent → `no_pm_docs` |
| 2 | Status / track / phase (`pm-status.yaml`, plan `status.yaml`) | track, phase, open `next`? |
| 3 | PRD + selection (`_status_`) for intent surface | docs gap vs covered |
| 4 | Feature briefs / constitution for product Decision + UX-shape | Plan absorb needed? |
| 5 | Discover parents (ES/MRD/BRD + business-case) + constitution | cohesion risk for stage 3 |

### Match classes

| Class | Signal | Default next |
|-------|--------|--------------|
| **covered** | Intent already in the PRD with feature brief / AC and selection | report covered; offer select (stage 4) if not yet selected |
| **docs_gap** | Missing or stale PRD / feature brief / AC / selection | stage 2 absorb |
| **cohesion_risk** | Docs exist but contradict Discover parents or the constitution | stage 3 challenge/impact |
| **no_pm_docs** | No `docs/pm/` | offer `--setup` / `pm-discovery`; never invent `docs/pm/` silently |
| **out_of_band** | Discover not frozen / Plan entry refused | route `pm-discovery` or entry-gate Ask |

## Absorb / Next Up UX

AskQuestion options = **legal next pipeline moves only**.

| Block | Next Up |
|-------|---------|
| Docs gap | `pm-planner --intake` / `--change` |
| Discover / constitution drift | Plan challenge / `pm-discovery` reopen / baselines Ask |
| Select pending | select / slice posture |
| Ready (1–4 PASS) | Request engineering Effort for newly selected items (`skills/pm-planner/refs/effort-request.md`), then slice freeze when the slice is ready |

Verifying phrases + close habits: [progress.md](progress.md). Challenge tiers: [challenge-layers.md](challenge-layers.md). Version/impact: [baselines.md](baselines.md).

## Anti-triggers

- No invent `docs/pm/` silently
- No silent-unfreeze / shrink table / sprint ceremony
- No skipping challenge when Discover / constitution is incoherent
- No silent include of intake absorb on a **frozen** slice (slice-brief change / freeze-set extend) without the stage-4 Ask (current \| next cut \| docs-only)
- No situate mutation of live product/demo state without Ask (read-only evidence default)
- No PM-estimated Effort — Effort is engineering-sourced only ([doc-standards/item-schema.md](doc-standards/item-schema.md))
