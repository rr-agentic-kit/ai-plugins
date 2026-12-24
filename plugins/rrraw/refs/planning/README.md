# Shared planning refs

The shared rules of the four phases: `rr-discovery`, `rr-requirements`, `rr-planner` and `rr-builder`. Skills load these paths directly. No skill keeps a copy of its own, such as `skills/*/refs/baselines.md`.

| Ref | Role |
|-----|------|
| [baselines.md](baselines.md) | **Version law**: track, docs/product patches, pins, unlock, ship ceremony, rejected patterns |
| [challenge-layers.md](challenge-layers.md) | Challenge tiers, freeze-suggest, risk-accept, solid-subset advance |
| [setup.md](setup.md) | `--setup` bootstrap of `docs/rr/` (no host CI wire); migration of older layouts; plugin-runtime `validate_planning` |
| [output-formats.md](output-formats.md) | Layout of `docs/rr/`, status files, handoff YAML shapes |
| [project-lexicon.md](project-lexicon.md) | Host `docs/GLOSSARY.md` + `ACRONYMS.md` silent harvest |
| [agent-config.md](agent-config.md) / [agent.plan.md](agent.plan.md) | Injection + tripwire template |
| [contracts.md](contracts.md) | Task agent contracts |
| [success-criteria.md](success-criteria.md) | Static + judgment gates |
| [decision-horizons.md](decision-horizons.md) | What to ask and when: decision classes, horizons, deciders, ask rule; the backlog `docs/rr/decisions.yaml` |
| [measurement.md](measurement.md) | From business metric to feature, KPI and event; the PRD Measurement section; `metrics.yaml`; rollout guardrails |
| [decision-ledger.md](decision-ledger.md) | Rationale / evidence ledger (why) |
| [progress.md](progress.md) | Verifying phrases + Next Up / risk-accept close |
| [intake.md](intake.md) | Shared situate + process pipeline (stages 1–7) for `--intake` / `--feature` / `--adhoc` preflight |
| [doc-standards/](doc-standards/) | Item schema (identity, not SemVer) |

Plugin Spec (process-ownership UX): [`INTENT.md`](../../INTENT.md).

## Versioning ownership

**One version law file:** [baselines.md](baselines.md). The skills that mint versions load it. Helpers and specialists must not.

| Consumer | Loads versioning? | Why |
|----------|-------------------|-----|
| **rr-discovery** (flow) | Yes | Freeze, `--change`, open-next, mint |
| **rr-requirements** (flow) | Yes | Slice freeze, pins across dirs, open-next |
| **rr-planner** (flow) | **No** | Plans inside the versions of the frozen slice; never mints |
| **rr-builder** (flow) | **No** | Builds and ships code. It does not mint the product patch: no skill does that today. The rules for it are in `baselines.md`, which leaves it to a future Execute step |
| Compose / challenge planning agents | Pins/rev **read-only**; skill mints | Agents do not write `status.yaml` |
| **humanizer:humanizer** | **No** | Prose pass only |
| **Git helpers** (if any) | **No** | Version control is not planning SemVer |
| **s-tester**, **s-test-endless** and the other specialists | **No** | They work beside the versions |

Rules:

- The README and the Shared-refs table of a skill that mints name `refs/planning/baselines.md` once, and link instead of restating it.
- Helpers must not gain version steps, unlock gates, or mint language.
- `docs/rr/agent.plan.md` is a **tripwire only**: it refuses non-patch work and routes to a flow skill. It does not classify or mint.
