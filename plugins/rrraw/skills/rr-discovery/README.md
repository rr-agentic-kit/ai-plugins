# rr-discovery

The **Why** phase, called Discover: is a venture or an internal bet worth building? This page is for people; at runtime the skill reads [SKILL.md](SKILL.md) and [refs/](refs/).

## Why

Before anyone names features, this skill checks whether the product, a venture or an internal one, should exist: problem, market, viability, beachhead. The result is frozen into a compact `business-case.yaml`, so that `rr-requirements` can start from it without running Discover again.

## What

Owns the project posture, optional ideation, the cascade `executive-summary` → `mrd` → `brd`, writing those documents from existing code, challenge (pre-mortem and red-team), and the handoff file. Compose and challenge run as `Task` agents. A cascade `.md` is saved only after `compose-prose` has run it through `humanizer:humanizer`.

**Out of scope:** PRD, RICE, stories, research reports, launch calendars and architecture.

## Actions

| id | outcome | pick when |
|----|---------|-----------|
| `setup` | The `docs/` framework, and the line in your agent file that loads `docs/rr/agent.plan.md` | Create or repair only |
| `discover` | The cascade up to the BRD, frozen, with the handoff | You start or continue Discover as an interview |
| `from-code` | ES→MRD→BRD written from the code, marked `code-extraction` | The product exists. It cannot be frozen until it is shaped into a `draft` |
| `change` | A change in a frozen ES, MRD or BRD | `--change` + section + target |
| `status` | A read-only report: what is frozen, what blocks the freeze, open questions | You ask where discovery stands, in plain words |
| `challenge` | A pre-mortem and red-team report (**standard**; add `deep` for exhaustive) | Discover docs exist |

`--resume` is a **selector**: it continues from the last checkpoint and is no action of its own ([input-resolution.md](refs/input-resolution.md)).

## When

### Use when

- You want to prove a bet before a PRD exists (`--discover` / `--executive-summary` / `--mrd` / `--brd`)
- You want Discover docs for a product that is already built (`--from-code`)
- `docs/` has to be created or repaired (`--setup`). This does not start Discover and does **not** install planning checks in the CI of your repo
- You want to continue a paused session (`--resume`), or challenge ES, MRD or BRD (`--challenge`)

### Avoid when

- You need a PRD, research or a feature backlog → `rr-requirements`
- You need implementation, code review, tickets, analytics or CI, unless the goal is Discover docs from source
- You expect the Actions of your repo to validate planning docs. Only the plugin does that, when it runs

## Philosophy

- **Hard freeze.** `rr-requirements` refuses to start without a frozen BRD and a valid `business-case.yaml`. Docs marked `code-extraction` cannot be frozen.
- **Layered scrutiny.** Auto-reflection comes first, then smells, `--challenge` (standard) and `--challenge deep` (`refs/planning/challenge-layers.md`). Passing the smell checks does not count as challenged.
- **No fabricated TAM.** `hold` or `vague` is better than fake precision, also when the docs are written from code.
- **Humanize.** Cascade prose goes through the humanizer; machine files do not.
- **Later topics are parked.** Features, RICE and launch calendars go to the requirements phase or into notes.
- **Backward-chain.** When the MRD or BRD cannot support the goal given its parents, the parent is challenged (MRD↔ES, BRD↔MRD). The gap is not buried as a HOLD.

## UX

The skill owns the process, not the user: [plugin INTENT.md](../../INTENT.md) UX. What follows is specific to this skill.

### Invoke

Flags (`--setup` / `--discover` / `--from-code` / `--challenge` / `--challenge deep` / …) or a clear request in words. Without either it never starts Discover over again.

### Intake

It looks at the status first: the summary, then the `status.yaml` of the area and the session state, read **through** `scripts/session_state.sh view`. The request is settled before the cascade starts. `--from-code` reads the code under `--input` or `PROJECT_ROOT`.

### Clarify

**In the interview** it asks, and does not invent, about a vague posture or domain, a binding panel `hold`, missing freeze fields, or a **risk-accept**.

**With `--from-code`** it asks only about contradictions, readings that exclude each other, and gaps that make the docs incoherent. It is no polish interview. `questions_per_cycle` limits the questions in both cases.

### Output

The cascade documents, and the handoff when the BRD is frozen. Documents written from code stay at `maturity: code-extraction` until they are shaped or resumed. Challenge reports come only from the standard and deep layers. Machine files skip the humanizer.

### Close

Session state and status are saved. The skill then offers one **Next Up** per `refs/planning/progress.md`. After the freeze that is `rr-requirements`, but only when the standard challenge is clear, or its risk accepted, for the documents that matter. After `--from-code` it is shaping or resuming (promote to `draft`), or `--challenge`. It does not offer skipping a step as the easy way.

## Technique refs

| Ref | Role |
|-----|------|
| [from-code](refs/from-code.md) | Reverse Discover from codebase |
| [ideation](refs/ideation.md) | Brainstorm, OST, assumptions, pretotype |
| [interview-method](refs/interview-method.md) | Mom Test + JTBD (on demand) |
| [strategy-lenses](refs/strategy-lenses.md) | Startup Canvas default; Lean/BMC/SWOT/VP on demand |
| [gtm-framing](refs/gtm-framing.md) | Beachhead, ICP, motion. Stops before launch |
| [challenge-method](refs/challenge-method.md) | Pre-mortem + strategy red-team |
| [business-case-handoff](refs/business-case-handoff.md) | Compact Plan handoff |
| [compose-prose](refs/compose-prose.md) | Humanize gate before cascade `.md` persist |

## Constraints

- **Invoke:** Manual `@rr-discovery` / slash (`disable-model-invocation: true`)
- **Gates:** BRD freeze, and the humanizer before a cascade `.md` is saved; no fabricated TAM; no freeze while `code-extraction`
- **Paths:** Relative to the plugin root, without `..`, in skill and ref markdown
- **Maintenance:** Fix only audit ids that FAIL, and keep the outcome of the skill as it is

## Notes

- **Version law:** `refs/planning/baselines.md`, loaded by `rr-discovery` and `rr-requirements`; there are no copies of it in a skill. Index: `refs/planning/README.md`
- Shared ledger, items and setup are in the plugin's `refs/planning/`
- What a call without flags does: [refs/input-resolution.md](refs/input-resolution.md)
- Technique refs above are in `skills/rr-discovery/refs/`
- `docs/rr/agent.plan.md` only guards the version fields. It refuses anything but a patch and points here or to `rr-requirements`
