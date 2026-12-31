# Test-endless agent index

**Purpose:** Map `Task` `subagent_type` to agent files. Model classes: `refs/agent-model-classes.md` at plugin root. Paths relative to **rrraw** `PLUGIN_ROOT`.

| `subagent_type` | Agent file | `STAGE` | Model class | Role |
|-----------------|------------|---------|-------------|------|
| `test-endless-toolchain` | `agents/test-endless/test-endless-toolchain.md` | `toolchain` | `tool` | `build` + `test:coverage` (gateway) or `build` + `test` (verify) |
| `test-endless-assess` | `agents/test-endless/test-endless-assess.md` | `assess` | `executor` | Write `tra-*.md`, `COUNTS:` |
| `test-endless-plan` | `agents/test-endless/test-endless-plan.md` | `plan` | `expert` | Write `trp-*.md` work-packs |
| `test-endless-fix` | `agents/test-endless/test-endless-fix.md` | `fix` | `expert` | Execute one pack; JSON `{success}` |

Each leaf `Task` sets `model` per **Model class** column. Each agent loads only paths from **`leaf-contract.md`** and its own **Load first** section — all under **rrraw** `PLUGIN_ROOT`.