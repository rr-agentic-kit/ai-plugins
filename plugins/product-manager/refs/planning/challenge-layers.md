# challenge-layers

**Owner:** Shared challenge tier contract for Discover and Plan — what runs always, what `--challenge` means, when freeze may be auto-suggested.

**Load when:** Every resolve that may advance, freeze-suggest, or run `--challenge` / `--challenge deep`. Skill writers stamp attestation per [baselines.md](baselines.md).

**Plugin UX SoT:** user is not process-owner — close habits in [progress.md](progress.md). This file is **runtime enforcement** — tiers, auto-close, freeze-suggest precondition.

**Does not:** Replace smells with challenge. Does not invent a report format for auto-reflection. Does not make challenge attestation a validator FAIL.

## Layers

| Layer | Trigger | Coverage | Report | Auto-close |
|-------|---------|----------|--------|------------|
| **Auto-reflection** | Every phase transition / sub-section (constant, like smells) | Goal-serve + obvious divergence | One-line / session reflection — **no** formal report | Allowed when alternatives unlikely; record reasoning |
| **Smells** | Always-on checkers (Plan `req-smell` + Discover equivalents + goal-critical auto checks) | Most critical, fast | Inline / gate table | Same |
| **`--challenge`** (standard) | User flag **or** skill stage-exit / pre-freeze suggest | All **relevant** load-bearing claims | Full `{stem}.challenge.report.md` | Same; founder question when ≥2 plausible alternatives (delivery per effective mode) |
| **`--challenge deep`** | Explicit `deep` | Every detail / exhaustive | Full report + deeper attestation | Same |

```mermaid
flowchart TD
  AutoReflect[Auto-reflection continuous] --> Smells[Smells auto goal-critical]
  Smells --> Standard["--challenge standard"]
  Standard --> Deep["--challenge deep"]
  Standard -->|clean or risk-accept| FreezeSuggest[Skill may auto-suggest freeze]
  Deep -->|optional rigor| FreezeSuggest
  AutoReflect -.->|never stops| Working[Any phase work]
```

Smell-clean ≠ challenged. Auto-reflection ≠ `--challenge`. User `--challenge` is **standard** unless `deep` is explicit — never call bare `--challenge` “the deep pass.”

## Mode ↔ attestation map

Keep status enums stable for validators. Modes map in docs:

| Challenge mode | `status.yaml` `depth` | Clean stamp when zero open findings |
|----------------|----------------------|-------------------------------------|
| **standard** (`--challenge`) | `shallow` (legacy name = standard scan) | `clean-shallow` |
| **deep** (`--challenge deep`) | `deep` | `clean-deep` |

Legacy helper stamps may write `clean` — treat as standard-clear for freeze-suggest until rewritten. Risk-accept stamp: `dirty-accepted` after AskQuestion (this digest only).

## Assumption auto-close

If only one alternative is above “unlikely,” skill may close with recorded reasoning. If two or more remain plausible → founder question required (delivery per **effective** `question_mode`). Never silent-pick among peers. Applies to both Discover and Plan.

**Post-report probe:** After a challenge report persists and the record search (ladder step 2) leaves it open, if a finding offers ≥2 plausible remediations (A\|B\|C table or peer alternatives) → surface ≤ `preferences.questions_per_cycle` per address cycle **before absorb** — delivery per **effective** `question_mode` (see below). Never silent-apply the agent-preferred letter, then re-attest. Re-attest only after the absorb batch for that stem.

**Delivery (post-report + cheaper-first step 4):** Honor **effective** `payload.question_mode` — not hardcoded `AskQuestion`.

| Effective mode | Surface |
|----------------|---------|
| `ask` | `AskQuestion` |
| `text` | Inline chat — full context, recommendation, numbered/bulleted options |
| `auto` | Per-question heuristic ([goal-anchor.md](../../skills/pm-planner/refs/goal-anchor.md) § Question patterns): long question (>~120 chars) and/or long option label (>~60 chars) and/or ≥3 substantive options → **text**; short confirm / yes-no / ≤3 terse single-select → **AskQuestion**; multi-paragraph remediation fork → **text** always |

Record chosen `delivery` on each clarification and raw-history turn.

## Stop-rule: no challenge while queues are open

Do **not** run `--challenge` / re-attest / challenge `Task` while either is true:

1. `checkpoint.pending_clarifications` is non-empty, **or**
2. Open challenge findings await absorb (worklist still has addressable items)

`questions_per_cycle` does not override this — answering a QPC batch is not a challenge trigger ([output-formats.md](output-formats.md)).

## Cheaper-first ladder (before challenge Task)

Before spawning a challenge `Task`, drain the open set in this order:

1. **Auto-close** — assumption auto-close when only one plausible alternative
2. **Record search** — before any question, search for the answer already on disk: `raw-history/`, session-state `decisions[]` / `assumptions[]`, `decision-ledger.yaml` evidence and rationales, the other ES / MRD / BRD stems, the constitution / feature briefs, and `docs/pm/eng-handoff.md` (parked engineering questions — never treat them as answered). The record answers it → absorb with a citation (decision `source: record` + pointer) and ask nothing. The record is silent or conflicts with itself → continue. A founder statement that conflicts with the record wins; update the record.
3. **Reword** — clarify / tighten without a new AskQuestion when the gap is wording
4. **Founder question** — only what steps 1–3 left open; ≤ `preferences.questions_per_cycle` per address cycle; delivery per **effective** `question_mode` (post-report table above — not hardcoded `AskQuestion`). Each question names what the record search found (`record searched: <sources> — silent | conflicting`). A stated founder answer is final — never re-confirm it or re-ask it later without new evidence. **Partial answer:** sub-parts the founder left unanswered become holds (or are parked per note-sessions) **silently** — never re-prompt or re-list them in later open lists unless new evidence appears or the item is a mechanical freeze blocker. If the user later volunteers the missing part, record it; do not prompt for it.
5. **Absorb batch** — apply remediations from answers / record hits / auto-closes into docs. **Batch:** multi-doc → parallel mutators / compose `Task`; session-state via `scripts/session_state.sh` only (**read-budget:** never full-file `Read` of `session-state.json`). When an answer or record hit corrects a fact, grep the corrected term across **all** stems and `docs/pm/eng-handoff.md`, fix stale wording in the same batch, and log one decision — ask only when the fix needs a fact the record lacks. **Wording-only absorb** (no item added, removed, or re-parented): inline `Edit` of `{stem}.md`, mirror any changed title into `items.json`, then `sh scripts/validate_planning.sh --sync-status <phase-dir>` ([baselines.md](baselines.md)); anything that adds, removes, or re-parents items → compose `Task`.
6. **Then** — one challenge pass (standard or deep as resolved)

### Pre-Task probe

Before challenge `Task`: open founder questions = 0 **and** remediation batch applied **and** `status.yaml` digests + (when present) `slice.requirement_ids` match live files / `slice-brief.yaml` `selected_items` ([baselines.md](baselines.md) pre-challenge sync)? If no → do not spawn challenge; Next Up = drain Qs / remediations / sync ([progress.md](progress.md)).

## Convergence (re-attest rules)

- **Blocking = medium or above.** `low` findings are parked in the report under **Parked (low)** and never block `clean-shallow`. Do not edit normative text to absorb a low finding unless the edit is a pure deletion or typo; absorb edits for lows are what seed regressions.
- **Absorb-regression probe (ladder step 5):** before persisting an absorb edit, check the new sentence against the contradiction peers the finding named (and any sibling clause that states the same rule). A conflict means rewrite the edit or raise a founder question; do not persist it.
- **Round cap:** after 2 re-attests on one stem, if only `carried` or medium findings remain that no founder fork resolves, stop re-attesting and surface risk-accept (delivery per effective `question_mode`) naming the open items. Never start a third pass by default.

## Freeze suggest (skill policy)

**Mint freeze** mechanical gates stay in [baselines.md](baselines.md) (independent of attestation for the validator).

**Skill may auto-suggest freeze** only when:

1. Mechanical Fail-freeze / handoff conditions pass (or explicit hold where allowed), **and**
2. Load-bearing stems for this freeze unit are **standard-clear** (`clean-shallow` / legacy `clean`) **or** user completed **risk-accept** AskQuestion → `dirty-accepted`, **and**
3. Auto-reflection / standing red flags / upstream reopen do not block (skill-local refs)

Deep is optional rigor — never required for freeze-suggest. Smell-clean alone never unlocks freeze-suggest.

**Quality veto:** Refuse freeze-by-user-say-so over open quality debt without risk-accept. Do not incentivize skip in Next Up.

## Work advance vs freeze mint

| Move | Rule |
|------|------|
| **Work advance** on draft upstream | Allowed when skill judges the **cited solid subset** load-bearing-stable |
| Upstream change after advance | Skill auto-marks downstream impact and drives review — user does not remember to re-check |
| **Mint** frozen child / handoff | Full parent freeze still required (`PARENT_UNFROZEN`) |

## Dogfood scope filter

When slice / session posture is **dogfood** (minimum usable demo — not full MVP or external-pattern slice):

| Fork class | Plan action |
|------------|-------------|
| **Demo-blocking** | Surface for founder decision (delivery per effective `question_mode`) |
| **Volume / edge** (scale, rare race, exhaustive matrix) | **Auto-defer** — no `pending_clarifications` queue entry; note in challenge report as **Deferred (later phase)** |
| **Cheap future hook** (product decision can wait for a later slice) | **Auto-defer** with report note as **Future-ready** — not blocking Plan Q&A |
| **PRD altitude misfile** (implementation wording in PRD text) | **Auto-fix** by rewording to the user-observable property (park the implementation concern in `docs/pm/eng-handoff.md` when it matters); not a fork, not queued, no extra pass |

Under dogfood, post-report probe **does not queue** volume/edge forks — auto-defer with report note regardless of delivery mode. Demo-blocking forks still surface per effective mode.

Judgment signals: user stated dogfood / demo slice / “minimum usable”; `slice-brief.yaml` `why` or session notes cite demo scope; standing constitution marks dogfood posture.

## Backward-chain

When the current level cannot support the real goal given parents, challenge **upstream** — do not bury as HOLD. When the cause is stale upstream wording that a founder statement or the record already corrects, fix it in the absorb batch (ladder step 5) instead of raising a finding or asking. Discover: MRD↔ES, BRD↔MRD. Plan: Plan→Discover reopen. Detail in skill `goal-anchor` / `cascade`.

## Done-when

- Orchestrator distinguishes all four layers; does not treat smells or auto-reflection as `--challenge`
- Freeze auto-suggest respects standard-clear or risk-accept
- Attestation stamps match the mode map above
- No challenge `Task` while `pending_clarifications` or open findings await absorb; cheaper-first ladder + pre-Task probe pass first
- No founder question the record already answers; no re-confirm of a stated founder answer (ladder steps 2 and 4)
- Unanswered sub-parts of a partial answer held silently — not re-surfaced without new evidence or a mechanical freeze blocker (founder-question step)
- Post-report ≥2 alternatives → founder question before absorb (delivery per effective `question_mode`); never silent-pick among peers
- Dogfood: volume/edge forks auto-deferred with report note — not queued
- Pre-challenge: digests + slice `requirement_ids` synced to live files
- QPC never treated as challenge cadence
- Re-attest is verify-mode; lows parked; absorb-regression probe run; round cap honored
