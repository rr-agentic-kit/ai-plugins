# Shared planning refs

**Single SoT package** for `pm-discovery` (Discover) → `pm-planner` (Plan). Flow skills load these paths directly — **no** `skills/*/refs/baselines.md` (or other version-law) stubs.

| Ref | Role |
|-----|------|
| [baselines.md](baselines.md) | **Version law** — track, docs patch, per-doc rev/pins, freeze / slice freeze, unfreeze, open-next, rejected patterns |
| [challenge-layers.md](challenge-layers.md) | Challenge tiers, freeze-suggest, risk-accept, solid-subset advance |
| [setup.md](setup.md) | `--setup` bootstrap of `docs/pm/` (no host CI wire); plugin-runtime `validate_planning` |
| [output-formats.md](output-formats.md) | Layout, status, `business-case.yaml`, `slice-brief.yaml`, parking (`eng-handoff.md`), session checkpoint |
| [project-lexicon.md](project-lexicon.md) | Host `docs/GLOSSARY.md` + `ACRONYMS.md` silent harvest |
| [agent-config.md](agent-config.md) / [agent.plan.md](agent.plan.md) | Injection + tripwire template |
| [contracts.md](contracts.md) | Task agent contracts |
| [success-criteria.md](success-criteria.md) | Static + judgment gates |
| [decision-ledger.md](decision-ledger.md) | Rationale / evidence ledger |
| [progress.md](progress.md) | Verifying phrases + Next Up / risk-accept close |
| [intake.md](intake.md) | Shared situate + absorb pipeline (stages 1–4) for `pm-planner --intake` |
| [doc-standards/](doc-standards/) | Item schema (identity — not SemVer), dual-audience reading contract |

Plugin Spec (process-ownership UX): [`INTENT.md`](../../INTENT.md).

## Versioning ownership

**One version law file:** [baselines.md](baselines.md). Both flow skills load it. Helpers must not.

| Consumer | Loads versioning? | Why |
|----------|-------------------|-----|
| **pm-discovery** (flow) | Yes | Freeze, `--change`, open-next, mint |
| **pm-planner** (flow) | Yes | Slice freeze, pins across dirs, open-next |
| Compose / challenge / research planning agents | Pins/rev **read-only**; skill mints | Agents do not write `status.yaml` |
| **humanizer:humanizer** | **No** | Prose pass only |

Rules:

- Flow skill README / SKILL Shared-refs tables name `refs/planning/baselines.md` once (link, don’t restate).
- Helpers must not gain version steps, unlock gates, or mint language.
- `docs/pm/agent.plan.md` is a **tripwire only** — refuse non-patch work; route to a flow skill. Does not classify or mint.
