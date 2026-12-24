# intake-absorb (rr-requirements)

**Audience:** `rr-requirements` when `payload.action: intake`. Wrapper over shared `refs/planning/intake.md` for stages **1–4** only.

**Does not:** Code; mint or detail a task beyond stub sync; run `--feature` / `--adhoc`; `Read` planner or builder `refs/*`; waive stage 3 cohesion/challenge.

## Flow

```
Read refs/planning/intake.md
  → situate (stage 1)
  → docs absorb (stage 2)
  → challenge / impact if needed (stage 3)
  → select / slice posture (stage 4)
  → sync open-task stubs (registry / thin {NNNN} placeholders when selection minted)
  → stop before the task; Next Up stages 5–7 (rr-planner plans, rr-builder builds)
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
- Do **not** treat cascade gaps as “somebody will put it in the task body.”
- A stub is not a task yet: **rr-planner** details it under the same id and gives it a row.

## Peer invoke (stages 5–7)

Beyond stub sync, **Invoke** a peer `SKILL.md` + purpose via **Task** sub-agent **or** parent-inline `Read`, as `refs/planning/intake.md` § Peer SKILL invoke says. Mint and detail one task: `skills/rr-planner/SKILL.md` (`--feature` / `--adhoc`). The same and build it: `skills/rr-builder/SKILL.md` with that flag. Let the peer resolve its own refs.

**Called by `rr-planner --intake`:** return after stage 4, with the stage reached and the ids that changed. The planner goes on with stages 5–6; offer no Next Up of your own.

## Next Up

| Outcome | Offer |
|---------|-------|
| Docs/challenge/select still blocked | Legal pipeline moves only (`refs/planning/intake.md` Next Up table) |
| Stage 4 answered **next cut** or **docs-only** | Nothing to build now. A slice is being built → `rr-planner --prepare` once: the PRD changed, and **rr-builder** stops until the tasks were compared. Else no command; when a slice with it is frozen: `rr-planner` |
| No slice is frozen | `rr-requirements --freeze-slice`, when the founder wants it built |
| The slice has no tasks yet | `rr-planner` |
| This intake froze the slice again, or more than one task is needed | `rr-planner --prepare`: it adds the task and compares the others |
| The task is missing or thin | peer `rr-builder --feature` (default) or `--adhoc` (urgent): plans it through **rr-planner**, then builds. Only the plan: `rr-planner` with that flag |
| The task is ready | The same, with `--task {id}` |

The first row that fits wins; from the second row on, stages 1–4 have passed.

**Anti-flip:** Never auto-code. Never AskQuestion “skip to implement.” Never `Read` planner or builder refs to do their work. Never silent-include on a frozen slice (task/kernel/freeze-set) without the stage-4 Ask.

## Done-when

- Situate report emitted
- Stages 2–4 complete or first blocking stage named with Next Up
- Open-task stubs synced when applicable
- No application source edits; no `--feature` / `--adhoc` run inside rr-requirements

## Non-goals

- Stages 5–7 (**rr-planner** and **rr-builder** via peer SKILL)
- Silent unfreeze / invent Discover parents
- non_rr `docs/rr/` invent (route `rr-planner --intake`, which collapses the pipeline)
