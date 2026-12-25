# intake

**Owner:** Shared situate + process pipeline for ad-hoc product intent on rr (and collapsed non_rr). Entry skills (`rr-requirements --intake`, `rr-planner --intake`, `--feature` and `--adhoc` of **rr-planner** and **rr-builder**) bias pace and ownership; they do **not** waive stages.

**Load when:** Any `--intake` / NL idea / coverage check / “build X” on rr; direct `--feature` / `--adhoc` preflight; rr-planner/rr-requirements absorb wrappers.

**Wrappers:** rr-requirements `skills/rr-requirements/refs/intake-absorb.md` (stages 1–4); planner `skills/rr-planner/refs/intake-absorb.md` (stages 1–6, peer rr-requirements for 2–4 when needed) and `skills/rr-planner/refs/mint.md` (stages 5–6 for one task). Stage 7 runners: builder `skills/rr-builder/refs/feature.md` (planned) and `skills/rr-builder/refs/adhoc.md` (urgent wrap).

**Does not:** Replace Plan compose ceremony (`--prd` / `--change`); invent `docs/rr/` in non_rr; authorize code before stages 1–6 PASS on rr.

## Process pipeline (locked)

Even when the user’s goal is “just build it,” **code is the last step**. Entry skill only chooses who starts and where the run stops. Who owns a stage does not change.

```mermaid
flowchart TD
  situate[1 situate] --> docs[2 docs absorb]
  docs --> challenge{"3 cohesive with Discover + arch?"}
  challenge -->|drift / conflict| challengePath[challenge + address impact]
  challengePath --> docs
  challenge -->|ok| select[4 select / slice posture if needed]
  select --> mint[5 create task]
  mint --> detail[6 detail task - all sections]
  detail --> code[7 code via rr-builder]
```

| Stage | Must happen before code | Owns |
|-------|-------------------------|------|
| **1. Situate** | Match class + evidence | Whichever skill is entered, by this file |
| **2. Docs absorb** | PRD (± WWAS), Effort size with assumptions on new features, Measurement rows or a reason ([measurement.md](measurement.md)) on new and changed ones, selection `_status_`; How questions recorded in `docs/rr/decisions.yaml`; feature-delta only for a decision already settled | **rr-requirements**. `rr-planner --intake` invokes its `skills/rr-requirements/SKILL.md` (`--intake` / `--change`); planner and builder do **not** thin-patch Plan internals |
| **3. Challenge / impact** | If PRD/delta change is **not cohesive** with frozen Discover (ES/MRD/BRD/business-case) or standing **constitution / tech ADRs / architecture** → Plan challenge (cheaper-first) and/or Discover reopen candidates; mark downstream impact per [baselines.md](baselines.md); **block advance** until resolved, risk-accepted, or correctly routed | rr-requirements challenge path. `rr-planner --intake` invokes it as a peer; `--feature` / `--adhoc` stop. Nobody mints through it |
| **4. Select / slice** | Requirement selected (or open-slice posture consistent); no shrink-table cheats. **When a frozen slice exists** and absorb would pin kernel / mint an open-slice task / extend the freeze set: **Ask** whether to include on the **current slice**, park for a **next cut**, or keep **docs-only** (no task/kernel pin) — do not silent-include. | **rr-requirements**, the same way |
| **5. Task create** | Task minted under open slice (rr), with a row in `task-summary.md` | **rr-planner** (rr-requirements only syncs stubs) |
| **6. Task detail** | The task file has every body section of `skills/s-prepare/refs/task-template.md` and passes `skills/s-prepare/refs/compatibility-gate.md`. An open How decision that it needs is settled here | **rr-planner** |
| **7. Code** | Only after 1–6 PASS. Starts with the step or task plan (`{NNNN}*.plan.md`) | **rr-builder**: `--feature` (default planned) / `--adhoc` (urgent) or orchestrate `--task`/`--step` |

**Hard stops before stage 7:** missing docs absorb; open Discover/Plan challenge that blocks; unaddressed architecture/obligation impact; no task; task too thin to run (stage 6 not passed).

**Forbidden on rr:** code-first; “docs later”; “obligation only in task body”; minting while stages 2–4 are incomplete; code while stages 2–6 are.

**non_rr:** no `docs/rr/` invent; host conventions; pipeline collapses to situate → mint → detail → code (no Plan cascade). `--feature` and `--adhoc` both collapse the same way.

**What “fast” means:** walk stages 1→7 in **one session** when changes are additive and no challenge block — not omit stages. Builder “write now” = `rr-builder --feature` has stages 5–6 done by **rr-planner** and continues to stage 7 without making the user re-type intent; every stage is still performed. Urgency (`--adhoc`) = same gates, one-session bias.

## Cohesion + challenge (stage 3)

- Docs absorb alone is insufficient if the new/changed PRD surface **contradicts or orphans** Discover parents or standing architecture.
- Situate step 6 (Discover parents) + constitution/ADR check feeds stage 3.
- Stage 3 outcomes:
  - **Remediate in Plan** (delta/constitution cite, AC, selection) and continue
  - **Plan→Discover reopen** ranked candidates → `rr-discovery` (block minting and code)
  - **Unfreeze / redirect-to-next** per baselines Ask
  - **Risk-accept** only via existing Plan challenge/risk-accept UX — still no silent code
- All impact fan-out (downstream stems, open tasks, frozen pins) addressed or explicitly queued before stages 5–7.

## Entry-skill bias

Same pipeline; bias = default pace and who authors early stages.

| Entry | Bias | Still required |
|-------|------|----------------|
| **rr-requirements `--intake`** | Docs only: stages **1–4** (docs + challenge/impact + select); sync open tasks | Stop before the task; Next Up for 5–7 per its wrapper, § Next Up |
| **rr-planner `--intake`** | From the idea to a planned task: stages **1–6**; peer-invoke rr-requirements SKILL for **2–4** when not PASS | On stage 3 judgment / unfreeze / Discover → peer rr-requirements/rr-discovery; **no task until return + stages 2–4 complete**. Stop before code |
| **rr-planner `--feature` / `--adhoc`** | Stages **5–6** for one task | Stages 2–4 PASS, else stop. Stop before code |
| **rr-builder `--feature` / `--adhoc`** | Stages **5–6** through **rr-planner**, then **7** | Stages 2–4 PASS, else stop |

**Anti-flip:** rr-requirements and rr-planner never code. Builder never skips 2–6 to reach 7, and never mints or details a task itself. No skill `Read`s the `refs/*` of a peer to do its work — only peer `SKILL.md` entry (§ Peer SKILL invoke).

## Situate (stage 1)

Run in order; record evidence. Report **pipeline stage reached** and **first blocking stage**.

**Evidence default = read-only.** Snapshot / load / `session_state.sh view` are fine. Do **not** mutate live product/demo state (form Activate, redeem, burn, mint, SSO start, destructive admin actions) to “prove” situate — Ask first if a mutation is the only way to gather evidence.

| Step | Probe | Output |
|------|-------|--------|
| 1 | `docs/rr/` present? (`docs/rr/status.yaml` preferred) | `project_kind: rr \| non_rr` |
| 2 | Status / track / phase (`docs/rr/status.yaml`, `docs/rr/{track}/requirements/_state/status.yaml`) | track, phase, open `next`? An older layout present → [setup.md](setup.md) § Migrate an older layout before stage 2 writes |
| 3 | PRD + selection (`_status_`) for intent surface | docs gap vs covered |
| 4 | Constitution, existing deltas / cited tech ADRs, open entries in `docs/rr/decisions.yaml` | Conflict with standing law → stage 3. An open How decision is not a docs gap: stage 6 settles it |
| 5 | Tasks under open slice (`docs/rr/tasks/` or non_rr `.ai/tasks/`) | mint needed? thin task? |
| 6 | Discover parents (ES/MRD/BRD + business-case) + standing arch | cohesion risk for stage 3 |

### Match classes

| Class | Signal | Default next |
|-------|--------|--------------|
| **covered** | Intent already selected + AC + runnable task | stage 7: `rr-builder --feature` (or `--adhoc` if urgent) |
| **docs_gap** | Missing or stale PRD/AC/selection, or a delta that contradicts them | stage 2 absorb via rr-requirements |
| **cohesion_risk** | Docs exist but contradict Discover parents or constitution/ADR | stage 3 challenge/impact via rr-requirements |
| **no_task** | Docs+select OK, or a fix of something that nobody disputes is broken, with or without an AC; no task under open slice | stage 5 mint via rr-planner (after 2–4 PASS) |
| **thin_task** | Task exists; a stub, or not enough for plan→build | stage 6 detail via rr-planner |
| **non_rr** | No `docs/rr/` | collapse pipeline; never invent `docs/rr/` |
| **out_of_band** | Discover not frozen / Plan entry refused | route `rr-discovery` or entry-gate Ask |

## Absorb / Next Up UX

AskQuestion options = **legal next pipeline moves only** (never “skip to code”).

| Block | Next Up |
|-------|---------|
| Docs gap | rr-requirements `--intake` / `--change` |
| Discover/arch drift | rr-requirements challenge / discovery / baselines Ask |
| No task, or a thin one | `rr-builder --feature` (default) or `--adhoc` (urgent): plans it through rr-planner, then builds. Only plan: `rr-planner` with the same flag. More than one task: `rr-planner --prepare` |
| Ready (1–6 PASS) | **`rr-builder --feature`** (default) or **`--adhoc`** (urgent) or orchestrate `--task`/`--step` |

Verifying phrases + close habits: [progress.md](progress.md). Challenge tiers: [challenge-layers.md](challenge-layers.md). Version/impact: [baselines.md](baselines.md).

## Peer SKILL invoke (cross-skill)

| Need | Do | Do not |
|------|----|--------|
| `rr-planner --intake` needs Plan docs/challenge/select | **Invoke** `skills/rr-requirements/SKILL.md` with purpose (`--intake` / `--change` / `--challenge`) via **Task** sub-agent **or** parent-inline `Read` of that **SKILL.md** + purpose payload | `Read skills/rr-requirements/refs/*` from planner or builder |
| Builder or rr-requirements needs a task minted or detailed (5–6) | **Invoke** `skills/rr-planner/SKILL.md` with purpose (`--feature` / `--adhoc`) same Task-or-entry pattern | `Read skills/rr-planner/refs/*` from another skill |
| rr-requirements needs code (7) | **Invoke** `skills/rr-builder/SKILL.md` with purpose (`--feature` / `--adhoc`) same Task-or-entry pattern | `Read skills/rr-builder/refs/*` from rr-requirements |
| Shared situate/pipeline law | Both may `Read` this file | Duplicate pipeline law inside skill wrappers |

- **A `Task` cannot ask the user.** **rr-planner** then returns its questions; the caller asks them and calls again with the answers. **rr-requirements** has no such return: Read it in this session when it may have to ask.
- **Only `rr-planner --intake` invokes rr-requirements.** `--feature` and `--adhoc`, in planner and builder, stop and name the route.
- **The caller goes on.** A Next Up of the peer does not end the run of the skill that invoked it.
- `skills/s-prepare/` holds lane refs that **rr-planner** loads by path. It is not a peer.

## Flag taxonomy (`--intake` / `--feature` / `--adhoc`)

| Flag | Intent | Pipeline |
|------|--------|----------|
| **`--intake`** | Situate + absorb (docs/challenge/select); **rr-planner** continues to the task | rr-requirements 1–4; rr-planner 1–6, via peer for 2–4. **rr-builder** has no `--intake` |
| **`--feature`** | **Planned** work — Plan already has (or just absorbed) the surface | When **2–4 PASS**: rr-planner **5–6**, rr-builder **5–7**. Else refuse → `rr-requirements --intake` |
| **`--adhoc`** | **Urgent / unplanned** — still **full cohesion pipeline** (no stage skip); optimized one-session bias | Same gates as `--feature` on rr; framing + NL + urgency bias differ |

**Conflicts:** `--intake` + `--feature` + `--adhoc` mutually exclusive. In **rr-builder**, `--feature` and `--adhoc` are also incompatible with lane flags, `--show` and `--slice`/`--to`/`--next`/`--step`.

**NL:**

- Idea / coverage / “add requirement” / docs unclear → `--intake`
- “Implement planned feature X” / PRD id / selected requirement → `--feature`
- “Urgent / unplanned / interrupt / ship this now” → `--adhoc` (still gates 2–4)

Direct `--feature`/`--adhoc` with incomplete pipeline → situate → if stages 2–4 FAIL, **stop** (Next Up `rr-requirements --intake`), do not mint or build.

Keep drive×scope `--task` and rr-requirements `--change` as scoped work — not substitutes for intake when docs/cohesion are open.

## Anti-triggers

- No code on rr before stages 1–6 PASS
- No invent `docs/rr/` in non_rr
- No silent-unfreeze / shrink table / sprint ceremony
- No skipping challenge when Discover/arch incoherent
- No thin-Plan absorb by planner or builder that bypasses rr-requirements Procedure
- No cross-skill `Read` of peer `refs/*` — peer `SKILL.md` entry only
- **How decisions are not Plan patching:** in stage 6 the planner settles an open How decision per `skills/s-prepare/refs/tech-decisions.md`. That covers the backlog entry, the ADR or feature delta that records it, and reading `architecture.md`, `feature-delta.md` and `decision-lite.md` of rr-requirements for them. It never covers the PRD, AC or constitution
- `rr-builder --feature` / `--adhoc` never past task-validate. In either skill they never invent missing Plan truth
- No “cascade edits = task obligations only” as a substitute for stages 2–4
- No silent include of intake absorb on a **frozen** slice (kernel pin / open-slice task / freeze-set extend) without the stage-4 Ask (current \| next cut \| docs-only)
- No situate mutation of live product/demo state without Ask (read-only evidence default)
