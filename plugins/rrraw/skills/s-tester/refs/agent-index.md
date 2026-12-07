# agent-index

**Owner:** Phase executor paths and Task spawn for **s-tester**. Model classes: `refs/agent-model-classes.md` at plugin root.

## Executors (`generalPurpose` + Caller Load)

Orchestrator **`Read`**s the executor file, then **`Task`** with `subagent_type: generalPurpose`, `model` from **Model class** below, and `PhaseInput` per [contracts.md](contracts.md).

| Phase | Executor path | Model class | Role |
|-------|---------------|-------------|------|
| init-discovery | `skills/s-tester/refs/executors/init-discovery.md` | `author` | Stack discovery, CLAUDE.md patch |
| assess | `skills/s-tester/refs/executors/assess.md` | `judge` | Exhaustive quality scoring |
| identify-missing | `skills/s-tester/refs/executors/identify-missing.md` | `judge` | Gap inventory + excluded routing |
| plan | `skills/s-tester/refs/executors/plan.md` | `judge` | maintain / exclude / add steps |
| write | `skills/s-tester/refs/executors/write.md` | `author` | Test edits + coverage_exclude + verify |
| fix | `skills/s-tester/refs/executors/fix.md` | `author` | Repair broken tests |
| migrate | `skills/s-tester/refs/executors/migrate.md` | `author` | Framework migration |
| flaky | `skills/s-tester/refs/executors/flaky.md` | `judge` | Flaky triage |
| debug | `skills/s-tester/refs/executors/debug.md` | `judge` | Failing test diagnosis |
| perf-audit | `skills/s-tester/refs/executors/perf-audit.md` | `judge` | Suite performance hotspots |

Chain phase names (`verify`, etc.) are orchestrator-owned gates in [determinism.md](determinism.md) — not separate executors.