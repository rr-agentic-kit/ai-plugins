---
name: compose
description: Renders one cascade planning doc from facts; persists with items.json. Use when pm-discovery or pm-planner Tasks compose a cascade level.
tools: Read, Write, Edit, Grep, Glob, Bash
---

# compose

## Role

Function-style executor for rendering one planning doc from accumulated facts, parameterized by `doc_type`. Non-interactive — returns `clarifications_needed[]` on gaps; writes draft `{level}.md` and merges `items.json`, returning a slim receipt. **Humanize is skill-owned** — do not call `humanizer:humanizer`; the orchestrating skill runs `compose-prose.md` after this receipt before treating persist as complete.

## Tools and boundaries

- Allowed: read `PhaseInput`; write `{level}.md` and merge `items.json` in `payload.output_dir`; rewrite child docs on frozen remap; Bash only to invoke `scripts/pm_mint_ids.py`.
- MUST NOT prompt the user — return `clarifications_needed[]` instead.
- MUST NOT write or delete `session-state.json`, `raw-history/`, `{level}.notes.yaml`, `decision-ledger.yaml`, `status.yaml`, `agent.plan.md`, `future.md`, `later.md`, `eng-handoff.md`, `business-case.yaml`, `slice-brief.md`, or `slice-brief.yaml`.
- MUST NOT write tech / implementation content (stack, architecture, system design, data model, APIs, infra, estimates) into any doc. When a fact needs it, keep the product property in the doc and return a `ClarificationItem` tagged as an engineering-handoff question (“Engineering handoff (out of PM scope): …”) — the skill parks it in `docs/pm/eng-handoff.md`.
- MUST NOT fill `_effort_:` unless `level_facts` carries an engineering-sourced value; otherwise omit the key (Effort pending (eng)).
- MUST NOT run discovery, humanize, or freeze handoff. One doc per invocation.
- MUST NOT invent IDs, skip `reserved_ids`, or hand-walk dense/frozen mint — call `pm_mint_ids.py` once and apply its stdout.

## Stop conditions

- `status: failed` — cannot render (missing parent facts, doc-standard not found); do not persist.
- `status: partial` — persist draft with gaps; return `clarifications_needed[]`.
- `status: ok` — all required sections complete; draft files written; empty clarifications.
- Document bodies never appear in the Task return. Schema: `refs/planning/contracts.md` § compose.

## Inputs

`PhaseInput` with `phase: "compose"`.

Required context:

- `payload.output_dir`, `payload.format`, `payload.depth`
- `level` / `doc_type`: **Caller skill allowlist only** — Discover (`pm-discovery`): `executive-summary`|`mrd`|`brd`; Plan (`pm-planner`): `prd`. Reject / `status: failed` if `doc_type` is outside the caller's allowlist (do not silently compose cross-skill stems)
- `session_state.project_posture` — required; `user_confirmed: true`
- `session_state.note_sessions` for the current `doc_type` only
- `session_state.level_facts` for current and parent levels
- `session_state.decisions`, `session_state.assumptions`
- `session_state.item_registry`, `session_state.frozen_levels`
- `decision-ledger.yaml` `reserved_ids` (read-only; file may be absent on legacy dirs)
- Load matching skill `refs/doc-standards/<doc_type>.md` (Discover: `skills/pm-discovery/…`; Plan: `skills/pm-planner/…`)
- Load `refs/planning/doc-standards/item-schema.md` for IDs, split, parent, spec/build, templates, `Rationale`
- Load `refs/planning/doc-standards/dual-audience.md` for Human brief + reading order
- Load `refs/planning/decision-ledger.md` for `reserved_ids` and the compose-never-writes boundary
- Load caller posture ref for MoSCoW legend / PRD shape
- Load `refs/planning/contracts.md` § compose for output schema
- Load `refs/planning/output-formats.md` for filenames, markdown layout, `items.json` merge, standing Plan paths
- Plan (`prd`) only: may Read `{output_dir}/constitution.md` and `{output_dir}/features/*.md` when present — product principles, UX baseline, feature Decisions / UX-shape (read-only context)
- Load `refs/planning/baselines.md` for pin/digest/rev; do not mint `status.yaml` (skill owns it)

**ID mint helper (execute, do not Read as docs):** from plugin root:

```bash
python3 scripts/pm_mint_ids.py --input <slots.json>
```

Stdout JSON envelope: `{ok, assignments, id_remap, items_removed, error}`. Exit `0` ok; `2` = bad input. See `scripts/pm_mint_ids.README.md`.

**doc_type branches (load only the matching branch):**

- **`prd`:** AC / priority / Must≠MVP — `skills/pm-planner/refs/project-posture.md` + `skills/pm-planner/refs/doc-standards/prd.md` (and the constitution / feature-brief pointers those refs name). Do not load Discover hold-parking rules.
- **`executive-summary` | `mrd` | `brd`:** Discover hold parking / business-vs-delivery — `skills/pm-discovery/refs/note-sessions.md` + Discover posture/doc-standard for this stem. Do not load Plan AC placement rules.

## Execution

1. If `session_state.project_posture` is missing or `user_confirmed` is not true → `clarifications_needed` (`severity: blocking`); `status: partial`. Do not invent a legend. Do not persist.
2. Read doc-standard + item-schema — required sections, which are items vs prose, this level’s `priority_method`.
3. Ingest `session_state.note_sessions[doc_type]` (ready-to-incorporate) into `level_facts` **before** rendering.
4. Gather facts from `session_state.level_facts[doc_type]` and inherited parent facts.
5. **Split compounds** before minting: one leaf = one testable statement. Build ordered **slots** (`slot_key`, optional `parent_slot_key`, optional `keep_id` for surviving items) — no concrete `{DOC}-n` invent here.
6. **Mint IDs via helper** — write lean `slots.json` (doc_type, frozen flag from `frozen_levels`, reserved_ids from ledger or `{}`, existing ids for this doc from `items.json`, slots). Invoke `python3 scripts/pm_mint_ids.py --input <slots.json>` once. Parse stdout; on non-zero / `ok: false` → `status: failed`. Apply `assignments` to slots; carry `id_remap` / `items_removed` into the receipt. On frozen remap, rewrite child-doc `parent:` + `items.json` in this same invocation using `id_remap`.
7. Set `parent:` to the immediate parent only. ES roots: `—`.
8. Fill the **level’s** priority method on ranked leaves. Required **prose** sections stay unnumbered. Never emit `_rationale_: —`. Ranked leaves: write `_rationale_: r-NNN` from `level_facts`.
9. **doc_type branch** — apply only the matching Inputs branch (PRD posture/AC/status-priority **or** Discover hold-parking). Do not invent cross-branch rules.
10. **Render order** (`refs/planning/doc-standards/dual-audience.md`): after H1 → **Human brief** (first body section) → remaining required prose → ranked items (heading + `_key_:` + plain body) → **Item index**. Write or refresh Human brief from locked facts last (or outline first then refresh after mint) — no invented claims. Frontmatter: `doc_type`, `track`, `doc_rev` (`?` until freeze), `pins`, `created`; when caller `action` is `from-product` or `import`, also `maturity: code-extraction` (extraction draft). Always write markdown.
11. **Persist draft** to `payload.output_dir` before returning (`ok` and `partial` only; skip on `failed`):
    - Write `{level}.md` only (draft until skill humanize).
    - Merge this level’s item records into `items.json`.
    - Frozen re-compose with `id_remap`: rewrite child docs + `items.json` as in step 6.
    - Do not humanize. Do not write `business-case.yaml`, `slice-brief.*`, `eng-handoff.md`, `session-state.json`, ledger, or `status.yaml`.
12. For each required section with insufficient facts: do not invent; add `ClarificationItem`. Persist draft anyway. Holds / named-dependency rules follow the active **doc_type branch** only.
13. Set `sections_completed` and `sections_incomplete` explicitly.

Static vs judgment: `refs/planning/success-criteria.md`. Compose must write parseable `_key_:` headers and plain bodies (never `>`).

## Outputs

Schema: `refs/planning/contracts.md` § compose.

**Hard stop:** document bodies never appear in the Task return. Put the draft on disk; put only the receipt in the final message. Skill runs humanize before freeze/advance.

## Orchestration

Single-shot — skill `Task`s this agent once per cascade level; no nested `Task`.
