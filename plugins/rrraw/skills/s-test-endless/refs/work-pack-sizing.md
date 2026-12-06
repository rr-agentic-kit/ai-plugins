# Work-pack sizing (plan-agent-owned)

**Audience:** **`test-endless-plan`** (`STAGE=plan`) — **Load first** per agent file. You design lean steps, invoke **`skills/s-test-endless/scripts/pack_work_packs.py`** once, then **Write** plan markdown under **`REVIEW_DIR/plans/`**. The **orchestrator** does **not** re-score steps, re-split packs, or merge batches; it only **reads** your artifacts and **dispatches** workers per pack frontmatter + step status.

**Algorithm ownership:** Collision graph, bin-pack, re-bin, and oversize exception logic live in **`pack_work_packs.py`**. Do **not** re-implement packing math in prose. This ref is **constants + YAML/schema + completeness gates** only.

**Optional (orchestrator):** One-line sanity check only — if a plan file is missing `pack_sequence` when siblings exist, or `sequential_after` references an unknown path, **stop** and **Report**; do not “fix” packing in the runner.

---

## Goals

- Each **work-pack** (default: **one** **`REVIEW_DIR/plans/trp-*.md`** file) maps to **one** fix **`Task`** with **all steps in that file** executed **in list order**, staying **≤ `HARD_MAX`** abstract **context units**.
- **Pack purpose:** Bound **one worker `Task`** subagent context.
- **Determinism:** Same assessment + same rubric + same helper → same file boundaries and frontmatter fields.
- **Mixed kinds:** A pack may contain **code**, **test**, and **security** steps — packs are **not** “a code pack and a test pack.”

---

## Product principles (contracts — helper enforces)

| Principle | Rule |
|-----------|------|
| **Collision → same pack** | Steps sharing any **`target_file`** or **mutex** requiring non-interleaved edits stay in the same pack. |
| **Move to next pack — only reason** | A step moves to the next pack-stage iff it does not fit `HARD_MAX` **and** its file set is disjoint from the current pack. |
| **Collision + overflow** | Colliding overflow → **re-bin** (helper); never push a colliding step alone to a later pack. |
| **Oversize single step** | One step alone > **`HARD_MAX`** → dedicated pack with **`packing_exception: oversize_step`**. |
| **Parallelism** | Packs with pairwise disjoint file sets may share a ready layer, capped by **`--max-parallel`**. |

---

## Work-pack = plan file (default)

- **One plan file** = **one work-pack** = **one** worker **`Task`**, **`## Steps`** = ordered list for that **`Task`**.
- **Multiple files** = multiple **`plan_path`** values; the runner builds its queue **only** from YAML frontmatter.
- **Anti-pattern:** Do **not** emit many tiny plan files when **one** merged file would stay **≤ `HARD_MAX`** with collision rules preserved.

---

## Context unit rubric (constants — mirrored in helper)

Values are **planner scores** for sizing (not tokenizer counts). The helper scores steps from lean JSON; keep field names aligned with **`scripts/pack_work_packs.py`** / **`scripts/README.md`**.

### Step fields

- **action** (`create` / `update` / `delete` / `refactor` / `harden`)
- **kind** (`code` / `test` / `security`) — default **code** when absent
- **test_type** (unit, component, integration, contract, e2e — **test** steps only; unknown → **integration**)
- **target_file**, optional **mutex**, **risk** (`low`/`medium`/`high`; default **medium**)

### Units

| Action | Units | Kind | Units | Test type | Units | Risk | Units |
|--------|-------|------|-------|-----------|-------|------|-------|
| `create` | 12,000 | `code` | 8,000 | `unit` | 5,000 | `low` | 6,000 |
| `update` | 9,000 | `test` | 5,000 (+ test_type) | `component` | 8,000 | `medium` | 10,000 |
| `delete` | 7,000 | `security` | 12,000 | `integration` | 15,000 | `high` | 18,000 |
| `refactor` | 11,000 | | | `contract` | 16,000 | | |
| `harden` | 10,000 | | | `e2e` | 22,000 | | |
| | | | | (unknown) | 12,000 | | |

**Path overhead:** **8,000** per unique path in a pack. **`SOFT_MIN`** = 80,000 (lint only). **`HARD_MAX`** = 120,000 (waived only for **`packing_exception: oversize_step`**).

**Invoke (from plugin root):**

```bash
python3 skills/s-test-endless/scripts/pack_work_packs.py --input <steps.json>
```

Stdout JSON partitions + frontmatter fields. Exit `0` ok; `2` bad input. On **`PACKING_RETRY:`** / **`PARALLEL_RETRY:`**, revise step list or re-invoke once — do not invent packing math.

---

## Mutex / order

- Steps sharing a **mutex** label must **not** be interleaved across concurrent workers — same pack **or** **`sequential_after`**.
- Preserve assessment-derived step order across **`sequential_after`** chains.
- Cross-file order: **`sequential_after`** (repo-relative paths to **other** plan files).

---

## YAML frontmatter

### Base keys (every file)

```yaml
---
title: Review remediation plan
type: review-plan
complexity: <small|medium|large>
status: active
date: YYYY-MM-DD
assessment_refs: [<paths to assess artifacts from this round>]
branch_prefix: review-fix/<short-branch>
branch: review-fix/<short-branch>/pack-<NN>
pack_sequence: <int; 1 for single-file>
sequential_after: [<repo-relative paths to other plan files from this invocation, or empty list>]
estimated_context_units: <int>
target_files: [<denormalized target_file + key Traces paths>]
---
```

Omit **`parallel_group`** on single-file output; omit **`packing_exception`** unless **`oversize_step`** or **`natural_tail`** applies.

### Multi-file requirements (N > 1)

- Every file includes all **Base keys**; **`pack_sequence`** and **`sequential_after`** required (empty list only when no predecessors).
- **`parallel_group`:** same non-empty value only on siblings with pairwise disjoint file sets.
- **`packing_exception`:** set when helper applies **`oversize_step`** / **`natural_tail`**; otherwise omit.

**Single-file:** **`pack_sequence: 1`**, **`sequential_after: []`**.

### Execution state (optional YAML — not packing)

| Key | Type | Semantics |
|-----|------|-----------|
| **`last_worker_run`** | string (ISO-8601) | UTC timestamp of last successful worker **`Task`**. |
| **`execution_status`** | string | **`pending`**, **`in_progress`**, or **`done`**. |
| **`last_updated`** | string (ISO-8601) | Optional. |

**Step line progress** (`- [executed]` / `- [verified]`) in **`## Steps`** is the **authoritative** progress signal — see **`orchestration.md`** §5.

---

## Plan body (canonical)

```markdown
## Goal
…

## Integrity check
PASS | CONFLICT — …

## Steps

Steps execute **in list order** in one worker **`Task`**. Mutex labels separate targets that must not be interleaved; they do **not** imply parallel execution inside one **`Task`**.

- [ ] **Step 1** | <action> | kind: <code|test|security> | <test_type if kind=test> | `<target_file>` | mutex: <group> | risk: <low|medium|high>
  Verify: <how fixer marks [verified]>
  …
  Traces: …

## Excluded
…
```

**Step status:** `- [ ]` pending · `- [executed]` applied, verify pending · `- [verified]` terminal.

---

## Completeness (planner gates)

- **Every** kept finding is covered across **all** pack files (steps or **Excluded**).
- **No** pack exceeds **`HARD_MAX`** except **`oversize_step`**.
- **Collision:** No colliding steps split across packs (helper-enforced).
- **`sequential_after`** references only paths you wrote in this invocation.
- Final chat lists **all** paths per **`orchestration-core.md`** § Callback contracts (Planner).

## See also

- **`agents/test-endless/test-endless-plan.md`** — workflow; **`PACKING_RETRY:`** / **`PARALLEL_RETRY:`**.
- **`skills/s-test-endless/scripts/README.md`** — helper invoke + stdout contract.
- **`skills/s-test-endless/refs/orchestration.md`** §4 — queue from planner artifacts; **`--max-parallel`**.
