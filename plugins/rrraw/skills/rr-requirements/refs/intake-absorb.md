# intake-absorb (rr-requirements)

**Audience:** `rr-requirements` when `payload.action: intake`. Wrapper over shared `refs/planning/intake.md` for stages **1–4** only.

**Does not:** Code; mint execute beyond stub sync; run `--feature` / `--adhoc`; `Read` builder `refs/*`; waive stage 3 cohesion/challenge.

## Flow

```
Read refs/planning/intake.md
  → situate (stage 1)
  → docs absorb (stage 2)
  → challenge / impact if needed (stage 3)
  → select / slice posture (stage 4)
  → sync open-task stubs (registry / thin {NNNN} placeholders when selection minted)
  → stop before code; Next Up builder stages 5–7
```

## Stages

| Stage | rr-requirements work |
|-------|----------------|
| **1 Situate** | Match class + evidence; report stage reached / first block |
| **2 Docs absorb** | PRD (± WWAS), Effort size with assumptions on new features, Measurement rows or a reason (`refs/planning/measurement.md`) on new and changed ones, selection `_status_`. Mechanism and UX-shape questions → backlog ([altitude-router.md](altitude-router.md)); a feature-delta only for a decision already settled. Prefer `--change` / `interview` paths already owned by Plan. After the PRD is persisted, refresh the journeys of new and changed user-facing features: `skills/s-ux/SKILL.md` `--journeys`. |
| **3 Challenge / impact** | If not cohesive with frozen Discover or standing constitution/ADR → cheaper-first + challenge / Discover reopen / baselines Ask / risk-accept. **Block** advance until resolved. Mark downstream impact per `refs/planning/baselines.md`. |
| **4 Select / slice** | Requirement selected or open-slice posture consistent; no shrink-table. **Frozen slice gate:** if `status.slice.freeze_status=frozen` (or equivalent) and the absorb would (a) mint/sync an open-slice task, (b) pin/change the frozen `slice.yaml`, or (c) extend the freeze requirement set → **Ask** before advancing: include on **current slice** \| park for **next cut** \| **docs-only** (Plan docs OK; no task/kernel pin). Block open-task sync and kernel edits until answered. |

## Open-task sync

After stages 2–4 PASS (or when docs already covered and only stubs lag):

- **Gate:** when a frozen slice exists, open-task sync and kernel pins run **only** after stage-4 Ask answered **current slice** (or founder already named the slice). **Next cut** / **docs-only** → do not mint under the frozen `slice_id`; do not patch its `slice.yaml`.
- Ensure selected leaves map to open-slice task stubs under `docs/rr/tasks/{slice_id}/` when a slice exists **and** inclusion was confirmed (thin Goal citing PRD/delta ids — not full prepare L2 unless user asks).
- Do **not** invent a phantom slice or run prepare/coder.
- Do **not** treat cascade gaps as “builder will put it in the task body.”
- Do **not** load builder `refs/feature.md` / `adhoc.md` — peer-invoke builder SKILL when execute readiness needs mint/detail/code.

## Peer invoke (builder work)

When task situate / mint/detail / code readiness is needed beyond stub sync: **Invoke** `skills/rr-builder/SKILL.md` with purpose (`--intake` for situate/5–6, or `--feature` / `--adhoc` when ready) via **Task** sub-agent **or** parent-inline `Read` of that **SKILL.md** + purpose. Let builder Procedure resolve its refs. Shared law only: `refs/planning/intake.md`.

## Next Up

| Outcome | Offer |
|---------|-------|
| Docs/challenge/select still blocked | Legal pipeline moves only (`refs/planning/intake.md` Next Up table) |
| Stages 1–4 PASS; task missing or thin | peer `rr-builder --intake` or `--feature` (builder owns 5–7) |
| Stages 1–4 PASS; task ready | peer `rr-builder --feature` (default) or `--adhoc` (urgent) or orchestrate `--task` |

**Anti-flip:** Never auto-code. Never AskQuestion “skip to implement.” Never `Read` builder refs to perform execute work. Never silent-include on a frozen slice (task/kernel/freeze-set) without the stage-4 Ask.

## Done-when

- Situate report emitted
- Stages 2–4 complete or first blocking stage named with Next Up
- Open-task stubs synced when applicable
- No application source edits; no `--feature` / `--adhoc` run inside rr-requirements

## Non-goals

- Stages 5–7 (builder via peer SKILL)
- Silent unfreeze / invent Discover parents
- non_rr `docs/rr/` invent (route builder collapsed pipeline instead)
