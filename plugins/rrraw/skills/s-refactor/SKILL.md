---
name: s-refactor
description: Fixed-point code refactor that never changes behavior, when rr-builder --refactor, s-ci Sonar CODE_SMELL edit, or orchestrate refactor stage.
disable-model-invocation: true
allowed-tools: Read, Write, Edit, Grep, Glob, Bash, Task, AskUserQuestion, TodoWrite
---

# s-refactor

**Human overview:** [README.md](README.md)

## Purpose

Drive expanded production-source scope to **two consecutive** full-scope assessments with **`remaining_fix: 0`**. Optional in-run scratch under **`.ai/refactor/<runId>/`** (`state.json`, epochs). **Orchestrate:** durable output is a lean chat-style note `docs/rr/tasks/{slice_id}/{NNNN}-{step}.refactor.md`. **Handoff `--refactor`** without cursor: chat summary only (same lean shape — no required `REFACTOR_DIR/report.md`). **Refactor, not review:** reorganize the code freely, style included, while every input keeps giving the same output (**`refs/finding-bar.md`** § Behavior test). What cannot be improved that way is not a finding: no row, no report, no question; a missing feature stays missing. Tests must pass after each epoch. **`PLUGIN_ROOT`** = installed **rrraw** plugin root.

## When to use

- **`rr-builder --refactor`** handoff (parent sets `lane: refactor`)
- **s-ci `--fix --sonar`** edit phase — `CODE_SMELL` findings arrive as `--sonar-seed` (auto-handoff, no human gate)
- Orchestrate **refactor** stage after build, before review (pre-review, pre-step-validate)
- God methods/classes, magic numbers, visibility drift, dead code, stack Prefer/Avoid cleanup, style

## When not to use

| Need | Use instead |
|------|-------------|
| Feature implementation | **s-coder** `--coder` |
| Sonar list / commit / CI-wait loop | **s-ci** (it calls this skill for `CODE_SMELL` edits) |
| Bugs, missing validation, error handling or metrics, doubtful design decisions | **s-review** `--review` (`--fix`) |

## Procedure

Every run validates a param block from **`refs/params.md`** (parent handoff or orchestrate refactor stage). Handoff normalization: **`refs/input-resolution.md`**.

**Delivery channels:** Prefer AskQuestion for empty MR scope, collector Task failure after retry, and verify failure after rollback. Text-mode: same options as short prose; do not stall waiting for a widget.

TodoWrite **`merge: false`** before step 3 — `refactor-parse`, `refactor-scope`, `refactor-epoch-loop`, `refactor-close`. Exactly one **`in_progress`**; **`merge: true`** on completion.

### 1. parse

Confirm param block. Default → `scope: MR`, `max_epochs: 5` (`--epoch-cap` aliases `--max-epochs`). A `sonar_seed` replaces MR scope with the seed's paths. **Abort before step 2:** unknown flag; invalid path; conflicting scope; invalid **`--max-epochs`**.

### 2. id

Mint **`runId`** and create **`REFACTOR_DIR`** via **`refs/artifacts.md`** § Run id helper (do not invent wall-clock ids manually). Set **`REFACTOR_ID`** for collector **`Task`**s.

### 3. scope

Resolve production-source candidates per **`refs/params.md`**. Empty MR diff → **AskQuestion** once (path or `all`). When scope exceeds 50 files, split by module per **`refs/artifacts.md`** § Module split. Write **`scope.json`** per **`refs/artifacts.md`**.

Tool seed (once): Run configured Checkstyle/Biome/Spotless **and** the code-graph views (`change_context.py` `hotspots` + `dead-code` on the same target; install-confirm gate per `skills/s-git/refs/change-context.md`), then **`python3 skills/s-refactor/scripts/tool_seed.py …`** per **`scripts/README.md`** / **`refs/packs/tools.md`** → seed findings JSON (phase buckets). Re-run on **touched** files after structural edits within an epoch. Do **not** hand-parse raw XML/JSON into fingerprints.

### 4. epoch-loop

For `epoch = 1..epoch_cap`, execute:

| Substep | Owner | Output |
|---------|-------|--------|
| **assess** | inline-spec and/or **`Task`** `refactor-collector` per module | **`epochs/epoch-{NNN}-assess.json`** |
| **triage** | orchestrator session | **`epochs/epoch-{NNN}-manifest.json`** |
| **converge-or-execute** | orchestrator session | Skip execute when zero fix items; else **`refs/inline-fix.md`** |
| **verify** | orchestrator session | Impacted tests (`change_context.py tests`) + lint/static on touched files; manifest `verified` or rollback — **`refs/inline-fix.md`** |
| **expand-scope** | orchestrator session | Update **`scope.json`** **`expanded_files`** when execute ran |

**assess** looks for judged gains only in `JUDGED_FILES`: all scoped files in epoch 1, then the files with verified edits in the previous epoch. Before writing the assess file, apply **`refs/finding-bar.md`** § No reversal.

Substep contracts: **`refs/leaf-contract.md`**, **`refs/artifacts.md`**. **Collect default:** command session **`Read`**s collector spec (**inline-spec**). **`Task`** collector **only** when >50 files / multi-module — one Task per module (`ASSESS_MODE: full`, `BAND: all`). After module Tasks, merge with **`python3 skills/s-refactor/scripts/merge_assess.py --refactor-dir … --epoch N`** (epoch-scoped partials only).

With `sonar_seed`: map seed rows to finding shape and merge into the **epoch-1** assess + manifest as pending items (**`refs/fix-rules.md`** § Sonar seed rows) before collector items — seed rows count toward **`remaining_fix`**.

Write **`state.json`** after every assess via **`python3 skills/s-refactor/scripts/update_state.py … --write`** (pass `--scope-changed yes` when verified edits changed **`expanded_files`**). Do not mark phases or an epoch complete without its assess, manifest, and state artifacts. Counter / terminal semantics: **`refs/artifacts.md`** § Terminal convergence — do not recompute by hand.

### 5. close

Terminal convergence from **`state.json`** (and optional scratch under **`REFACTOR_DIR`**) per **`refs/artifacts.md`** § Terminal convergence — **no** required `report.md`.

**Full-suite gate:** when any epoch executed edits, run the **full** project test command once before declaring `complete` / `partial`. Failure → bisect by restoring the last epoch's snap (per **`refs/inline-fix.md`** rollback), mark its items `no_progress`, and close `partial`.

| Mode | Durable output |
|------|----------------|
| **Orchestrate** (parent supplies `slice_id` + `{NNNN}` + step) | **Write** lean `docs/rr/tasks/{slice_id}/{NNNN}-{step}.refactor.md` per **`refs/artifacts.md`** § Lean task note. Optional Steps pointer `→ refactor: \`…\``. Chat: that path |
| **Handoff** without cursor | Chat summary only — same lean shape (status, scope, epochs, summary bullets); do **not** require `REFACTOR_DIR/report.md` |

## Convergence

Terminal **`status`**, **`terminal_reason`**, **`remaining_fix`**, and **`no_progress`** semantics: **`refs/artifacts.md`** § Terminal convergence (`state.json`) + param default **`epoch_cap: 5`**. SKILL does not restate reset/complete predicates — follow that SoT.

## Phase apply order (within execute)

Apply fixes in phase order **1→8** per **`refs/fix-rules.md`**. The LLM pass of all eight phases is mandatory in every assess, whatever the tools returned — **`agents/refactor/refactor-collector.md`**.

## Task agents

| Concern | Agent | When |
|---------|-------|------|
| Assess | `refactor-collector` | Multi-module only (>50 files) |
| Fix | command session inline | Always |

**Forbidden:** **`Task`** for fix worker; bulk phase completion without epoch artifacts; advancing with remaining findings while claiming `complete`.

## Stop conditions

- Invalid params; empty scope after resolution
- Never invoke **s-ci** (callee of its Sonar loop; no recursion)
- Collector **`Task`** failure after one retry → **AskQuestion**
- Test failure after rollback → **AskQuestion** or **`stopped`**
- **`epoch_cap`** before two clean assessments → **`partial`**; use `confirmation_pending` when `remaining_fix: 0`

## Load table

**Core bundle (steps 1–3):** load before **`scope.json`** is written.

| Ref | When |
|-----|------|
| **`refs/params.md`** | Parse + scope (steps 1–3) |
| **`refs/input-resolution.md`** | Parent handoff normalization |
| **`refs/artifacts.md`** | Id mint, disk layout, merge, module split, terminal semantics |
| **`scripts/README.md`** | Tool seed / merge_assess / update_state invoke lines |
| **`skills/s-git/refs/change-context.md`** | Scope files, graph seeds, call sites, impacted tests — install-confirm gate |

**Assess bundle (epoch assess substep):** load before first collector inline-spec or **`Task`**.

| Ref | When |
|-----|------|
| **`refs/finding-bar.md`** | Before assess, inline or `Task`: behavior test, what counts, rule → phase, no reversal |
| **`refs/leaf-contract.md`** | Collector Task envelope + partial merge |
| **`refs/agent-model-classes.md`** (plugin root) + **`agents/refactor/refactor-collector.md`** + **`refs/packs/pack-tool-map.md`** | Before assess / collector `Task` (`model`: `executor`) |
| **`skills/s-coder/SKILL.md`** + **`refs/code.principles.md`** | Before assess. Skip its review refs (`compliance-rubric.md`, `severity-triage.md`) |
| Stack detect → language refs + **`skills/s-coder/refs/observability.md`** | Before assess on scoped stack |
| **`srp-cohesion.md`**, **`testability.md`** | Before assess phases 4+ |

**Execute bundle (converge-or-execute substep):** load before **`refs/inline-fix.md`**.

| Ref | When |
|-----|------|
| **`refs/executors/fix.md`** | Before inline execute (not a **`Task`**) — stack Loads + invariance stops |
| **`refs/fix-rules.md`**, **`refs/inline-fix.md`** | Before inline execute |

**Dispatch:** **`refs/agent-index.md`** — catalog path map only; spawn envelope SoT is **`refs/leaf-contract.md`**.

If a required definition or ref is missing or unreadable, stop: `missing ref: <path>`.

## Done-when

- Convergence reached (`complete` / `partial` / `stopped` / skip) per **`refs/artifacts.md`**
- **Orchestrate:** lean `{NNNN}-{step}.refactor.md` written (or skip note when scope empty per slice-pipeline)
- **Handoff:** chat lean summary emitted
- Orchestrate stage: parent sets **`step_refactor_done: true`** (or skip note when scope empty per slice-pipeline)
