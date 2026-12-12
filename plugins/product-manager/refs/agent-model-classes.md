# Agent model classes

**Purpose:** Parent skills choose Task **`model`** by cognitive class — not by phase name proliferation. Paths relative to plugin root.

**Rule:** Do **not** pin vendor-specific model IDs in catalog agent frontmatter. Map class → host’s best match at spawn time (high-reasoning for `judge`, strong writing model for `author`).

## Classes

| Class | Work shape | Tool fence | Model intent | Catalog agents |
|-------|------------|------------|--------------|----------------|
| `judge` | Score, challenge, research, gap inventory, assess-only | Read-heavy; `readonly: true` | High reasoning | `challenge`, `research` |
| `author` | Persist planning docs + `items.json` | Write/Edit allowed (planning docs only) | Writing model (clear, structured prose) | `compose` |

## Task spawn (catalog agents)

| Field | Value |
|-------|--------|
| `subagent_type` | Catalog name (`compose`, `challenge`, `research`) |
| `model` | Class from table for that agent |
| `prompt` | Caller Load: agent file + envelope per `refs/planning/contracts.md` |

## Parent wiring

| Parent skill | Load this ref | Set `model` when spawning |
|--------------|---------------|---------------------------|
| `pm-discovery` | Before compose/challenge `Task` | `author` (compose), `judge` (challenge) |
| `pm-planner` | Before compose/research/challenge `Task` | `author` (compose), `judge` (research, challenge) |
