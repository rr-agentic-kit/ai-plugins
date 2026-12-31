# Agent model classes

**Purpose:** Parent skills choose Task **`model`** by cognitive class — not by phase name proliferation. Paths relative to **rrraw** `PLUGIN_ROOT`.

**Rule:** Do **not** pin vendor-specific model IDs in catalog agent frontmatter. Map class → host’s best match + reasoning effort at spawn time (high-reasoning / `high` effort for `orchestrator` and `expert` — decoupled so they can diverge later — mid-level / `medium` effort for `executor`, fast/cheap / `medium` effort for `tool`).

## Classes

| Class | Work shape | Tool fence | Model intent | Effort | Catalog / executor examples |
|-------|------------|------------|--------------|--------|------------------------------|
| `orchestrator` | Long-horizon multi-task coordination: gates, cursor, ledger, dirty-tree gate, Task dispatch | Minimal context only: never reads app source, diffs, test/review/CI logs, or runs phase work inline | High reasoning (today; decoupled from `expert`) | `high` | `rr-builder` Task-run / slice parent orchestrator |
| `expert` | Build new code, plan & prepare tasks, compose specs/docs | Write/Edit allowed | High reasoning | `high` | `rr-builder` (`plan`, `build`, legacy `step`, `--feature`/`--adhoc` planner); `compose`, `test-endless-plan`, `test-endless-fix`; s-tester `plan`, `write`, `fix`, `migrate`, `init-discovery` |
| `executor` | Review, refactor, validate, UI walk/demo, CI fix escalation, challenge, research, assess, triage | Read-heavy or scoped Write/Edit; prefer `readonly: true` on catalog agents that never edit product source | Mid-level | `medium` | `rr-builder` (`refactor`, `review`, `task-validate`, `ux-validate`, `show`, `pr_validate` CI-fix escalation); `challenge`, `research`, `refactor-collector`, `test-endless-assess`; s-tester `assess`, `identify-missing`, `perf-audit`, `debug`, `flaky` |
| `tool` | `git` / `gh` / `glab` operations, ship/PR upsert, CI polling/merge, build/test toolchain commands | Bash (+ Read); no product source edits (escalate CI fixes to `executor`) | Fast/cheap | `medium` | `rr-builder` (`ship`, `pr_validate` wait/status/merge); `test-endless-toolchain` |

## Task spawn (inline executors)

When the executor lives under `skills/<owner>/refs/executors/` (`rr-builder` phase/step, `s-tester` phases):

| Field | Value |
|-------|-------|
| `subagent_type` | `generalPurpose` |
| `model` | Class (model + effort) from table above for this phase |
| `description` | Short phase label (e.g. `rr-builder build unit 0`, `s-tester assess epoch 2`) |
| `prompt` | **`Read`** the skill’s executor ref at `PLUGIN_ROOT`, then execute per its template / contract |

## Task spawn (catalog agents)

When `subagent_type` matches a row in a skill’s `refs/agent-index.md`:

| Field | Value |
|-------|-------|
| `subagent_type` | Catalog name (e.g. `refactor-collector`, `compose`, `test-endless-assess`) |
| `model` | Class (model + effort) from table for that agent |
| `prompt` | Caller Load: agent file + envelope per skill `refs/leaf-contract.md` or `refs/planning/contracts.md` |

## Parent wiring

| Parent skill | Load this ref | Set `model` when spawning |
|--------------|---------------|---------------------------|
| `rr-discovery` | Before compose/challenge `Task` | `expert` (compose), `executor` (challenge) |
| `rr-requirements` | Before compose/research/challenge `Task` | `expert` (compose), `executor` (research, challenge) |
| `rr-planner` | Before research `Task` | `executor` (research) |
| `rr-builder` | Before any phase, step, `ux-validate`, `show`, or `--feature`/`--adhoc` planner `Task` | `orchestrator` (Task-run / slice parent), `expert` (`plan`, `build`, legacy `step`, `--feature`/`--adhoc` planner), `executor` (`refactor`, `review`, `task-validate`, `ux-validate`, `show`, `pr_validate` CI-fix escalation), `tool` (`ship`, `pr_validate`) |
| `s-tester` | Before each phase `Task` | Per phase row in **Classes** (executors via `generalPurpose`) |
| `s-refactor` | Before collector `Task` | `executor` (`refactor-collector`) |
| `s-test-endless` | Before leaf `Task` | `executor` (assess), `expert` (plan, fix), `tool` (toolchain) |
