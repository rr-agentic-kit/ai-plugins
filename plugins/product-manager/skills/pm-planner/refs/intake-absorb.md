# intake-absorb (planner)

**Audience:** `pm-planner` when `payload.action: intake`. Wrapper over shared `refs/planning/intake.md` for stages **1–4** only.

**Does not:** Waive stage 3 cohesion/challenge. Does not size, design, or break work into tasks — Engineering handoff (out of PM scope).

## Flow

```
Read refs/planning/intake.md
  → situate (stage 1)
  → docs absorb (stage 2)
  → challenge / impact if needed (stage 3)
  → select / slice posture (stage 4)
  → stop; Next Up per table below
```

## Stages

| Stage | Planner work |
|-------|----------------|
| **1 Situate** | Match class + evidence; report stage reached / first block |
| **2 Docs absorb** | PRD (± WWAS) + feature brief when a product/UX Decision or UX-shape is required; selection `_status_`. Prefer `--change` / `interview-score` paths already owned by Plan. New scored feature → Effort request ([effort-request.md](effort-request.md)). Tech concerns → `docs/pm/eng-handoff.md`. |
| **3 Challenge / impact** | If not cohesive with frozen Discover or standing constitution → cheaper-first + challenge / Discover reopen / baselines Ask / risk-accept. **Block** advance until resolved. Mark downstream impact per `refs/planning/baselines.md`. |
| **4 Select / slice** | Requirement selected or open-slice posture consistent; no shrink-table. **Frozen slice gate:** if `status.slice.freeze_status=frozen` (or equivalent) and the absorb would (a) change the slice brief or (b) extend the frozen selected set → **Ask** before advancing: include on **current slice** (unfreeze path per `refs/planning/baselines.md`) \| park for **next cut** \| **docs-only** (Plan docs OK; no slice brief change). |

## Next Up

| Outcome | Offer |
|---------|-------|
| Docs/challenge/select still blocked | Legal pipeline moves only (`refs/planning/intake.md` Next Up table) |
| Stages 1–4 PASS; selected item lacks engineering-sourced Effort | Send the [Effort request](effort-request.md) |
| Stages 1–4 PASS; Effort sourced | Offer slice freeze per [slice-brief.md](slice-brief.md) freeze bar |

**Anti-flip:** Never silent-include on a frozen slice without the stage-4 Ask.

## Done-when

- Situate report emitted
- Stages 2–4 complete or first blocking stage named with Next Up

## Non-goals

- Anything after stage 4 (sizing, design, build) — Engineering handoff (out of PM scope)
- Silent unfreeze / invent Discover parents
