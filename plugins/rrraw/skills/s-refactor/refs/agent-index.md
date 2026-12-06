# Refactor agent index

**Purpose:** Map `Task` `subagent_type` to catalog agent files. Model classes: `refs/agent-model-classes.md` at plugin root. Paths relative to **rrraw** `PLUGIN_ROOT`.

| `subagent_type` | Agent file | `STAGE` | Model class | Role |
|-----------------|------------|---------|-------------|------|
| `refactor-collector` | `agents/refactor/collector.md` | `assess` | `judge` | JSON findings only; no source edits |

Fix execution is **inline** — orchestrator **`Read`**s `skills/s-refactor/refs/executors/fix.md`; **no row** in this table (`author` class, not a `Task`).

Each agent loads only paths from **`leaf-contract.md`** and its own **Load first** section — all under **rrraw** `PLUGIN_ROOT`.

**Collector `Task`:** `subagent_type: refactor-collector`, `model` = `judge`, prompt = Caller Load from `agents/refactor/collector.md` + envelope in **`refs/leaf-contract.md`**.