---
name: s-review
description: Multi-lane code/test/security/ux review when rr-builder --review, orchestrate review stage, or multi-lane PR review intent.
disable-model-invocation: true
---

# s-review

**Human overview:** [README.md](README.md)

## Purpose

Orchestrate multi-lane code / test / security / ux review in the **parent session**. Scratch (brief/assess/challenge) lives under **`.ai/review/<runId>/`**. **Orchestrate** with task/step cursor: terminal report → `docs/rr/tasks/{slice_id}/{NNNN}-{step}.review.md`. **Handoff `--review`** without cursor: terminal stays `REVIEW_DIR/report.md`. Lane rubrics live in **s-coder**, **s-tester**, **s-security**, **s-ux**. **`--fix` always implies endless** (assess→Challenge→residual probe→fix→re-assess until clear or epoch cap); bare `--endless` still forces fix. Report-only omits `--fix`.

## When to use

- Multi-lane review via **rr-builder** `--review` with nested `--code`, `--test`, `--security`, `--ux`, or `--all`
- Nested `--fix` (inline apply **and** endless until clear), optional explicit `--endless`, or `--ci` (handoff to **s-ci** after Challenge)
- Builder orchestrate **review** stage — parent **forces** `--fix --all --endless` (engineers wanting report-only use explicit `--review` without `--fix`)
- Review intent from **rr-builder** when `payload.lane` is `review`

## When not to use

Standalone PR open or pipeline-only debug → **s-ci** without review.

Existing **unresolved PR/MR review threads** on the current branch (triage, implement, forge reply) → **s-ci** + nested forge skill — not **s-review**. **`--fix` here** is for lane assess findings under `.ai/review/`, not thread transport.

## Load

| Ref | When |
|-----|------|
| [refs/params.md](refs/params.md) | Parse flags |
| `skills/s-git/refs/commit.md` | When **effective `--commit`** after remediation |
| [refs/artifacts.md](refs/artifacts.md) | Mint run id, paths, lean report emit |
| [refs/brief-sources.md](refs/brief-sources.md) | Brief discovery |
| [refs/brief-output.md](refs/brief-output.md) | Brief schema |
| `skills/s-git/refs/change-context.md` | Steps 3–3b — scope files, blast radius, install-confirm gate |
| [refs/chunking.md](refs/chunking.md) | Large scope — invoke `scripts/chunk_scope.py` |
| [refs/severity-triage.md](refs/severity-triage.md) | Challenge step |
| [refs/fix-routing.md](refs/fix-routing.md) | `--fix` |
| [refs/endless.md](refs/endless.md) | When `endless: true` |
| [refs/maintenance-hunk-exclusion.md](refs/maintenance-hunk-exclusion.md) | Challenge sweep |
| [refs/test-lane-assess.md](refs/test-lane-assess.md) | When `test` ∈ lanes (assess) |
| [refs/ux-lane.md](refs/ux-lane.md) | When `ux` ∈ lanes |
| [refs/emits-check.md](refs/emits-check.md) | When `code` ∈ lanes and the brief has a `TASK:` line |

**Missing-ref fallback:** If a required Load path above is missing or unreadable → **stop:** `missing ref: <path>`. Do not invent procedure from memory.

## Procedure

TodoWrite `merge: false` with ids matching steps below when the run spans 3+ steps. When `endless`, use `merge: true` per epoch after the first; exactly one `in_progress`.

**Delivery channels:** Prefer AskQuestion for empty allowlist and ambiguous scope. Text-mode: same options as short prose; do not stall waiting for a widget.

### 1. parse

Confirm param block from [refs/params.md](refs/params.md). Default lanes: `[code, test, security]`, plus `ux` when step 3 finds a UI diff (also when `--fix` or report-only omits lane flags). **`outcome: fix` → force `endless: true`** (handoff `--fix` without `--endless` still loops). **`--endless` without `--fix` → force `outcome: fix`** (hard rule). **Abort:** `--fix` + `--ci`; `--endless` + `--ci`; unknown flag.

### 2. id

Mint **`runId`** via the stdout→value helper in [refs/artifacts.md](refs/artifacts.md) Run id (`yyyymmdd-NN`). **`REVIEW_DIR`** = `.ai/review/<runId>/`. `mkdir -p` **`REVIEW_DIR`** (flat — no lane subdirs). Paths: [refs/artifacts.md](refs/artifacts.md).

### 3. scope

| `outcome` | Behavior |
|-----------|----------|
| `ci` | **Read** `skills/s-ci/SKILL.md` → nested forge skill → run MR/PR preflight; set **`MERGE_BASE`**, **`ALLOWLIST`**, **`READ_REF`**, diff refs; **Write** `REVIEW_DIR/scope-preflight.json` |
| `report` / `fix` | `scope: MR`: run the **MR recipe** in [refs/params.md](refs/params.md) (`change_context.py files`) → `ALLOWLIST` + `MERGE_BASE`; announce base and source. Workspace **Read** on working tree |

Empty allowlist → AskQuestion once (path | stop) or stop. Honor Delivery channels above.

**Settle the lanes** by [refs/params.md](refs/params.md) § UI diff: `--all` or no lane flag and a UI diff → add `ux`. Its `kind: ui` rule waits for the task that step 3b finds.

### 3a. resolve-mr

| `outcome` | MR resolution |
|-----------|---------------|
| `ci` | From s-ci preflight (no second round-trip) |
| `report` / `fix` | Attempt open PR/MR via s-ci nested refs; absent → branch + local docs only |

### 3b. brief

Build brief per [refs/brief-sources.md](refs/brief-sources.md) and [refs/brief-output.md](refs/brief-output.md). Optional linked Jira/Confluence misses **must not** block when PR/MR or local docs suffice. Retain **`BRIEF_PATH`** for assess passes.

**Blast radius (required when `scope: MR`):** run `change_context.py review` per `skills/s-git/refs/change-context.md` with `--out REVIEW_DIR/change-context.json` — `--target mr` (report/fix, same `--base`/narrowers as step 3) or `--target range --range "$MERGE_BASE..$READ_REF"` (`ci`). Obey its **install-confirm gate**. Summarize into the brief's **Blast radius** section; retain **`CHANGE_CONTEXT_PATH`**. `scope: all`, or `ux` as the only lane → skip.

### 4. chunk

`ux` is the only lane → skip steps 4 and 5.

Large scope → [refs/chunking.md](refs/chunking.md): run `python3 skills/s-review/scripts/chunk_scope.py` once; parse stdout JSON. Each chunk: **`CHUNK n/m`**, disjoint **`FILES`**. Do not invent chunk lists in chat.

### 5. select

Per chunk, ordered lane list:

| Files in chunk | Lanes |
|----------------|-------|
| Production | `code`, `security` if ∈ lanes |
| Production + tests | + `test` when test ∈ lanes |
| Test-only | `test` only |

`ux` belongs to no chunk: it runs once, after the chunks.

### 6–9. assess → Challenge → branch → merge

When **`endless: false`**: run steps 6–9 once (below).

When **`endless: true`** (always for `--fix`): follow [refs/endless.md](refs/endless.md) **Loop shape** + **Residual probe** + **Exit rules** — assess (step 6) with epoch-stamped stems, Challenge (step 7), residual probe when zero code+test `keep`, fix (step 8) when not clear, merge (step 9) each epoch. Orchestrate must not set `step_review_done` without the task sidecar on disk.

#### 6. assess

For each chunk × lane, **`Read`** nested skill and produce assess artifact under `REVIEW_DIR` (see [refs/artifacts.md](refs/artifacts.md)). Forward **`BRIEF_PATH`** and **`CHANGE_CONTEXT_PATH`** (when set); when `outcome: ci`, use **`READ_REF`** via `git show` for context reads. Impacted out-of-diff files are **read-only context**: a finding still anchors to a diff line (the change that breaks the caller), never to the untouched caller.

When the brief has a **`TASK:`** line and `code` ∈ lanes: **Read** [refs/emits-check.md](refs/emits-check.md) and run it once, not per chunk; its rows join the code assess.

When **`ux` ∈ lanes:** **Read** [refs/ux-lane.md](refs/ux-lane.md) and run it once.

When **`test` ∈ lanes:** **Read** [refs/test-lane-assess.md](refs/test-lane-assess.md) and obey its Loads + Hard stop before writing `test-assess*.md`.

#### 7. Challenge

Parent session. **`Read`** [refs/severity-triage.md](refs/severity-triage.md) + lane binding refs + [refs/maintenance-hunk-exclusion.md](refs/maintenance-hunk-exclusion.md). Persist **`{assess-stem}-challenge.md`** per lane (see [refs/artifacts.md](refs/artifacts.md)). Consumers use **`keep` only**. Unchallenged challengeable rows → **Stopped:** `unchallenged report`.

#### 8. branch (outcome)

| `outcome` | Action |
|-----------|--------|
| `report` | → step 9 |
| `fix` | **`Read`** [refs/fix-routing.md](refs/fix-routing.md) — inline fix per plan; reuse **s-tester** agents for test lane writes when needed |
| `ci` | **`Read`** `skills/s-ci/SKILL.md` — inline POST, pipeline security reports, review submit → step 9 |

#### 9. merge

1. Emit lean findings JSON per [refs/artifacts.md](refs/artifacts.md) lean emit contract → run `python3 skills/s-review/scripts/render_review_report.py --in … --out REVIEW_DIR/report.md` (overwrite each endless epoch). Exit 2 → fix JSON, re-run; do not paste the skeleton.
2. **Terminal path:**
   - Parent supplies `slice_id` + `{NNNN}` + step (orchestrate review) → also render/Write `docs/rr/tasks/{slice_id}/{NNNN}-{step}.review.md` (same lean→render). Chat: that task path.
   - Else (handoff `--review` without cursor) → chat: `Report written: .ai/review/<runId>/report.md`.

## Stop conditions

- Incompatible flags
- Missing required Load ref (`missing ref: <path>`)
- `outcome: ci` + no open PR/MR
- Assess failed for lane needed by `--fix` → skip lane fix; note in report
- `--ci` + unchallenged blocker-tier rows → refuse POST
- Endless epoch cap without clear/`warnings-only` → stop per [refs/endless.md](refs/endless.md)
- `outcome: fix` + kept Critical of the `ux` lane whose cause is in the flow, not the code → skip step 8, run step 9.1 only (`REVIEW_DIR/report.md`, no task sidecar) with `blocked`, then stop per [refs/ux-lane.md](refs/ux-lane.md) § Fix. `report` and `ci` go on
