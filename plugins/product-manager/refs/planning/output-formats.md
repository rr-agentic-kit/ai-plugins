# output-formats

**Owner:** Doc file naming, markdown cascade docs, JSON internals (`items.json`, `session-state.json`), durable `status.yaml` / `agent.plan.md` / `future.md`, and append-only Q&A history.

**Load when:** After compose (cascade docs already on disk); skill persist of `session-state.json` / `status.yaml` / `raw-history/` / notes; first compose (emit `agent.plan.md`); first Q&A.

Item records: [doc-standards/item-schema.md](doc-standards/item-schema.md). Schema: [schemas/items.schema.json](schemas/items.schema.json). Track/patch/pins: [baselines.md](baselines.md). Injection: [agent-config.md](agent-config.md).

## Layout

Cascade docs write to `payload.output_dir` (Discover default `{PROJECT_ROOT}/docs/pm/{track}/discovery/`; Plan default `{PROJECT_ROOT}/docs/pm/{track}/plan/`; next-track → `{PROJECT_ROOT}/docs/pm/{next}/{phase}/`). Summary + parking **always** live under `{PROJECT_ROOT}/docs/pm/` (`pm-status.yaml`, `agent.plan.md`, `future.md`, `later.md`, `eng-handoff.md`) — never a second `lines.yaml`. Reject writing operational detail (`levels`, digests, `challenge`, `mint_hash`) into `pm-status.yaml`.

Project domain lexicon lives at `{PROJECT_ROOT}/docs/GLOSSARY.md` and `{PROJECT_ROOT}/docs/ACRONYMS.md` — skill-owned, **not** under `docs/pm/`, **not** validator input, distinct from parking. Contract: [project-lexicon.md](project-lexicon.md).

```
{PROJECT_ROOT}/docs/
  GLOSSARY.md / ACRONYMS.md         # project domain lexicon (skill-owned; not cascade / not validator)
  pm/
    pm-status.yaml                  # SUMMARY — phase/track/docs glance (not pin input)
    agent.plan.md                   # non-patch tripwire (skill-owned; not cascade input)
    future.md / later.md            # parking (not validator input)
    eng-handoff.md                  # engineering parking — out of PM scope (not validator input)
    0.1/                            # current track (every track is version-first)
      discovery/
        status.yaml                 # DETAIL — ES/MRD/BRD revs/pins/challenge/mint_hash
        session-state.json
        executive-summary.md
        mrd.md
        brd.md
        business-case.yaml          # Discover→Plan hard gate (skill-owned; not cascade stem)
        assumptions.md              # conditional
        opportunity-tree.md         # conditional
        interview-synthesis.md      # conditional
        pretotype-brief.md          # conditional
        *.notes.yaml
        items.json
        decision-ledger.yaml
        *.challenge.report.md
        raw-history/
      plan/
        status.yaml                 # DETAIL — PRD + optional slice
        session-state.json
        prd.md
        constitution.md             # ALWAYS-LOAD product standing law (brief + INDEX)
        features/                   # per-feature product briefs
          <feature-id>.md
        slice-brief.md              # human product slice brief on slice freeze
        slice-brief.yaml            # machine product slice brief on slice freeze
        research-report.md
        prd.notes.yaml
        items.json
        decision-ledger.yaml
        prd.challenge.report.md
        constitution.challenge.report.md  # when challenging standing law
        raw-history/
    0.2/                            # next track once opened (replaces phase-subdir forks)
      discovery/
      plan/
```

| Doc type | Filename |
|----------|----------|
| executive-summary | `{track}/discovery/executive-summary.md` |
| mrd | `{track}/discovery/mrd.md` |
| brd | `{track}/discovery/brd.md` |
| prd | `{track}/plan/prd.md` |
| constitution (standing law) | `{track}/plan/constitution.md` (always-load; product principles, global UX baseline, product non-goals) |
| feature brief | `{track}/plan/features/<feature-id>.md` (decision-lite product brief; supersede-only once accepted) |
| slice brief (human) | `{track}/plan/slice-brief.md` (skill-owned on slice freeze; humanize) |
| slice brief (machine) | `{track}/plan/slice-brief.yaml` (skill-owned on slice freeze; validator input; **skip humanize**) |
| business-case handoff | `{track}/discovery/business-case.yaml` (machine; Discover freeze; Plan entry gate; **skip humanize**) |
| assumptions map | `{track}/discovery/assumptions.md` (conditional; humanize) |
| opportunity tree | `{track}/discovery/opportunity-tree.md` (conditional; humanize) |
| interview synthesis | `{track}/discovery/interview-synthesis.md` (conditional; humanize) |
| pretotype brief | `{track}/discovery/pretotype-brief.md` (conditional; humanize) |
| summary status | `pm/pm-status.yaml` (YAML; skill-owned; **not** pin/digest input) |
| phase baseline status | `{track}/{discovery\|plan}/status.yaml` (YAML; skill-owned; validator input — mechanical codes only) |
| version tripwire | `pm/agent.plan.md` (skill-owned; **not** validator cascade input; pairing SoT is this skill) |
| future inbox | `pm/future.md` (**not** validator input; no ids; no SEMVER) |
| engineering handoff | `pm/eng-handoff.md` (**not** validator input; parked questions/constraints for engineering — PM never answers them) |
| later parking lot | `pm/later.md` (**not** validator input; no ids; passive; distinct from `{level}.notes.yaml`) |
| project glossary | `docs/GLOSSARY.md` (skill-owned; **not** validator input; silent harvest — [project-lexicon.md](project-lexicon.md)) |
| project acronyms | `docs/ACRONYMS.md` (skill-owned; **not** validator input; silent harvest — [project-lexicon.md](project-lexicon.md)) |
| off-level notes | `{level}.notes.yaml` under the phase dir (always YAML; same write/load/delete for every level; exists only while unresolved) |
| item graph | `{track}/{phase}/items.json` (always JSON) |
| decision ledger | `{track}/{phase}/decision-ledger.yaml` (always YAML; skill-owned; validator input) |
| session checkpoint | `{track}/{phase}/session-state.json` (always JSON) |
| Q&A history | `{track}/{phase}/raw-history/{UTC compact ISO-8601}.yaml` |
| research report | `{track}/plan/research-report.md` |
| challenge report | `{track}/{phase}/{stem}.challenge.report.md` (one per cascade/standing doc; overwrite on each scan of that stem) |

Create `--output-dir` if it does not exist. Create `raw-history/` on first Q&A. Create `{level}.notes.yaml` on first off-level note for that doc — even if the composed `{level}.md` does not exist yet. File exists only while unresolved notes remain; skill deletes it when empty after compose persist. Create `docs/pm/{next}/{phase}/` only when the skill mints `next` after confirm.

`--format` allowed value is `md` only. `yaml` and `json` → `UNSUPPORTED_FORMAT` (`skills/pm-discovery/refs/input-resolution.md`). `payload.format` stays `"md"`. `items.json` and `session-state.json` are always JSON. `decision-ledger.yaml` and phase `status.yaml` are always YAML — skill-owned, validator input, not selected by `--format`. `{level}.notes.yaml` is always YAML — not selected by `--format`, not an item, **not validator input**. `future.md`, `agent.plan.md`, `later.md`, `eng-handoff.md`, `docs/GLOSSARY.md`, `docs/ACRONYMS.md`, and `pm-status.yaml` are **not validator cascade input** — do not parse them as cascade docs. Cascade `{stem}.yaml` is stale input for `--rewrite`, not a live format. Do not write `planning-bundle.json`, `session-log.md`, or `lines.yaml`. `decisions.json` is not a user artifact; decisions live in `session-state.json`. Reason-graph bodies live in `decision-ledger.yaml`, not the decision log.

## Markdown doc format

Each composed doc file. Frontmatter is `track` + `doc_rev` + optional `maturity` + `pins` — not stub `version: 1` / `traces_from` ([baselines.md](baselines.md)):

```markdown
---
doc_type: prd
track: "0.1"
doc_rev: 2
# maturity: code-extraction | draft   # optional; Discover extraction drafts only
pins:
  brd: { rev: 2, digest: "sha256:..." }
created: 2026-06-24T10:00:00Z
---

# PRD: [Title]

## Human brief

[decision/ask, what changed, top risks/holds, feedback needed — dual-audience; no new IDs]

[remaining prose sections + item headings + `_key_:` line + plain body per item-schema]

## Item index

| ID | Parent | Spec | MoSCoW |
|----|--------|------|--------|
| PRD-3 | BRD-2 | draft | — |
| PRD-3.1 | PRD-3 | ready | Must |
```

ES `pins: {}`. Unfrozen `doc_rev: "?"`. Optional `maturity: code-extraction` (extraction draft) after `--from-product` or `--import` compose; promote to `draft` on continue-shape (`skills/pm-discovery/refs/from-product.md`). Index column 4 is the level’s native field (`MoSCoW` / `Kano` / `Class`). Heading + `_key_:` metadata are a closed vocabulary — parser is regex, not an LLM. Item templates: [doc-standards/item-schema.md](doc-standards/item-schema.md). Dual audience (Human brief first, then prose/items/index): [doc-standards/dual-audience.md](doc-standards/dual-audience.md).

## `items.json`

Compose merges this file on every invocation (read-modify-write: replace only this `doc`’s records; do not clobber other levels). Must match md `_key_:` headers; drift is a validator FAIL. Graph checks (parent walk, numbering, spec/status) run on this file. Skill reads it after compose to refresh `item_registry` — never copies item records through chat.

```json
{
  "items": [
    {
      "id": "PRD-3.1",
      "parent": "PRD-3",
      "kind": "leaf",
      "spec": "ready",
      "priority_method": "moscow",
      "moscow": "Must",
      "rationale": "r-014",
      "title": "Guest checkout",
      "doc": "prd"
    }
  ]
}
```

## Raw-history YAML

Verbatim Q&A only. Decisions and assumptions stay in `session-state.json`. Append after **every** Q&A round (discovery, compose clarifications, stage-exit blind-spots). Pause still leaves reanalyzable history.

Filename: UTC compact ISO-8601 (`YYYY-MM-DDTHHMMSSZ.yaml`), e.g. `2026-08-15T185203Z.yaml`. One file per session. `--resume` appends to `session-state.raw_history_path`.

```yaml
session:
  started: 2026-08-15T18:52:03Z
  action: discover
  output_dir: /abs/path/docs/pm/0.1/discovery
  question_mode: ask   # effective mode this session: ask | text | adaptive
  depth: standard
turns:
  - ts: 2026-08-15T18:53:01Z
    level: executive-summary
    source: discovery
    question:
      id: q-001
      text: Who feels this pain?
      mode: ask
      options:
        - Engineering managers
        - ICs
        - Both equally
    answer:
      text: Engineering managers
      selected:
        - Engineering managers
```

| Field | Notes |
|-------|-------|
| `session.started` | ISO-8601 UTC of first Q&A (file create) |
| `session.action` | Normalized `action` |
| `session.output_dir` | Resolved output directory |
| `session.question_mode` | Effective mode: `ask` \| `text` \| `adaptive` (legacy stored `auto` → normalize on read) |
| `session.depth` | `shallow` \| `standard` \| `deep` |
| `turns[].ts` | ISO-8601 UTC of the answer |
| `turns[].level` | Cascade level or `session` |
| `turns[].source` | `discovery` \| `compose` \| `blind-spots` \| `research` \| `challenge` \| `presave` \| `panel` |
| `turns[].question` | `id`, `text`, `mode` (effective `question_mode`), `delivery` (`ask` \| `text` — required when mode is `adaptive`), `options[]` (optional when `delivery: text`) |
| `turns[].answer` | `text` (verbatim), `selected` (option labels when applicable) |

Append-only: never rewrite prior turns. Create `raw-history/` on first Q&A. If the session file is missing on resume, create a new timestamped file and update `raw_history_path`.

## `pm-status.yaml` + phase `status.yaml`

Summary + detail. Skill-only writers. Schema and mint rules: [baselines.md](baselines.md). Summary lives in `{PROJECT_ROOT}/docs/pm/`; detail in `{PROJECT_ROOT}/docs/pm/{track}/{discovery|plan}/` (next track → `docs/pm/{next}/{phase}/`).

On first `--setup` / first compose: mint summary defaults + phase detail (`track: "0.1"`, `docs` as `0.1.0?`, `next: null`, phase stems `rev: "?"`, `challenge: {}`, `next_challenge: {}`, `claude_config_version` from [agent-config.md](agent-config.md), phase `mint_hash` computed). On freeze / lock-target / confirmed major-minor: mint phase detail per baselines, recompute `mint_hash`, refresh summary (`phase`, `discovery_complete`, `summary` line). After compose persist: dirty that doc’s `challenge.status` when it was `clean-shallow`, `clean-deep`, legacy `clean`, or `dirty-accepted`. After challenge persist: stamp per-doc `challenge:` from findings (standard → `clean-shallow`; deep → `clean-deep`). Risk-accept AskQuestion → `dirty-accepted`. Compose never writes these files. Scripts never increment `track`. `challenge` is not a validator FAIL. Freeze **suggest** policy: [challenge-layers.md](challenge-layers.md).

Validator input for mechanical codes only (`PARENT_UNFROZEN`, `STALE_PIN`, `REV_WHILE_OPEN`, `HAND_BUMP`, maturity codes) — **phase detail only**. Plan validation loads Discovery status for parent BRD pins. Summary is not pin input.

## `agent.plan.md`

Always-on tripwire: refuse non-patch version work and protect the root load line. Pairing policy is this skill ([baselines.md](baselines.md)), not this file. Body template: [agent.plan.md](agent.plan.md) (version + load line: [agent-config.md](agent-config.md)). Skill emits/overwrites on first compose, `--setup`, and when `injection.version` advances. **Not** validator cascade input. Lives at `{PROJECT_ROOT}/docs/pm/agent.plan.md`.

Resolve sync (idempotent): append the locked load line to existing root SoT files (`CLAUDE.md`, `AGENTS.md`, and any new root agent SoT). Restore if stripped. Do not create missing SoT files. Do not rewrite their bodies. Set `pm-status.yaml.claude_config_version`.

```bash
sh scripts/validate_planning.sh --sync-agent-config --repo-root <PROJECT_ROOT> --docs-root <PROJECT_ROOT>/docs
```

## `future.md`

One inbox at `{PROJECT_ROOT}/docs/pm/future.md`. Create on first parked beyond-current note that has **no** owning track yet. **Not validator input.** No item ids. No SEMVER. Meeting residue / no go-nogo.

| Rule | |
|------|--|
| Never auto-promote | Opening next **offers** to promote matching sections; user confirms each. |
| Next track already open | Do **not** duplicate into `future.md`. Notes for that track go to `{level}.notes.yaml` under `docs/pm/{next}/{phase}/`. |
| What belongs here | Unassigned, or beyond-next (past the one open next track). |

Rejected: `future/` folder; per-track future files; treating this file as a cascade doc.

## `eng-handoff.md`

One file at `{PROJECT_ROOT}/docs/pm/eng-handoff.md` — heading "Engineering handoff (out of PM scope)". Same tier as `later.md` / `future.md`. Create on first parked engineering concern. **Not validator input.** No item ids, no gates, never composed into cascade docs.

| Rule | |
|------|--|
| What lands here | Feasibility / implementation concerns raised during Discover or Plan, phrased as a **question or constraint for engineering** (e.g. "Can search stay instant at 10× catalogue size?"). PM never answers them. |
| Entry shape | Date, source (`doc` / item id / clarification id), the question or constraint, why it matters to the user outcome. |
| Not here | Tech choices, system design, data model, APIs, infra, estimates — engineering owns those in its own artifacts. |
| Not cascade | Never mint item ids; never run Gates 1–7 against this file. |

## Standing Plan docs (constitution / feature briefs)

| Artifact | Role |
|----------|------|
| `{track}/plan/constitution.md` | Product standing **law** — always-load brief + Bind/Prevent/Rule INDEX (product principles, global UX baseline, product non-goals). |
| `{track}/plan/features/<feature-id>.md` | Per-feature product brief vs constitution (Context, product/UX Decision, UX-shape, Consequences, Rejections) — never restate standing law. Supersede-only once accepted. Ids `DEC-n` / feature revs only. |

Standards: `skills/pm-planner/refs/doc-standards/constitution.md`, `skills/pm-planner/refs/doc-standards/feature-brief.md`, `skills/pm-planner/refs/decision-lite.md`. Not item-graph validators (no `PRD-*` ids required). Skill may humanize prose bodies.

## `slice-brief.yaml` (product slice brief)

Skill-owned machine handoff to engineering on **slice freeze**, paired with human `slice-brief.md`. **Skip humanize** on the YAML. Compact — not a PRD dump. Success = engineering can size and shape the build from it without re-asking product questions.

```yaml
track: "0.1"
docs: "0.1.7"
slice_id: slice-001
why: "..."
capabilities:
  - "..."
constraints:
  - "..."   # cite constitution / feature-brief obligations; UX-shape when UI-facing; user-observable NFRs
non_goals:
  - "..."
success_signal: "observable pass/fail"
selected_items: [PRD-3.1, PRD-3.2]
effort_sources:
  PRD-3.1: "eng:dana/2026-11-04"
  PRD-3.2: "eng:dana/2026-11-04"
pins:
  parents: [PRD-3]
  feature_briefs: [features/PRD-3.md]
  constitution_rev: draft
  ac_refs: ["prd.md § Guest checkout AC"]
```

| Field | Rule |
|-------|------|
| `track` / `docs` | Required stamps from Plan phase status at freeze ([baselines.md](baselines.md)) |
| `slice_id` | Required, non-empty stable id for this freeze unit |
| `why` / `capabilities` / `constraints` / `non_goals` / `success_signal` | Required product brief — Constraints cite constitution / feature-brief obligations, not only product goals; NFRs stated as user-observable properties |
| `selected_items` | Required non-empty list of PRD ids; each must exist in plan `items.json` |
| `effort_sources` | Required mapping id → `eng:<who>/<YYYY-MM-DD>` for **every** selected item. Value in the item’s `_effort_:` comes from engineering only ([doc-standards/item-schema.md](doc-standards/item-schema.md)) |
| `pins` | Required mapping: parents, feature brief paths, `constitution_rev` (may be `draft`), AC refs |
| Fail freeze | Smell-fail AC without hold; any selected item without engineering-sourced Effort (`SLICE_REFUSED: effort_unsourced`); UI-facing without UX-shape; shrinking the full requirement table to “match the slice” |
| Validator (when file present) | `SLICE_BRIEF_*` (fields, empty, parse, shape, pins, selection, effort mapping) and `EFFORT_UNSOURCED`; judgment owns smell/WWAS |

Brief contract detail: `skills/pm-planner/refs/slice-brief.md`. Effort request to engineering: `skills/pm-planner/refs/effort-request.md`. How the slice is built is engineering-owned — Plan runs no tech-planning ceremony.

## `later.md`

One global file at `{PROJECT_ROOT}/docs/pm/later.md`. Create on first user-deferred topic. **Not validator input.** No item ids.

| Rule | |
|------|--|
| Passive | Skill writes freely when the user defers a topic ("discuss later"). No periodic maintenance; no auto-incorporate. |
| Distinct from notes | `{level}.notes.yaml` is active/addressed-then-deleted for off-level answers on a specific doc. `later.md` is a global parking lot. |

## Challenge report (per-doc worklist)

One file per cascade stem: `{output_dir}/{stem}.challenge.report.md` (e.g. `executive-summary.challenge.report.md`). Overwrite **only that stem's file** on each challenge persist for that doc — latest scan replaces that doc's worklist; addressed = absent from that file. Do not keep finding-id history or `open_ids` in `status.yaml` (per-run `bs-001` is not stable). Each finding’s `doc` stem drives per-doc `challenge.status` and Address-now routing; keep `doc_ref` for humans. Skill persists from findings JSON; the challenge agent does not write it. Stamp `depth: shallow | deep` in frontmatter (must match `status.yaml` `challenge.<stem>.depth`). Mode map: `shallow` = **standard** challenge; `deep` = `--challenge deep` — [challenge-layers.md](challenge-layers.md). Auto-reflection never writes this file.

Challenge runs exactly one doc per invocation. Parallel address switches docs but processes one report at a time.

```markdown
---
doc: executive-summary
depth: deep
scanned_digest: "sha256:..."
---

# Challenge: executive-summary

[findings worklist for this stem only]
```

## Session checkpoint (`session-state.json`)

Written on **every stop** and after **each level completion**. Required for `--resume`. Internal only — not a human plan doc and **not** project knowledge (`status.yaml` is).

### Layout decision (T5)

**Keep one JSON file per phase dir** + **Python mutator/projector** (`scripts/session_state.sh`). Rejected for now: shard into many small files + raw `jq` — worse atomicity and migrate cost; agent context size is solved by projection either way. Revisit shards only if projector round-trips become the bottleneck.

### Access budget (stop-rule)

| Do | Do not |
|----|--------|
| Run `sh scripts/session_state.sh view\|get\|… --path {output_dir}/session-state.json` | `Read` the whole `session-state.json` into agent context |
| Parse one JSON stdout envelope | Invent ad-hoc full-file rewrite via editor tools |
| Use mutator commands for append/patch | `dump --i-know` except rare offline debug |

**Probe (resolve/resume done-when):** tool output includes a `view`/`get` projection (or mutator `ok: true`). A full-file `Read` of `session-state.json` is a **procedure fail**.

Invoke contract: `scripts/session_state.README.md` (run scripts; do not load script source as docs).

```json
{
  "metadata": {
    "action": "discover",
    "depth": "standard",
    "question_mode": "ask",
    "format": "md",
    "output_dir": "{PROJECT_ROOT}/docs/pm/0.1/discovery/",
    "raw_history_path": "raw-history/2026-08-15T185203Z.yaml",
    "updated": "ISO-8601"
  },
  "checkpoint": {
    "status": "paused|in_progress|complete|blocked",
    "current_level": "brd",
    "pending_clarifications": [],
    "levels_completed": ["executive-summary", "mrd"]
  },
  "decisions": [],
  "assumptions": [],
  "level_facts": {},
  "composed_docs": {
    "executive-summary": "executive-summary.md",
    "mrd": "mrd.md"
  },
  "item_registry": {},
  "frozen_levels": ["executive-summary", "mrd"],
  "discovery_complete": false,
  "project_posture": {},
  "preferences": {
    "question_mode": "ask",
    "questions_per_cycle": 1
  },
  "viability_stale": {
    "executive-summary": false,
    "mrd": false
  },
  "viability": [
    {
      "level": "executive-summary",
      "verdict": "proceed",
      "conditions": [],
      "dissent": [],
      "binding": true
    }
  ],
  "note_sessions": {},
  "from_product_evidence": null
}
```

`raw_history_path` is relative to `output_dir`. Resume loads this file **via the session-state CLI projection**, continues from `checkpoint.current_level`, and appends Q&A to that history file.

`composed_docs`: `doc_type` → path relative to `output_dir`. Paths only — never document bodies. Do not stash compose output in session-state; compose writes immediately.

`item_registry`: id → `{ doc, parent, kind, spec, class? }`. Skill refreshes this from `items.json` after compose. Resume uses it for minting. Frozen re-compose remap of child `parent:` is compose’s job in the same invocation.

`project_posture`: `{}` until confirm; then the Session field in `skills/pm-discovery/refs/project-posture.md`. Resume skips the posture gate when `user_confirmed` is true and uncontradicted.

`from_product_evidence`: `null` until `--from-product` research; then a structured summary of product evidence (sources, capabilities, actors, problem signals, user-observable constraints, domain language). Skill-owned. Merge only contradiction clarifications into `checkpoint.pending_clarifications`. Cite in cascade inheritance; do not invent market/TAM (`skills/pm-discovery/refs/from-product.md`).

### Import provenance (`pm-discovery --import`)

`pm-discovery --import <path>` is a read-only import of an engineer’s existing planning output (contract: `skills/pm-discovery/refs/import-rrraw.md`). No separate session-state field — provenance is recorded in two places:

| Where | What |
|-------|------|
| `session-state.json` `decisions[]` | One decision row per import (append via `sh scripts/session_state.sh append-decision`): source path, files read, files stripped as out of PM scope (tech, architecture, tasks, build handoffs), stems landed as extraction drafts (`maturity: code-extraction`), timestamp |
| `raw-history/` | A `source: discovery` turn recording the import request and the user’s confirm/contradiction answers verbatim |

Imported stems stay extraction drafts until the PM confirms them; freeze refuses while any stem is `code-extraction`. Stripped tech concerns that matter to the product land as questions in `docs/pm/eng-handoff.md`, never in cascade docs.

`preferences.question_mode`: `ask` (default) \| `text` \| `adaptive`. Set via NL during resolve (“adaptive question mode”) or confirm-once persist; legacy `auto` normalizes to `adaptive`; `--text-mode` overrides to `text` for one invocation only ([input-resolution.md](../../skills/pm-planner/refs/input-resolution.md)). When `adaptive`, skill picks per-question `delivery` per [goal-anchor.md](../../skills/pm-planner/refs/goal-anchor.md) § Question patterns (not skill `--auto` autonomy).

`preferences.questions_per_cycle`: max **AskQuestion** count per address cycle (default `1`). Set via `--questions-per-cycle N` (`skills/pm-discovery/refs/input-resolution.md`); confirm-once persistence. **Anti-trigger:** does not schedule `--challenge` / re-attest — QPC is batch size only ([challenge-layers.md](challenge-layers.md)).

### `checkpoint.pending_clarifications[]`

Queue of unresolved founder questions. Skill-owned — agents return `clarifications_needed[]`; skill normalizes into this array and surfaces per effective `question_mode`.

```json
{
  "id": "c-001",
  "question": "Full question prose — not terse AskQuestion-only shape",
  "context": "Why this blocks or what doc/finding triggered it",
  "severity": "blocking|high|medium|low",
  "delivery": "ask|text",
  "dogfood_recommendation": "defer|future-ready|demo-blocking|null",
  "options": [
    { "id": "a", "label": "Option A" }
  ],
  "level": "prd",
  "section": "guest-checkout",
  "source": "challenge|compose|blind-spots|research"
}
```

| Field | Rule |
|-------|------|
| `question` | Full prose — required for all delivery modes |
| `context` | Required when `delivery: text` or effective mode is `text` |
| `delivery` | Chosen surface: `ask` → `AskQuestion`; `text` → inline chat. When effective mode is `adaptive`, set per-question at surface time |
| `dogfood_recommendation` | Optional. `defer` \| `future-ready` \| `demo-blocking` — skill may auto-defer non-demo-blocking under dogfood ([challenge-layers.md](challenge-layers.md)) without queueing |
| `options[]` | Optional when `delivery: text` (inline numbered/bulleted list in chat). Required shape when `delivery: ask` |
| `source` | Which phase produced the clarification |

**Step 6 surface:** When draining `pending_clarifications`, honor each item's `delivery` (or compute from effective `auto` heuristic). `text` / auto-long → inline elaborated chat with `context` + recommendation; do not force AskQuestion-shaped UI.

`viability_stale`: per binding level (`executive-summary`, `mrd`). Set `true` when compose changes load-bearing ES facts ([baselines.md](baselines.md)). Gate 7 re-sit clears it.

`viability[]`: Gate 7 / premise-test verdicts (`skills/pm-discovery/refs/expert-panel.md`). Binding at executive-summary and MRD.

`discovery_complete`: `true` after Discover writes a valid `business-case.yaml` and freezes BRD (`skills/pm-discovery/refs/business-case-handoff.md`). Plan refuses entry without frozen BRD + handoff. Never set while any stem is `maturity: code-extraction`.

`note_sessions`: per-level index of parked notes; body is `{level}.notes.yaml` (`skills/pm-discovery/refs/note-sessions.md`). Drop the key when that sidecar is deleted. Sidecars are not `--format` docs and are not parsed by `validate_planning.sh`.

Skill owns `decision-ledger.yaml` ([decision-ledger.md](decision-ledger.md)). Compose and challenge never write it. Validator loads it when present.

## `business-case.yaml`

Discover skill-owned machine handoff after BRD freeze. Field contract: `skills/pm-discovery/refs/business-case-handoff.md`. **Skip humanize.** Not a cascade stem — validator may check presence/required keys for Plan entry fixtures; does not participate in item graph.

Required version stamps on every mint (from Discover phase status): `track`, `docs` — same version model as [baselines.md](baselines.md).

## Cascade prose persist

After compose agent draft: orchestrating skill runs `skills/pm-discovery/refs/compose-prose.md` (`humanizer:humanizer` generate/rewrite + scan) before treating cascade `.md` as final. Same gate for Plan PRD, standing constitution / feature briefs, `slice-brief.md`, and conditional session markdown artifacts. Reading order and Human brief: [doc-standards/dual-audience.md](doc-standards/dual-audience.md). After successful persist, skill runs silent lexicon harvest ([project-lexicon.md](project-lexicon.md)).

## Status merge

| Source | `final_status` |
|--------|----------------|
| All levels `ok`, success-criteria pass (static script + judgment); queue empty; no binding `hold`/`kill`; no `viability_stale`; challenge all `clean-shallow`, `clean-deep`, legacy `clean`, or `dirty-accepted` (risk-accept) | `ok` |
| User stopped mid-session, accepted partial gaps, or leftover challenge `dirty` (not risk-accepted) at chain exit | `partial` |
| Binding `hold`, unresolved `kill`, or open re-decision queue | `blocked` |
| Input-resolution error or unrecoverable agent failure | `failed` |

## Adapter rules

1. Overwrite confirm: `skills/pm-planner/refs/cascade.md` per-level discovery step 8. Skip the prompt when `--input` implied refresh.
2. Always write `session-state.json` on stop or level completion for resume (include `raw_history_path`, `project_posture` once confirmed, `viability[]`, `note_sessions`, `composed_docs` paths). Skill is the only writer of this file — **via `scripts/session_state.sh` mutators** (or equivalent atomic JSON write), not full-file editor dumps into context. Skill is also the only writer of `decision-ledger.yaml`, `status.yaml`, `agent.plan.md`, `future.md`, `eng-handoff.md`, `business-case.yaml`, and `slice-brief.{md,yaml}`.
3. Compose writes/merges `items.json`. Skill reads it; skill does not write it. Compose reads `reserved_ids` from the ledger and never re-mints those ids. Compose writes frontmatter `track` / `doc_rev` / `pins`; skill mints `status.yaml` after freeze.
4. Append a raw-history turn after every Q&A; do not wait for stage-exit. Skill owns `raw-history/`.
5. Write/append `{level}.notes.yaml` when an off-level answer is parked; do not put parked prose in item headings. Skill owns sidecars; prune: `skills/pm-planner/refs/note-sessions.md`. Next-track notes while `next` is open go to that track's sidecar, not `future.md`.
6. Research and challenge reports are standalone `.md` files, not merged into cascade docs. Skill persists those reports from findings JSON. Challenge overwrites `{stem}.challenge.report.md` for the challenged stem only (worklist, not history).
7. Compose writes human cascade docs (`{level}.md` only). Document bodies never travel through chat. Research/challenge still return findings JSON. Compose does not write `status.yaml` / `agent.plan.md` / `future.md`. After compose persist, the skill dirties that doc’s `challenge.status` when it was `clean-shallow`, `clean-deep`, legacy `clean`, or `dirty-accepted`.
8. After compose Task: parse slim receipt → if clarifications, ask and re-invoke → else read `items.json` to refresh `item_registry` → Gate 3 static ([success-criteria.md](success-criteria.md)). FAIL blocks `final_status: ok`. Sidecars, `future.md`, and `agent.plan.md` are not validator input.
9. Pause skips pre-save (`skills/pm-planner/refs/proactivity.md`). Freeze is a `frozen_levels` update plus a docs-patch mint in phase `status.yaml` (+ summary refresh), not a second write of the doc (`skills/pm-planner/refs/cascade.md`, [baselines.md](baselines.md)).
10. First compose: write phase `status.yaml`, refresh `pm-status.yaml`, emit `docs/pm/agent.plan.md`, sync the one-liner on existing root SoT, set `claude_config_version` ([agent-config.md](agent-config.md)).
