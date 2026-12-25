# s-refactor

Fixed-point phased refactor for **`rr-builder --refactor`** and orchestrate **refactor** stage — reorganizes code without changing behavior, with optional scratch epochs and a lean durable note.

## Why

Production code accumulates structural violations (god methods, visibility drift, dead code) that block maintainability without changing product behavior. **s-refactor** drives an expanded MR or repo scope through repeated assess → triage → inline fix → verify cycles until **two consecutive** full-scope assessments report zero findings. Audience: parent **rr-builder** after handoff (`lane: refactor`) or orchestrate refactor stage.

**Done-when:** converge / skip / partial / stopped per **`refs/artifacts.md`** + (orchestrate) lean **`{NNNN}-{step}.refactor.md`**. No required **`REFACTOR_DIR/report.md`**.

## What

Refactoring of production source only: for every input the output stays the same. Collects breaks of its own rule list, of the stack Prefer/Avoid rules, and gains that no rule names, in eight phased packs, triages to a manifest, applies fixes inline in the orchestrator session (no fix **`Task`**), verifies tests + lint on touched files, and expands scope when edits surface new neighbors.

**Out of scope:** behavior changes, judging whether the code works or should exist (**s-review**), commit/push/MR, the Sonar list/commit/CI-wait loop (**s-ci** — it hands `CODE_SMELL` edits to this skill via `--sonar-seed`), feature work (**s-coder**).

### Verification

Mechanical tool seeds (Checkstyle/Biome/Spotless) plus a mandatory LLM pass in all eight phases. Convergence requires artifact-backed **`remaining_fix: 0`** twice — not tests alone.

## When

### Use when

- **`rr-builder --refactor`** handoff with validated param block
- **s-ci `--fix --sonar`** edit phase: `CODE_SMELL` findings via `--sonar-seed` (automatic)
- Orchestrate **refactor** stage after build, before review (pre-review, pre-step-validate)
- God methods/classes, magic numbers, visibility drift, dead code, stack Prefer/Avoid cleanup on MR or repo scope

### Avoid when

| Need | Use instead |
|------|-------------|
| Feature implementation | **s-coder** `--coder` |
| Sonar list / commit / CI-wait loop | **s-ci** (it calls this skill for `CODE_SMELL` edits) |
| Bugs, missing features, doubtful design decisions | **s-review** `--review` (`--fix`) |
| One-off assess without epoch loop | Collector spec only — not this orchestrator |

## Philosophy

- **Behavior-invariant** — tests must pass after each verified epoch; rollback on verify failure.
- **Refactor is not review** — a review asks whether the behavior is right; a refactor takes it as given. A finding is fixed or it is not a finding: nothing is handed to a human, and a missing feature stays missing.
- **Own rule list** — `refs/finding-bar.md` names the rules and their limits, so a new review rule never enters a refactor by itself. Severity decides nothing.
- **Logs are internal** — existing log lines may be cleaned; no log, metric or trace is added.
- **The loop ends** — gains without a rule are looked for in epoch 1 and in files changed since, and no edit is reversed later.
- **Eval-first convergence** — two consecutive zero-fix assessments on stable expanded scope; single clean pass is insufficient.
- **Scratch epochs** — `.ai/refactor/<runId>/` holds `state.json` / assess / manifest; durable SoT is the lean task note (orchestrate) or chat summary (handoff).
- **Inline fix seam** — collector may **`Task`** only for large multi-module assess; fix always runs in orchestrator session.
- **Thin parent** — SKILL holds invariant procedure; refs hold params, disk layout, fix rules, and execute detail.
- **Production-source filter** — exclude test roots, generated output, vendored trees unless explicitly targeted.

## UX

### Invoke

Parent **rr-builder** handoff or orchestrate refactor stage — not user-invocable directly (`disable-model-invocation: true`).

### Intake

Validate param block from **`refs/params.md`**; normalize parent payload via **`refs/input-resolution.md`**.

### Clarify

**AskQuestion** once for empty MR diff (path or `all`); after collector Task failure (retry exhausted); after verify failure post-rollback. Text-mode: same options as prose — do not stall.

### Output

Optional scratch under **`.ai/refactor/<runId>/`**; orchestrate **Write** lean **`docs/rr/tasks/{slice_id}/{NNNN}-{step}.refactor.md`**; handoff without cursor → chat lean summary only.

### Close

Convergence status + lean note/summary; parent sets **`step_refactor_done: true`** (or skip note when orchestrate scope empty).

## Design notes

- **Thin parent → this skill** — same pattern as **s-test-endless**; catalog collector under **`agents/refactor/`**; packs + inline fix under **`refs/packs/`** / **`refs/executors/`**.
- **MR scope:** **s-git** `change_context.py files --target mr` (same as **s-review**); graph seeds (`hotspots`, `dead-code`), rename/caller call sites, and impacted-test verify come from the same script.
- **Schemas and terminal semantics** live in **`refs/artifacts.md`** — SKILL Convergence is summary + link only.

## Constraints

- `disable-model-invocation: true` — manual `@s-*` / slash invoke; parent may `Read` by path.
- Default scope: **Current MR**; `--scope all` / `--scope full` for full repo; positional paths narrow scope.
- **`Task`** collector only when scope splits by module (**>50** files).
- Epoch cap default **5** (`--max-epochs`; `--epoch-cap` alias).
- Phase apply order **1→8** per **`refs/fix-rules.md`**.
- Missing required ref → stop: `missing ref: <path>`.
- **`report.md` under `.ai/refactor/` is never a done-when.**

## Notes

| Path | Role |
|------|------|
| `SKILL.md` | Orchestrator procedure |
| `refs/params.md` | CLI grammar + param block |
| `refs/artifacts.md` | Scratch layout, lean task note, terminal convergence |
| `refs/finding-bar.md` | What counts as a finding; rule → phase and limits |
| `refs/leaf-contract.md` | Collector Task envelope + merge |
| `refs/inline-fix.md` | Inline execute SoT |
| `refs/fix-rules.md` | How to fix each type |
| `refs/agent-index.md` | Task `subagent_type` map |

Executor source of truth: `SKILL.md`. This README is the human spec — not a Procedure echo.
