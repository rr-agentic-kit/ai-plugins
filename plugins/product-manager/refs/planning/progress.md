# progress

**Owner:** Skill-wide verifying phrases + close / Next Up habits that enforce the plugin UX contract (user is not process-owner).

**Load when:** Every invocation.

**Layer SoT:** [challenge-layers.md](challenge-layers.md). Version mint: [baselines.md](baselines.md).

## Phrases

Print before the work, then after:

```
verifying <section>
<section> is created
<section> is fixed
<section> was ok
<section> is failed
```

Fail → `<section> is failed`. Stop that section’s work; do not invent another success verb.

Map script TSV `created|fixed|ok|failed` → `is created` / `is fixed` / `was ok` / `is failed`.

## Where

| Path | Sections |
|------|----------|
| `--setup` | [setup.md](setup.md) list; TSV from `validate_planning.sh --setup` |
| Resolve rewrite | `cascade format` |
| Resolve `--sync-agent-config` | `agent.plan.md`, `root SoT load line` |
| Freeze mint | `status.yaml` |
| Write `status.yaml` / `agent.plan.md` | those filenames as section names |
| Intake situate / absorb / challenge / select | `intake situate`, `intake docs`, `intake challenge`, `intake select` |

Section names are locked in [setup.md](setup.md). Do not paraphrase (`plans dir` ≠ `plans directory`).

## Next Up / close (process-ownership)

Skill owns the close offer. User supplies product judgment and **risk acceptance**, not ceremony memory.

| Rule | |
|------|--|
| No skip-incentivize | Do not frame “move on” / “skip challenge” as the happy path to freeze |
| Freeze auto-suggest | Only after **standard** challenge clear (or risk-accept) for the freeze unit — [challenge-layers.md](challenge-layers.md) |
| Smell-clean alone | Never the freeze Next-Up |
| Open queues | When `checkpoint.pending_clarifications` is non-empty **or** open challenge findings await absorb → Next Up = drain Qs / remediations (cheaper-first ladder), **not** challenge / re-attest — [challenge-layers.md](challenge-layers.md) |
| Close-challenges NL | NL “close open challenges” / “ask until challenges close” → Next Up = drain dirty `challenge.*` stems + pending (cheaper-first). **Anti-trigger:** forbid inventing a standing-doc redesign sitting under that ask — Plan [input-resolution.md](../../skills/pm-planner/refs/input-resolution.md) NL |
| No re-ensure | Next Up and end-of-turn summaries list only **new or changed** open items. Do not repeat an unchanged open list or re-ask a settled item (ladder steps 2 and 4 in [challenge-layers.md](challenge-layers.md)). Unanswered sub-parts of a partial answer stay silent holds (founder-question step in [challenge-layers.md](challenge-layers.md)). **End-of-turn probe:** each listed open item is (a) in the current phase's scope (Discover: passes the Clarification probe in [challenge-method.md](../../skills/pm-discovery/refs/challenge-method.md)) **and** (b) new or changed — else omit it |
| Status NL | Discover “what's left / missing / where are we / status” → status report only ([input-resolution.md](../../skills/pm-discovery/refs/input-resolution.md) § Status report) — no compose, no challenge; delivery holds as one pointer line |
| QPC ≠ challenge | Answering a `questions_per_cycle` batch never makes challenge the Next Up by itself |
| Advance without finishing | Allowed when solid subset is load-bearing-stable; skill drives downstream impact on upstream change |
| Risk-accept | Concrete AskQuestion → stamp `dirty-accepted` on named stems; record reasoning |
| Quality veto | Refuse freeze-by-say-so over open quality debt without risk-accept |

Discover Next Up after BRD freeze → Plan. Plan Next Up after slice freeze → **hand the slice brief to engineering** (`slice-brief.md` + `slice-brief.yaml`); open `docs/pm/eng-handoff.md` questions travel with it. Mid-chain: goal-likelihood / challenge / reopen work — not freeze-by-default. When open queues block challenge, offer drain first; challenge only after the pre-Task probe passes.

## Intake pipeline Next Up

Shared stages: [intake.md](intake.md). AskQuestion options = **legal pipeline moves only**.

| Stage / block | Phrase / section | Next Up |
|---------------|------------------|---------|
| Situate | `intake situate` | Report match class + first blocking stage |
| Docs gap (2) | `intake docs` | Planner absorb / `--intake` |
| Cohesion / Discover drift (3) | `intake challenge` | Plan challenge / Discover reopen / baselines Ask / risk-accept |
| Select / slice (4) | `intake select` | Thin select or planner select |
| Intake done (1–4 PASS) | — | Engineering Effort request for newly selected items (`skills/pm-planner/refs/effort-request.md`), then slice freeze when ready |

**Anti-triggers on close:** do not offer anything past stage 4 as a PM move; do not present a selected item as ready for slice freeze while its Effort is unsourced.
