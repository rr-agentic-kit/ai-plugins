# AI disk artifacts (refactor orchestrator)

**Purpose:** Canonical paths for **s-refactor** fixed-point runs. **Convention:** paths are at the **repository root** of the project under refactor, not inside the plugin.

**Disk write contract:** The **orchestrator** mints **`runId`** once per run. Every epoch and leaf uses the same **`REFACTOR_DIR`**. **`mkdir -p`** via **`Shell`**, persist with **`Write`**. No heredoc/`echo` **`Shell`** for markdown/JSON bodies.

## Run id

**Format:** `{month-day-hour-minute-second}` = zero-padded local wall clock `MM-DD-HH-mm-ss` (example `08-14-15-20-03`). No year.

**Collision:** If `.ai/refactor/<id>/` exists, append `-2`, `-3`, … — never reuse another run's folder.

### Run id helper (orchestrator step 2)

From **`REPO_ROOT`**, emit a collision-safe id and directory — do not invent ids in prose:

```bash
RUN_ID="$(date +%m-%d-%H-%M-%S)"
BASE=".ai/refactor/${RUN_ID}"
REFACTOR_DIR="${BASE}"
if [ -e "${REFACTOR_DIR}" ]; then
  n=2
  while [ -e "${BASE}-${n}" ]; do n=$((n + 1)); done
  REFACTOR_DIR="${BASE}-${n}"
fi
mkdir -p "${REFACTOR_DIR}/epochs"
REFACTOR_ID="${REFACTOR_DIR##*/}"
printf 'REFACTOR_ID=%s\nREFACTOR_DIR=%s\n' "${REFACTOR_ID}" "${REFACTOR_DIR}"
```

Set **`REFACTOR_ID`** from **`##*/`** (stem only, e.g. `08-14-15-20-03` or `08-14-15-20-03-2`); **`REFACTOR_DIR`** is the repo-relative path. First collision appends **`-2`**, then **`-3`**, …

## Module split (>50 files)

When resolved scope exceeds 50 production-source files:

1. Group files by top-level module directory (first path segment under repo root, or `pack-tool-map.md` module key when present).
2. Mint **`CHUNK_ID`** per module: lowercase alphanumeric + hyphen from module key (stable within the epoch).
3. Record module → file list in **`scope.json`** **`modules`** array: `{ "chunk_id", "files" }`.
4. Dispatch one collector **`Task`** per module chunk per **`refs/leaf-contract.md`**.

## Canonical layout

**Root:** `.ai/refactor/{runId}/` — **optional scratch** for in-run state. **No** required terminal `report.md`.

```text
.ai/refactor/{runId}/
  scope.json                   # initial + expanded scope (required after step scope)
  epochs/
    epoch-001-assess.json      # full-scope assessment (all phases, all in-scope files)
    epoch-001-manifest.json    # execution manifest for epoch 001
    epoch-002-assess.json      # reassess after execute + verify
    epoch-002-manifest.json
    …
  state.json                   # convergence tracker (required after first assess)
  report.md                    # OPTIONAL legacy/debug only — not a done-when
```

| Artifact | Path | Required when |
|----------|------|----------------|
| Scope | `scope.json` | After initial scope resolve; update after each scope expansion |
| Assessment | `epochs/epoch-{NNN}-assess.json` | End of every assess step (including confirmation passes) |
| Manifest | `epochs/epoch-{NNN}-manifest.json` | After triage, before execute |
| State | `state.json` | After the first assess; update after every epoch and at terminal status |
| Scratch report | `report.md` | **Never required** — optional debug dump only |
| Lean task note | `docs/rr/tasks/{slice_id}/{NNNN}-{step}.refactor.md` | Orchestrate refactor when parent supplies cursor (see below) |

**Epoch numbering:** `001`, `002`, … zero-padded three digits. One epoch = full-scope assess → triage/manifest → optional execute → verify → scope expansion. Reassessment starts the next epoch.

## scope.json

```json
{
  "runId": "08-14-15-20-03",
  "initial_files": ["src/Foo.java"],
  "expanded_files": ["src/Foo.java", "src/FooHelper.java"],
  "merge_base": "abc123…",
  "scope_mode": "MR | all",
  "modules": []
}
```

- **`expanded_files`** is the authoritative in-scope set for assess/reassess.
- After verification succeeds: union paths from **verified edits**—touched paths, newly created files, and extracted targets—into **`expanded_files`** before the next assess. Exclude rolled-back paths.

## Finding shape (assess + manifest)

Every finding **must** include:

| Field | Required | Notes |
|-------|----------|-------|
| `fingerprint` | yes | Stable id: `{phase}:{file}:{line}:{type}` (normalize paths repo-relative) |
| `file` | yes | Repo-relative path |
| `line` | yes | 1-based; `0` when file-level |
| `phase` | yes | `1`–`8` |
| `type` | yes | e.g. `magic_number`, `god_method`, `visibility` |
| `rule` | yes | Rule id, `<ref> §<heading>`, tool rule name, or `judged` (**`finding-bar.md`** § What counts) |
| `description` | yes | One-line rationale; for `judged` the concrete gain |

Every finding is something to fix; there is no other outcome (**`finding-bar.md`** § Behavior test).

**`remaining_fix`** = number of findings in the latest full-scope assess (includes mapped **`sonar_seed`** rows injected into that assess).

## epoch-{NNN}-assess.json

```json
{
  "epoch": 1,
  "scope_files": ["src/Foo.java"],
  "phases": [1, 2, 3, 4, 5, 6, 7, 8],
  "findings": [],
  "summary": {
    "total": 0,
    "remaining_fix": 0
  },
  "assess_pass": "complete"
}
```

- **`assess_pass: complete`** only after **fresh** collector passes for **all eight phases** on **all** `scope_files` (tools are seeds; the LLM pass of every phase still runs).
- Tool output, empty or not, does **not** replace the LLM pass of any phase.
- Before the file is written, the orchestrator applies **`finding-bar.md`** § No reversal, so that `remaining_fix` counts only what is left to do.

### Partial assess merge

When multi-module **`Task`** collectors return partial JSON arrays, the orchestrator:

1. Writes each response to **`epochs/epoch-{NNN}-assess-partial-{CHUNK_ID}.json`**.
2. Merges **current-epoch** partials only and writes full assess + summary via helper (do not hand-count or glob other epochs):

```bash
# From REPO_ROOT — epoch-scoped glob inside the helper
python3 "${PLUGIN_ROOT}/skills/s-refactor/scripts/merge_assess.py" \
  --refactor-dir "${REFACTOR_DIR}" --epoch N
```

3. Helper builds **`epoch-{NNN}-assess.json`** with merged **`findings`** and recomputed **`summary`** (`remaining_fix` included).

## epoch-{NNN}-manifest.json

```json
{
  "epoch": 1,
  "items": [
    {
      "fingerprint": "1:src/Foo.java:42:magic_number",
      "file": "src/Foo.java",
      "line": 42,
      "phase": 1,
      "type": "magic_number",
      "rule": "CP003",
      "description": "Literal 42 used without a named constant",
      "status": "pending",
      "attempts": 0,
      "reason": null
    }
  ]
}
```

Manifest items carry the complete finding shape plus `status`, `attempts`, and `reason`. `reason` is required when status is `no_progress` or `dropped`, and when another item's fix removed the defect; otherwise it is `null`.

**Status values:** `pending` | `executed` | `verified` | `no_progress` | `dropped`

- Every finding from assess **must** appear and starts `pending`.
- `dropped` = the edit turned out to change behavior and was undone. Later epochs do not report it again (**`finding-bar.md`** § No reversal).
- `no_progress` records the unchanged fingerprint and attempted fix reason for the next epoch.

## state.json

```json
{
  "epoch_cap": 5,
  "current_epoch": 2,
  "consecutive_zero_fix_assessments": 1,
  "last_assess_remaining_fix": 0,
  "status": "in_progress",
  "terminal_reason": null
}
```

After every assess, update counters with the helper (do not invent arithmetic in chat):

```bash
python3 "${PLUGIN_ROOT}/skills/s-refactor/scripts/update_state.py" \
  --refactor-dir "${REFACTOR_DIR}" \
  --assess "${REFACTOR_DIR}/epochs/epoch-{NNN}-assess.json" \
  --epoch N --scope-changed no|yes --write
```

Pass **`--scope-changed yes`** when verified edits changed **`expanded_files`** (resets the clean streak).

## Terminal convergence (SoT)

**`status: complete`** when:

- Expanded scope is **stable** (no new paths added to **`expanded_files`** since the prior assess), **and**
- **`consecutive_zero_fix_assessments` ≥ 2** on full **`expanded_files`** assess passes, **and**
- Latest epoch verify succeeded when execute ran.

**Reset `consecutive_zero_fix_assessments` to `0`** whenever verified edits change **`expanded_files`** — the next assess starts a new clean sequence.

**`status: partial`** when:

- **`epoch_cap`** reached before two consecutive zero-fix assessments (`terminal_reason: epoch_cap_remaining`), **or**
- Latest assess has **`remaining_fix: 0`** but only one consecutive zero-fix pass (`terminal_reason: confirmation_pending`), **or**
- Repeated **`no_progress`** on the same fingerprints across epochs (`terminal_reason: repeated_no_progress`).

**`status: stopped`** when orchestrator aborts after verify failure, user abort via **AskQuestion**, or unrecoverable collector error.

Partial **`terminal_reason`** values: `epoch_cap_remaining` | `confirmation_pending` | `repeated_no_progress`.

## Lean task note (orchestrate durable output)

**Path:** `docs/rr/tasks/{slice_id}/{NNNN}-{step}.refactor.md` (`{step}` 1-based).

No plan sidecar. No required `REFACTOR_DIR/report.md`. Handoff without cursor: emit the same shape in chat only.

```markdown
# Refactor — {NNNN} step {step}

- **Status:** complete | partial | stopped | skipped
- **Scope:** <paths / MR ∩ build-touched>
- **Epochs:** <n run / epoch_cap>
- **Remaining:** <count> (<fingerprints or none>)
- **Scratch:** `.ai/refactor/<runId>/` (optional; omit when skipped with no run)

## Summary
- <bullet: what changed or why skipped>
- <bullet: what remains when partial|stopped>
```

Optional Steps pointer on `{NNNN}.md`: `→ refactor: \`{NNNN}-{step}.refactor.md\``.

## report.md (optional scratch only)

If written for debug: header **Scope**, **Run id**, **Epochs**, **Status**, **Remaining** (count + fingerprints). Sections: Fixed / Remaining / Dropped. **Not** a done-when gate.

## Task prompt fields

Collector **`Task`** spawn envelope + Caller Load: **`refs/leaf-contract.md`** (SoT). Catalog path map: **`refs/agent-index.md`**. Chat terminal: announce lean task note path (orchestrate) or paste lean summary (handoff).


## `.gitignore` (consumer repos)

- **Recommended:** ignore **`.ai/refactor/`** or entire **`.ai/`** for local-only AI output. Lean notes under `docs/rr/tasks/` are durable — do **not** gitignore them.

## Related

- Param grammar: **`refs/params.md`**
- Behavior test, what counts, rule → phase: **`refs/finding-bar.md`**
- Leaf envelope + inline fix: **`refs/leaf-contract.md`**, **`refs/fix-rules.md`**, **`refs/inline-fix.md`**
