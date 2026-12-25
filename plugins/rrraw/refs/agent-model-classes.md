# Agent model classes

**Purpose:** Parent skills choose Task **`model`** by cognitive class — not by phase name proliferation. Paths relative to **rrraw** `PLUGIN_ROOT`.

**Rule:** Do **not** pin vendor-specific model IDs in catalog agent frontmatter. Map class → host’s best match at spawn time (high-reasoning for `judge`, coding for `author`, fast/cheap for `tool`).

## Classes

| Class | Work shape | Tool fence | Model intent | Catalog / executor examples |
|-------|------------|------------|--------------|------------------------------|
| `judge` | Score, challenge, research, gap inventory, assess-only | Read-heavy; prefer `readonly: true` on catalog judges that never edit product source | High reasoning; no codegen | `challenge`, `research`, `refactor-collector`, `test-endless-assess`, `test-endless-plan`; s-tester `assess`, `identify-missing`, `plan`, `perf-audit`, `debug`, `flaky` |
| `author` | Persist docs, write/fix tests, mutate source | Write/Edit allowed | Coding model | `compose`, `test-endless-fix`; s-tester `write`, `fix`, `migrate`, `init-discovery` |
| `tool` | Build/test commands, detection | Bash (+ Read); no product source edits | Fast/cheap | `test-endless-toolchain` |

## Task spawn (inline executors)

When the executor lives under `skills/<owner>/refs/executors/` (s-tester phases demoted from catalog):

| Field | Value |
|-------|--------|
| `subagent_type` | `generalPurpose` |
| `model` | Class from table above for this phase |
| `description` | Short phase label (e.g. `s-tester assess epoch 2`) |
| `prompt` | **`Read`** `skills/s-tester/refs/executors/<phase>.md` at `PLUGIN_ROOT`, then execute with `PhaseInput` JSON per `skills/s-tester/refs/contracts.md` |

## Task spawn (catalog agents)

When `subagent_type` matches a row in a skill’s `refs/agent-index.md`:

| Field | Value |
|-------|--------|
| `subagent_type` | Catalog name (e.g. `refactor-collector`, `compose`, `test-endless-assess`) |
| `model` | Class from table for that agent |
| `prompt` | Caller Load: agent file + envelope per skill `refs/leaf-contract.md` or `refs/planning/contracts.md` |

## Parent wiring

| Parent skill | Load this ref | Set `model` when spawning |
|--------------|---------------|---------------------------|
| `rr-discovery` | Before compose/challenge `Task` | `author` (compose), `judge` (challenge) |
| `rr-requirements` | Before compose/research/challenge `Task` | `author` (compose), `judge` (research, challenge) |
| `rr-planner` | Before research `Task` | `judge` (research) |
| `rr-builder` | Before the `Task` that has **rr-planner** plan one task (`--feature`, `--adhoc`) | `author` |
| `s-tester` | Before each phase `Task` | Per phase row in **Classes** (executors via `generalPurpose`) |
| `s-refactor` | Before collector `Task` | `judge` (`refactor-collector`) |
| `s-test-endless` | Before leaf `Task` | `judge` (assess, plan), `author` (fix), `tool` (toolchain) |