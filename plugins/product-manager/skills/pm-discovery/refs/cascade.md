# cascade

**Owner:** Top-down discovery level order (executive-summary → MRD → BRD), inheritance/narrowing, freeze/remap, and per-level gates. Handoff mint is SKILL step 5.

## Pre-cascade: project posture

Before executive-summary, run [project-posture.md](project-posture.md). Done: that ref's Persist condition. Same for `action: from-product` / `import` (inventory + confirm; seed `existing`).

## Brownfield pre-paths

When `action` is `from-product` ([from-product.md](from-product.md)):

1. Run posture, then product-evidence research (never source code); persist `from_product_evidence`.
2. **Skip ideation** ([ideation.md](ideation.md)).
3. Compose stems in `cascade_levels` as extraction drafts (`maturity: code-extraction`, frontmatter + status mirror).
4. Ask contradictions only; stop without freeze.
5. Inheritance may cite `session_state.from_product_evidence` as seed facts (still no invented market).

When `action` is `import` ([import-rrraw.md](import-rrraw.md)):

1. Run posture, then read the import source read-only; apply the strip list.
2. **Skip ideation** and compose — stems land as extraction drafts (`maturity: code-extraction`, revs `?`, item IDs kept).
3. Validate, ask contradictions only; stop without freeze.

## Ideation gate

If the problem space has no concrete idea yet → run [ideation.md](ideation.md) before L1 compose. Else skip. Persist conditional artifacts when produced. **Skip when `action` is `from-product` or `import`.**

## Level order

Fixed sequence — never skip a level in `standard`/`deep` depth (`shallow` trims per [input-resolution.md](input-resolution.md)):

```
1. executive-summary  — posture, vision, problem, why, North Star
2. mrd                — market context
3. brd                — business requirements → freeze + business-case
```

PRD is **Plan** (`pm-planner`) — not this cascade. Item identity: `refs/planning/doc-standards/item-schema.md`. How-to-build overflow → `docs/pm/eng-handoff.md` (Engineering handoff (out of PM scope)).

```mermaid
flowchart TD
  ES["ES-n"] --> MRD["MRD-n.m"]
  MRD --> BRD["BRD-n.m"]
  BRD --> BC["business-case.yaml"]
```

## Inheritance model

| Level | Inherits from | Narrows to |
|-------|---------------|------------|
| executive-summary | user input, conversation, confirmed `project_posture`, optional `from_product_evidence` / imported stems | strategic vision, problem framing, posture, metrics, defensibility |
| mrd | executive-summary | market segments, competition, dual-method sizing, Kano needs |
| brd | executive-summary + mrd | business objectives, Power×Interest stakeholders, capabilities/deps |

### Inheritance rules

1. **No contradiction** — child facts align with parent facts. Conflict → [goal-anchor.md](goal-anchor.md).
2. **No orphan items** — `refs/planning/doc-standards/item-schema.md`; verified by `validate_planning.sh`.
3. **Explicit narrowing** — record narrowing as a decision in `session-state.json`.
4. **Unknown vs off-level** — [note-sessions.md](note-sessions.md). Feature/RICE detail → Plan notes, not Discover Musts.
5. **Backward-chain challenge** — If current parents cannot support the real goal (wrong premises, metric drift, obligation lies), challenge **upstream** (MRD↔ES, BRD↔MRD) — do not bury as HOLD (`refs/planning/challenge-layers.md`, [goal-anchor.md](goal-anchor.md)).

## Per-level cycle

Orchestration owns the skill (SKILL Procedure step 3 / 3a / 3b). For each level in `cascade_levels`, apply only level-variant work:

| Phase | Variant (this level) |
|-------|----------------------|
| Load | `doc-standards/<level>.md` + item-schema |
| Entry | Sweep; [note-sessions.md](note-sessions.md) sidecar; [goal-anchor.md](goal-anchor.md) for the pass **including auto-reflection** before advance |
| Discover | Inherited facts; **ES only** premise ([expert-panel.md](expert-panel.md)); gaps → notes/`raw-history`; reflect → [proactivity.md](proactivity.md); [strategy-lenses.md](strategy-lenses.md) / [gtm-framing.md](gtm-framing.md) on demand. From-product / import: seed from evidence; skip polish interview. |
| Compose | Compose (`refs/planning/contracts.md`) → [compose-prose.md](compose-prose.md); Gate 3 static |
| Exit | Gate 6 → Gate 7 → freeze **only if** `maturity ≠ code-extraction`. After **BRD** pass with draft+ maturity → SKILL `freeze-handoff` (step 5). From-product / import: stop after compose (or landing) + contradiction drain. |

Stop / resume: SKILL step 3 Stop bullet. Resume that shapes `code-extraction` docs promotes maturity → `draft` then re-enters normal gates.

## Per-level completion gates

| Gate | Owner | Done when |
|------|-------|-----------|
| 1 Section coverage | this file | Every required section has a resolved fact or explicit assumption `blocking: false` |
| 2 Goal anchor | [goal-anchor.md](goal-anchor.md) | Disambiguation protocol complete; **Standing self-challenge (auto-reflection)** at level transitions; no blocking unclear/ambiguous input |
| 3 Inheritance integrity | `refs/planning/success-criteria.md` | Static script + judgment list |
| 4 Compose acceptance | [compose-prose.md](compose-prose.md) | Compose ok/accepted partial **and** humanize claim check passed |
| 5 Proactivity | [proactivity.md](proactivity.md) | `standard`/`deep` discovery-time stop |
| 6 Stage-exit | [blind-spots.md](blind-spots.md) | ES/MRD/BRD row only (`in_scope` + `inherit_check`) — smells tier, not `--challenge` |
| 7 Viability | [expert-panel.md](expert-panel.md) | Binding at ES/MRD; advisory at BRD |

## Freeze and remap

| Event | Rule |
|-------|------|
| First compose of a level | Dense sibling IDs. Frontmatter `doc_rev: "?"`. From-product / import: also `maturity: code-extraction` (extraction draft). |
| Cascade gates pass | Add level to `frozen_levels` **only if** maturity ≠ `code-extraction`. Mint `status.yaml` per `refs/planning/baselines.md`. Mechanical mint does **not** wait on challenge-clean. Skill **auto-suggest** freeze/Plan Next Up waits on standard-clear or risk-accept (`refs/planning/challenge-layers.md`). |
| BRD gates pass (`proceed` / `proceed-with-conditions`) | SKILL step 5 (`freeze-handoff`) — [business-case-handoff.md](business-case-handoff.md). Blocked while any stem is `code-extraction`. |
| Gate 7 `hold` / `pivot` / `kill` | Do **not** mint `discovery_complete`. Follow [business-case-handoff.md](business-case-handoff.md) / expert-panel ladder. |
| Later insert on frozen level | Append next integer. |
| Explicit re-compose of frozen level | Allowed; humanize via rewrite path; remap children. |
| `--resume` | Continue from `item_registry` / checkpoint. Promote `code-extraction` → `draft` on continue-shape. |
| `--change` | Section + target; skill classifies patch vs redirect; obligation break → dirty + downstream impact. |

## Advancing vs stopping

| Condition | Action |
|-----------|--------|
| All gates pass; queue empty; maturity ≠ `code-extraction`; **and** auto-reflection clear; **and** standard challenge clear **or** risk-accept for load-bearing stems | Skill may **auto-suggest** freeze; mint docs patch; advance (or SKILL `freeze-handoff` after BRD) |
| Smell / gates-clean alone | **Anti-trigger:** not freeze-suggest-ready — run standard challenge or risk-accept |
| Open quality debt, user says freeze | **Quality veto** — refuse unless risk-accept AskQuestion → `dirty-accepted` |
| From-product / import done; contradictions drained/held | Stop at `code-extraction` — no freeze |
| Pending clarifications / gate gaps | Surface question → re-discover / re-compose |
| Gate 7 `hold` / `pivot` / `kill` | Verdict ladder — no discovery_complete |
| Open re-decision queue | Drain before freeze |
| Upstream cannot support goal | Backward-chain challenge (MRD↔ES, BRD↔MRD) — do not bury as HOLD. Stale upstream wording that a founder statement or the record already corrects → fix in the absorb batch (`refs/planning/challenge-layers.md` ladder step 5) |
| User pause | SKILL step 3 Stop — checkpoint; skip pre-save |

Next Up close habits: `refs/planning/progress.md`. Process-ownership: [`INTENT.md`](../../../INTENT.md) UX.

## Session state

Persist schema: `refs/planning/output-formats.md`. Skill updates `level_facts`, `item_registry`, `frozen_levels`, `project_posture`, `from_product_evidence`, `viability[]`, `note_sessions`, `discovery_complete`, `composed_docs`. Compose writes draft cascade docs + `items.json`; skill finalizes prose via [compose-prose.md](compose-prose.md). Skill writes ledger, status, and `business-case.yaml`.
