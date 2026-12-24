# contracts

**Owner:** Shared input/output/error schemas for all phase agents and the skill orchestrator.

## Core types

### PhaseInput

Base envelope passed to every agent (via Task prompt + JSON block).

```json
{
  "payload": {},
  "phase": "compose",
  "level": "prd",
  "epoch": 1,
  "round": 1,
  "prior_outputs": {},
  "session_state": {}
}
```

| Field | Type | Description |
|-------|------|-------------|
| `payload` | `NormalizedPayload` | From `skills/rr-requirements/refs/input-resolution.md` |
| `phase` | string | Current agent phase name |
| `level` | string | Cascade level (`executive-summary`, `mrd`, `brd`, `prd`) or null for research/challenge |
| `epoch` | integer | 1-based; 1 for single-shot flows |
| `round` | integer | Clarification iteration counter within a level (informational; no cap) |
| `prior_outputs` | object | Keyed by phase name; prior structured outputs in chains |
| `session_state` | object | Accumulated facts, decisions, assumptions, `item_registry`, `frozen_levels`, `project_posture`, `note_sessions` from `skills/rr-requirements/refs/cascade.md` |

### PhaseOutput

```json
{
  "phase": "compose",
  "status": "ok",
  "summary": "string",
  "artifacts": []
}
```

| Field | Type | Description |
|-------|------|-------------|
| `phase` | string | Agent that produced this output |
| `status` | `ok` \| `partial` \| `failed` | Completion state |
| `data` | object | Phase-specific contract (below) |
| `summary` | string | One-line human summary |
| `artifacts` | string[] | Paths **this agent** wrote this invocation. Compose: the cascade doc, `_state/items.json`, rewritten child docs. Research/challenge: empty — skill persists those reports. |

### PhaseError

```json
{
  "code": "AMBIGUOUS_ACTION",
  "message": "human-readable",
  "details": {}
}
```

Used by input-resolution and orchestrator hard-stops. Agents return `status: failed` with `data.error` matching this shape when execution cannot continue.

### ClarificationItem

Shared across compose, research, and challenge agents:

```json
{
  "id": "c-001",
  "question": "Who is the primary buyer vs user?",
  "context": "BRD lists two personas with conflicting priorities",
  "severity": "blocking|high|medium|low",
  "suggested_options": ["Enterprise IT buyer", "End-user team lead", "Both equally"],
  "level": "brd",
  "section": "stakeholders"
}
```

Agents **never** prompt the user directly. They return `clarifications_needed[]`; the skill surfaces per **effective** `payload.question_mode`:

| Effective mode | Surface |
|----------------|---------|
| `ask` | `AskQuestion` (≤ `preferences.questions_per_cycle` per address cycle) |
| `text` | Inline chat — full question prose, context, recommendation, numbered/bulleted options |
| `auto` | Per-question: skill picks `delivery` (`ask` \| `text`) via heuristic in [goal-anchor.md](../../skills/rr-requirements/refs/goal-anchor.md) § Question patterns |

Record chosen `delivery` on each surfaced clarification and raw-history turn. Loop until list is empty or user says done.

## Parsing policy

1. Agent final message must be valid JSON matching `PhaseOutput` for its phase.
2. One retry on parse failure.
3. Second failure → orchestrator hard-stop with `code: AGENT_OUTPUT_PARSE_FAILED`.

---

## Per-agent output contracts (`data` field)

### compose

Compose **must** persist `{level}.md` and merge this level into `_state/items.json`, then return a slim receipt. Compose PhaseOutput must never include `doc_content`, `items[]`, or a document body; a fat receipt means the contract failed.

```json
{
  "doc_type": "prd",
  "doc_path": "prd.md",
  "sections_completed": ["overview", "goals", "requirements"],
  "sections_incomplete": [],
  "clarifications_needed": [],
  "id_remap": {},
  "items_removed": [],
  "assumptions_used": ["a-001"]
}
```

Item identity, closed `_key_:` markdown, spec/status: [doc-standards/item-schema.md](doc-standards/item-schema.md). JSON Schema: [schemas/items.schema.json](schemas/items.schema.json). Records live in `items.json` on disk — not in this receipt. Skill refreshes `item_registry` by reading `items.json`.

| Field | Notes |
|-------|-------|
| `doc_type` | One of: `executive-summary`, `mrd`, `brd`, `prd` |
| `doc_path` | Path of the draft file this agent just wrote (`{level}.md`). Skill runs humanize before freeze. |
| `sections_completed` | Required sections with content |
| `sections_incomplete` | Required sections with gaps |
| `clarifications_needed` | `ClarificationItem[]` — non-empty blocks `status: ok` |
| `id_remap` | Old id → new id when re-composing a frozen level; empty object otherwise. Same invocation rewrites child-doc `parent:` and `items.json`. |
| `items_removed` | Ids dropped from this `doc` in `items.json` this invocation (kill/burial). Empty list otherwise. Skill already wrote `graveyard` / `reserved_ids` before compose, or updates from this list. |
| `assumptions_used` | Assumption ids referenced in doc |

`artifacts[]` on the envelope lists paths this agent wrote (`doc_path`, `items.json`, rewritten child docs).

Execution (posture required, notes ingest, sidecar prune): `skills/rr-requirements/refs/project-posture.md`, `skills/rr-requirements/refs/note-sessions.md`. Must≠MVP / MoSCoW legend: `skills/rr-requirements/refs/project-posture.md`. `reserved_ids` / ledger read-only: [decision-ledger.md](decision-ledger.md). Item records: [doc-standards/item-schema.md](doc-standards/item-schema.md).

| `status` | When |
|----------|------|
| `ok` | All required sections complete; `clarifications_needed` empty; files persisted |
| `partial` | Doc persisted but gaps remain or clarifications needed |
| `failed` | Cannot render doc (e.g. missing parent level facts) — do not persist |

### research

```json
{
  "findings": [{
    "id": "rf-001",
    "topic": "Competitive landscape",
    "summary": "",
    "citations": [{ "title": "", "url": "", "accessed": "ISO-8601" }],
    "impact": "confirms|contradicts|extends",
    "affected_docs": ["mrd", "prd"],
    "refinement_signals": [{
      "doc_ref": "mrd.md § competitors",
      "signal": "Add emerging competitor X",
      "severity": "medium"
    }]
  }],
  "clarifications_needed": [],
  "rounds_completed": 1
}
```

| Field | Notes |
|-------|-------|
| `findings` | Cited market/competitor/standards evaluation. Finding ids use `rf-` (not `r-`, which is ledger rationale) |
| `citations` | Required for each finding — no unsourced claims |
| `refinement_signals` | Suggested doc updates (skill/user applies via re-discover) |
| `clarifications_needed` | Blocking gaps that research cannot resolve without user input |

**Method inject (orchestrator):**

| Caller | `payload.research_scope` | `payload.method_ref` | Also in the payload |
|--------|--------------------------|----------------------|---------------------|
| rr-requirements | absent or `market` | absent: `skills/rr-requirements/refs/research-method.md` | — |
| rr-planner | `library_scan` | `skills/rr-planner/refs/assess.md` | `needs[]` (`{ "need", "feature", "constraints" }`), `stack[]` (names with versions) |

A `library_scan` returns one finding per need. `topic` is the need, `affected_docs` is `["solution-brief"]`, `refinement_signals[].doc_ref` is `solution-brief.md § Build or buy`, and `impact` says what the finding does to the choice the caller expected: `extends` when it expected none. Each finding also has:

```json
"options": [{
  "name": "library, service or \"build it\"",
  "covers": "", "works_with": "", "maintained": "", "license": "", "weight": "", "way_out": "",
  "size": "S|M|L|XL",
  "recommended": true
}]
```

A value nobody could check is `"unverified"`. The skill turns the options into a pick-from-options question or a default; the agent decides nothing.

| `status` | When |
|----------|------|
| `ok` | No new material findings this invocation; no blocking clarifications. `library_scan`: every need has a finding |
| `partial` | Unresolved clarifications remain, or a `library_scan` ran without web search |
| `failed` | No docs to evaluate or research scope error |

### challenge

```json
{
  "findings": [{
    "id": "bs-001",
    "doc": "prd",
    "target_doc": "prd",
    "category": "failure_modes",
    "severity": "high",
    "doc_ref": "prd.md § 3.2",
    "finding": "",
    "evidence": "",
    "recommendation": "",
    "fix_action": "flag_risk",
    "fix_level": "prd",
    "target_artifact": "doc",
    "paired_finding_id": null,
    "alternatives": []
  }],
  "comparison_tables": [{
    "decision_ref": "prd § approach",
    "options": [],
    "recommendation": ""
  }],
  "clarifications_needed": [],
  "docs_reviewed": ["prd.md"],
  "self_check_meta": {
    "dropped": 0,
    "downgraded": 0
  },
  "parent_summary": {
    "verdict": "proceed|hold|revise",
    "top_findings": ["bs-001", "bs-002"],
    "kill_assumptions": []
  }
}
```

`docs_reviewed` uses actual filenames (always `.md`). Reflects the **one target doc** scanned this invocation; when dual-stub findings exist, the orchestrator adds the partner doc filename on mirror persist — not a full-cascade array by default.

| Field | Notes |
|-------|-------|
| `findings` | Per caller blind-spots taxonomy **union** on the one target doc. Discover stems: the union still honors the target level's `defer` column — deferred hits are `park_notes` / `fix_level: prd` / `target_artifact: notes` only ([blind-spots.md](../../skills/rr-discovery/refs/blind-spots.md) Challenge rules). Judgment only when `payload.static_validation.status` is `passed` or `failed`. Ledger scan: [decision-ledger.md](decision-ledger.md) Challenge. |
| `findings[].doc` | Cascade/standing stem where the weak spot **appears** (symptom). Required. |
| `findings[].target_doc` | Stem where the fix belongs. Same as `doc` when inline. Required. |
| `findings[].doc_ref` | Human locator (`prd.md § 3.2`). Keep even when `doc` is set. |
| `findings[].fix_action` | `reword` · `refile` · `demote` · `add_constraint` · `park_notes` · `park_later` · `flag_risk` · `scope_change`. Per-lens × per-level fences in blind-spots.md. `demote`/`scope_change` are recommendations — user confirms before ledger write. |
| `findings[].fix_level` | Level/artifact that should absorb the fix. |
| `findings[].target_artifact` | `doc` \| `notes` \| `later` \| `backlog` (Plan only: the skill adds or corrects an entry in `docs/rr/decisions.yaml`). Park actions set this; inline doc edits use `doc`. |
| `findings[].paired_finding_id` | When fix ≠ symptom doc, id for the orchestrator-mirrored stub in the partner report. |
| `findings[].legal_risk_tier` | Optional. `green` \| `yellow` \| `gray` \| `red` — T6-1 shape under `assumption_debt`/`economic`. |
| `findings[].litigation_cost_benefit` | Optional. T6-1 litigation cost/benefit note, independent of legal merit. |
| `comparison_tables` | When single-option decisions lack alternatives analysis |
| `prior_status` | Re-attest only: `[{id, status: resolved\|partial\|open, evidence}]` per prior finding id |
| `carried` | Re-attest only: findings in untouched, previously scanned text; non-blocking below `high` |
| `clarifications_needed` | Questions that block severity assessment. Discover stems: only questions passing the Clarification probe ([challenge-method.md](../../skills/rr-discovery/refs/challenge-method.md)) |
| `docs_reviewed` | Target doc scanned this invocation (`.md` filename) |
| `self_check_meta` | Counts from mandatory pre-return self-check (`grounding` · `level_fit` · `action_fit` · `non_duplicate` · `distance` · `candor`). Failures dropped or downgraded before persist. |
| `parent_summary` | **Compact reviewer contract for the parent skill** — verdict + top finding ids + kill-assumptions only. Full narrative lives in `_state/{stem}.challenge.report.md`. Parent must not re-ingest the full report body into chat. |

**Method inject (orchestrator):**

| Caller / target | Inject into Task prompt |
|-----------------|-------------------------|
| Discover (`executive-summary` \| `mrd` \| `brd`) | `skills/rr-discovery/refs/challenge-method.md` |
| Plan (`prd` \| `architecture` \| feature deltas / AC) | `skills/rr-requirements/refs/challenge-method.md` (technical pre-mortem **and** red-team) |

Input (on `PhaseInput.payload`, not in this `data` object): `static_validation` = `{ "status": "passed|failed|skipped", "errors": [] }` from `validate_planning.sh`. `PhaseInput.level` = target stem. Static vs judgment: [success-criteria.md](success-criteria.md).

| `status` | When |
|----------|------|
| `ok` | Full taxonomy union scan complete on the one target doc |
| `partial` | Target doc unreadable or clarifications pending |
| `failed` | No target doc found in scope or `PhaseInput.level` missing/invalid |

---

## NormalizedPayload reference

Shape and field rules: `skills/rr-requirements/refs/input-resolution.md`. Embedded as `PhaseInput.payload`. Includes `route` (`from-0` / `resume` / `continue-discover` / `start-change` / `continue-change` / `continue-next-track` / `ask`) and `--change` selectors `change_section` / `change_target`.
