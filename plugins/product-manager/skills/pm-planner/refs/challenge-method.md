# challenge-method

**Owner:** Plan **product challenge** — pre-mortem **and** assumption red-team — for PRD, constitution, feature briefs, and AC. Attacks hollow product decisions, missing UX-shape, and altitude misfile.

**Load when:** `--challenge` / `--review` on Plan targets (`prd`, `constitution`, feature briefs), stage-exit product-plan row, or `depth: deep` appends challenge. Challenge agent **must** load this ref for Plan targets (`refs/planning/contracts.md`).

**Layers:** `refs/planning/challenge-layers.md`. Bare `--challenge` = **standard** (relevant load-bearing claims). `--challenge deep` = exhaustive. Auto-reflection / smells are **not** this pass.

**Does not:** Re-litigate market/GTM/pricing. Does not auto-unfreeze. Does not challenge how features are built or how big they are — those are Engineering handoff (out of PM scope). Parent keeps **compact** `parent_summary` only — full report on disk. Does not full-load supporting corpus.

**Scoped load:** One target doc + named contradiction candidates — never a corpus dump.

**Complements:** [blind-spots.md](blind-spots.md) taxonomy. Discover stems use Discover `challenge-method.md` — do not mix.

**Standing self-challenge:** Continuous auto-reflection lives in [goal-anchor.md](goal-anchor.md) (phase transitions). When that reflex finds a load-bearing Discover-level mismatch, recommend scoped `--challenge` (standard) or Plan→Discover reopen — do not wait for the user to notice and ask. Do **not** call user `--challenge` “the deep pass.”

## Depth modes

| Mode | How selected | Coverage | Attestation when clean |
|------|--------------|----------|------------------------|
| **standard** | `--challenge` / `--review` default; skill pre-freeze suggest | All **relevant** load-bearing claims (constitution, feature briefs, AC, selection) | `clean-shallow` (`depth: shallow`) |
| **deep** | Explicit `deep` / `--challenge deep` | Every detail / exhaustive | `clean-deep` (`depth: deep`) |

Soft escalation (optional review Task) only on `deep` or heavy cull — `agents/planning/challenge.md`.

## Dual method (both offered)

### 1. Product pre-mortem

Assume the **slice shipped and failed to move the goal** (users did not adopt, churned, or hit a dead end). Work backward:

1. Failure narratives (specific, causal — not “execution risk”).
2. Classify Tiger / Paper-Tiger / Elephant.
3. Rank by **impact × likelihood × cheapness-to-test**.
4. Attach cheapest probes.

| Class | Meaning | Disposition |
|-------|---------|-------------|
| **Tigers** | Real, dangerous, under-attended | Mitigate, experiment, or change the product decision |
| **Paper-Tigers** | Scary; weak evidence or cheaply falsifiable | Test cheaply or demote |
| **Elephants** | Obvious risks people avoid naming | Surface; force AskQuestion or ledger decision |

### 2. Assumption red-team

**Steelman, then attack** load-bearing claims in PRD + constitution + feature briefs + AC:

1. Steelman the current product plan in one short paragraph.
2. Attack: persona fit, user-visible failure states, observability of AC, UX-shape gaps on UI-facing features, selection honesty (deferred rows kept? Effort engineering-sourced?), altitude misfile.
3. Rank attacks the same way.
4. Cap **3–5 kill-assumptions** — evidence × by-when × flip.

Standard may stop after relevant load-bearing claims. Deep continues until exhaustive coverage of the target surfaces below.

## Target surfaces

| Target | Look for |
|--------|----------|
| Constitution INDEX | Soft invariants, missing `Prevents`, technology content posing as INDEX, UX baseline as component catalog |
| Feature brief | Restated constitution, silent edit of accepted decision, missing rejections, missing user-visible states / UX-shape on UI-facing |
| WWAS AC | Vague verbs, loopholes, unobservable acceptance ([req-smell.md](req-smell.md)); AC written as test code |
| Selection / Effort | Slice that deleted deferred requirements; `_effort_:` without engineering provenance (`effort_unsourced`); **freeze-readiness theater** |
| Altitude misfile | Technology in PRD (technology names, file modes, env names, algorithms in leaves or AC): **reword to the property in the same pass and record it as applied; park the how-to in `docs/pm/eng-handoff.md`; never park it as a finding**; AC as tests; Plan inventing pixels |
| Grant / access axes | **Access-journey conflation** — invite / register-tenant / session login / SSO / connect mailbox collapsed into one access journey ([domain-routing.md](domain-routing.md)) |
| Nature expectations | **Missed nature expectations** — reflection owed vs what landed ([nature-expectation-packs.md](nature-expectation-packs.md)); not “table row unchecked.” Elicit gaps or kill-assumption |

## Re-attest (verify mode)

A re-attest follows an absorb batch on a stem that already has a challenge report. It is **verification, not a fresh sweep**:

1. Input is pinned by the skill, never freehand: `mode: reattest`, `prior_findings[]` (id, claim, severity, `doc_ref`), `changed_ranges[]` (lines edited since `scanned_digest`), and the named contradiction peers.
2. Return `prior_status[]` per prior id: `resolved` | `partial` | `open`, each with one line of evidence.
3. Scan only `changed_ranges[]` plus their named peers for **regressions** (new text contradicting a peer). Do not re-scan untouched text.
4. A finding in untouched, previously scanned text goes to `carried[]` and never blocks, unless severity is `high` or `critical`.
5. Stamp `clean-shallow` when no `prior_status` is `partial`/`open` at medium+ and no new medium+ regression exists. Round cap and parked lows: `refs/planning/challenge-layers.md` Convergence.

## Parent summary contract

Challenge agent returns full findings + report body for skill persist. Parent retains only:

- `parent_summary.verdict`
- top finding ids
- `kill_assumptions[]` (≤5)

Do not paste the full report into the sitting chat.

## Report shape

`{stem}.challenge.report.md` body includes: steelman, pre-mortem table, red-team ranks, kill-assumptions, blind-spot category mapping, residual accepts vs open. Frontmatter `depth` matches mode map above.

## Done-when

- Both methods available; at least one run unless user explicitly scopes to one
- Mode honored (standard vs deep); attestation stamp matches
- Missing user-visible states / UX-shape, unsourced Effort, and altitude misfile checked when applicable
- Access-journey conflation and missed nature expectations (reflection owed vs landed) probed when nature surfaces apply
- ≤5 kill-assumptions with cheapest probes
- Re-attest runs in verify mode (pinned input, `prior_status[]`, `carried[]`), not a fresh sweep
- `parent_summary` compact; full report on disk
