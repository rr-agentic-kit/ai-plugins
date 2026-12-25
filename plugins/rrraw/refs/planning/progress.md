# progress

**Owner:** Skill-wide verifying phrases + close / Next Up habits that enforce [INTENT.md](../../INTENT.md) UX (user is not process-owner).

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
| Migrate an older layout | `layout migrate` |
| Freeze mint | `status.yaml` |
| Write `status.yaml` / `agent.plan.md` | those filenames as section names |
| Intake situate / absorb / challenge / select / mint / detail / ready | `intake situate`, `intake docs`, `intake challenge`, `intake select`, `intake mint`, `intake detail`, `intake ready` |

Section names are locked in [setup.md](setup.md). Do not paraphrase (`business dir` ≠ `business directory`).

## Next Up / close (process-ownership)

Skill owns the close offer. User supplies product judgment and **risk acceptance**, not ceremony memory.

| Rule | |
|------|--|
| No skip-incentivize | Do not frame “move on” / “skip challenge” as the happy path to freeze |
| Freeze auto-suggest | Only after **standard** challenge clear (or risk-accept) for the freeze unit — [challenge-layers.md](challenge-layers.md) |
| Smell-clean alone | Never the freeze Next-Up |
| Open queues | When `checkpoint.pending_clarifications` is non-empty **or** open challenge findings await absorb → Next Up = drain Qs / remediations (cheaper-first ladder), **not** challenge / re-attest — [challenge-layers.md](challenge-layers.md) |
| Close-challenges NL | NL “close open challenges” / “ask until challenges close” → Next Up = drain dirty `challenge.*` stems + pending (cheaper-first). **Anti-trigger:** forbid inventing a standing/spine redesign under that ask — Plan [input-resolution.md](../../skills/rr-requirements/refs/input-resolution.md) NL |
| No re-ensure | Next Up and end-of-turn summaries list only **new or changed** open items. Do not repeat an unchanged open list or re-ask a settled item (ladder steps 2 and 4 in [challenge-layers.md](challenge-layers.md)). Unanswered sub-parts of a partial answer stay silent holds (founder-question step in [challenge-layers.md](challenge-layers.md)). **End-of-turn probe:** each listed open item is (a) in the current phase's scope (Discover: passes the Clarification probe in [challenge-method.md](../../skills/rr-discovery/refs/challenge-method.md)) **and** (b) new or changed — else omit it |
| Status NL | Discover “what's left / missing / where are we / status” → status report only ([input-resolution.md](../../skills/rr-discovery/refs/input-resolution.md) § Status report) — no compose, no challenge; delivery holds as one pointer line |
| QPC ≠ challenge | Answering a `questions_per_cycle` batch never makes challenge the Next Up by itself |
| Advance without finishing | Allowed when solid subset is load-bearing-stable; skill drives downstream impact on upstream change |
| Risk-accept | Concrete AskQuestion → stamp `dirty-accepted` on named stems; record reasoning |
| Quality veto | Refuse freeze-by-say-so over open quality debt without risk-accept |

Discover Next Up after BRD freeze → Plan. Plan Next Up after slice freeze → `rr-planner` (How). How Next Up → `rr-builder` when its check passes; when an `open` decision blocks a task, `rr-planner --decisions`, then `rr-planner --prepare`. Mid-chain: goal-likelihood / challenge / reopen work — not freeze-by-default. When open queues block challenge, offer drain first; challenge only after the pre-Task probe passes.

## Intake pipeline Next Up

Shared stages: [intake.md](intake.md). AskQuestion options = **legal pipeline moves only** (never “skip to code”).

| Stage / block | Phrase / section | Next Up |
|---------------|------------------|---------|
| Situate | `intake situate` | Report match class + first blocking stage |
| Docs gap (2) | `intake docs` | rr-requirements absorb / `--intake` |
| Cohesion / Discover-arch drift (3) | `intake challenge` | Plan challenge / Discover reopen / baselines Ask / risk-accept — **block code** |
| Select / slice (4) | `intake select` | Thin select or rr-requirements select |
| No task (5) | `intake mint` | **rr-planner** mints after 2–4 PASS: `rr-planner --feature` / `--adhoc`, or through `rr-builder` with the same flag |
| Thin task (6) | `intake detail` | The same: **rr-planner** writes the missing sections |
| Ready (1–6 PASS) | `intake ready` | **`rr-builder --feature`** (default) or **`--adhoc`** (urgent) or orchestrate `--task`/`--step` |
| rr-requirements intake done | — | By `skills/rr-requirements/refs/intake-absorb.md` § Next Up: nothing to build (next cut, docs-only), **rr-planner**, or **rr-builder** `--feature` / `--adhoc` — rr-requirements never codes |
| Stage-3 block in `rr-planner --intake` | — | Peer-invoke rr-requirements/rr-discovery SKILL; resume only after return |
| Stage 2–4 open in `--feature` / `--adhoc` (rr-planner or rr-builder) | — | Stop: `rr-requirements --intake`, or its challenge / `rr-discovery` for stage 3 |

**Anti-triggers on close:** do not offer “code now” while stages 2–6 incomplete on rr; do not frame obligation-only task body as substitute for docs absorb.
