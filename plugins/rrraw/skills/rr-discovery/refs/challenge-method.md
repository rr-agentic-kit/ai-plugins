# challenge-method

**Owner:** Discovery devil's-advocate method — pre-mortem plus strategy red-team — for the challenge agent and deep-chain challenge pass.

**Load when:** `--challenge` / `--review` on discovery stems (`executive-summary`, `mrd`, `brd`), or `depth: deep` appends challenge after cascade compose. The **discovery challenge agent loads this ref**. Plan/PRD challenge keeps its own allowlist; do not apply PRD failure-mode lenses here unless the target doc is in scope.

**Layers:** `refs/planning/challenge-layers.md`. Bare `--challenge` = **standard** (relevant load-bearing claims). `--challenge deep` = exhaustive. Auto-reflection / Gate 6 smells are **not** this pass. Do **not** call user `--challenge` “the deep pass.”

**Complements:** Blind-spot taxonomy in [blind-spots.md](blind-spots.md) (category scan). This ref owns **how** to attack strategy and kill criteria — not the full taxonomy table.

**Does not:** auto-unfreeze, mint versions, invent TAM, or rewrite cascade docs without skill compose. Findings persist as `_state/{stem}.challenge.report.md`; skill stamps `status.yaml` challenge attestation (`refs/planning/baselines.md`).

## Depth modes

| Mode | How selected | Coverage | Attestation when clean |
|------|--------------|----------|------------------------|
| **standard** | `--challenge` / `--review` default; skill pre-freeze suggest | All **relevant** load-bearing claims (premises, segment, metric teeth, kill criteria) | `clean-shallow` (`depth: shallow`) |
| **deep** | Explicit `deep` / `--challenge deep` / discover `depth: deep` chain | Every detail / exhaustive | `clean-deep` (`depth: deep`) |

## Pre-mortem

Assume the venture / initiative **failed** 12–24 months out. Work backward:

1. List failure narratives (specific, causal — not "execution risk").
2. Classify each failure mode (below).
3. Rank by **impact × likelihood × cheapness-to-test**.
4. Attach evidence bars / timeboxes that would have caught it.

### Tigers / Paper-Tigers / Elephants

| Class | Meaning | Disposition |
|-------|---------|-------------|
| **Tigers** | Real, dangerous, under-attended | Must mitigate, experiment, or change verdict |
| **Paper-Tigers** | Feels scary; weak evidence or cheaply falsifiable | Test cheaply or demote; do not let them dominate |
| **Elephants** | Obvious risks everyone avoids naming | Surface explicitly; force AskQuestion or ledger decision |

Every Tiger needs a named owner disposition: experiment, constraint, non-goal, pivot, or kill-criteria link. Paper-Tigers without a cheap test stay demoted — do not inflate into Gate 7.

## Strategy red-team

**Steelman, then attack.**

1. **Steelman** the current strategy in one short paragraph (fair best case — no strawman).
2. **Attack** along: segment choice, switching trigger, cost position, defensibility (Can't/Won't), GTM reachability, premises, metric teeth.
3. **Rank** attacks by impact × likelihood × cheapness-to-test (same scoring as pre-mortem).
4. Prefer attacks that flip `viability_verdict` or a Must objective — not editorial nitpicks.

Seat pressure may reuse expert-panel personas ([expert-panel.md](expert-panel.md)); challenge agent does not re-run full Gate 7 unless findings are premise-critical — then escalate to skill for re-sit.

Standard may stop after relevant load-bearing claims. Deep continues until exhaustive coverage of attack surfaces **within discovery scope** — the target level's `defer` column still binds ([blind-spots.md](blind-spots.md) Challenge rules).

## Clarification probe

Before emitting each `clarifications_needed[]` entry or founder-question recommendation (standard and deep):

1. Does the answer change ES / MRD / BRD content at **business level** (why, what, who decides, gates, Musts)?
2. Can **only the project owner** answer it (not another team, not the record)?
3. Is the record silent (session-state `decisions[]` / `assumptions[]`, raw-history, decision-ledger, sibling stems)?

All yes → clarification. Otherwise no clarification: delivery-level detail → `park_notes` finding (`fix_level: prd`, `target_artifact: notes`); owned by another team → named-dependency hold (team + what they must decide); answered by the record → cite it.

## Timebox / kill criteria

For the top Tigers and top red-team attacks, require:

| Field | Rule |
|-------|------|
| **Evidence** | What observation would change our mind |
| **By when** | Date or milestone — not "someday" |
| **Flip** | Which verdict moves (`proceed` → `hold` / `pivot` / `kill`) |

If kill criteria cannot be stated → finding severity at least `high`; skill must park as `open_holds` or force AskQuestion before treating challenge as clean.

Align with L1 timebox language when present. Do not invent dates; `hold` on the timebox is allowed if explicit.

## Ranking formula (ordinal)

Score each finding 1–5 on impact, likelihood, cheapness-to-test (5 = cheapest). Prefer high impact × high likelihood × high cheapness for immediate experiments. Expensive tests on low-likelihood Paper-Tigers → defer.

## Report shape

Orchestrator persists `_state/{stem}.challenge.report.md` with frontmatter `depth`. Body must include:

1. Steelman paragraph
2. Pre-mortem table (Tiger / Paper-Tiger / Elephant + rank + disposition)
3. Red-team attacks ranked
4. Kill criteria / timeboxes
5. Mapping to blind-spot category ids when applicable
6. Residual accepts (user-accepted) vs open

Do not claim `clean-shallow` / `clean-deep` in the report body — skill stamps attestation only when findings are zero for that stem (`refs/planning/baselines.md`).

## Interaction with cascade

| Finding class | Skill action |
|---------------|--------------|
| Premise-critical | Escalate Gate 7 / re-decision queue |
| Doc gap | Re-compose affected level after user confirm |
| Metric decorative / missing kill criteria | Block discovery_complete until fixed or `open_holds` |
| Upstream mismatch | Backward-chain challenge (MRD↔ES, BRD↔MRD) — do not bury as HOLD |
| PRD-shaped detail | `park_notes` finding (`fix_level: prd`, `target_artifact: notes`) — out of discovery challenge scope; never a clarification or founder question |

## Done-when

- This ref loaded by challenge agent for discovery targets
- Mode honored (standard vs deep); attestation stamp matches
- Steelman present; classifications complete
- Top risks ranked; kill criteria stated or explicit `hold`
- Every clarification passes the Clarification probe; deferred-category hits are `park_notes` only
- Report path returned to skill for persist + attestation stamp

## Further reading

Techniques adapted from phuryn/pm-skills (MIT): pre-mortem Tigers/Paper-Tigers/Elephants, strategy red-team steelman-then-attack, cheapest-test ranking.
