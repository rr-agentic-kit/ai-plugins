# output-formats

**Owner:** Doc file naming, markdown cascade docs, JSON internals (`items.json`, `session-state.json`), durable `status.yaml` / `agent.plan.md` / `inbox/`, and append-only Q&A history.

**Load when:** After compose (cascade docs already on disk); skill persist of `session-state.json` / `status.yaml` / `raw-history/` / notes; first compose (emit `agent.plan.md`); first Q&A.

Item records: [doc-standards/item-schema.md](doc-standards/item-schema.md). Schema: [schemas/items.schema.json](schemas/items.schema.json). Track/patch/pins: [baselines.md](baselines.md). Injection: [agent-config.md](agent-config.md).

## Layout

Directories are named by **artifact**, not by the phase or skill that writes them. An **area** is one artifact directory of a track: `business`, `requirements` or `solution`. A **phase** is a workflow phase (Discover, Plan); Discover writes `business/`, Plan writes `requirements/` and `solution/`, and the How phase (`rr-planner`) adds its designs to `solution/`, `slices/` and `tasks/`.

Cascade docs write to `payload.output_dir` (Discover default `{PROJECT_ROOT}/docs/rr/{track}/business/`; Plan default `{PROJECT_ROOT}/docs/rr/{track}/requirements/`; next-track → `{PROJECT_ROOT}/docs/rr/{next}/{area}/`). Standing Plan docs write to the sibling `{PROJECT_ROOT}/docs/rr/{track}/solution/`. Machine state of an area (status, checkpoint, item graph, ledger, notes, history, challenge reports) writes to its `_state/` — never next to the docs. Summary, tripwire and inbox **always** live under `{PROJECT_ROOT}/docs/rr/` (`status.yaml`, `agent.plan.md`, `inbox/`) — never a second `lines.yaml`.

Two files are called `status.yaml`: the **summary** `docs/rr/status.yaml` and the **area status** `docs/rr/{track}/{area}/_state/status.yaml`. Reject writing operational detail (`levels`, digests, `challenge`, `mint_hash`) into the summary.

**Older layouts** (`docs/rr/{track}/discovery/` and `plan/`, `docs/rr/rrr-status.yaml`, phase-first or flat trees) are read-only input. Run the migration before the first write: [setup.md](setup.md) § Migrate an older layout.

Project domain lexicon lives at `{PROJECT_ROOT}/docs/GLOSSARY.md` and `{PROJECT_ROOT}/docs/ACRONYMS.md` — skill-owned, **not** under `docs/rr/`, **not** validator input, distinct from parking. Contract: [project-lexicon.md](project-lexicon.md).

```
{PROJECT_ROOT}/docs/
  GLOSSARY.md / ACRONYMS.md         # project domain lexicon (skill-owned; not cascade / not validator)
  rr/
    status.yaml                     # SUMMARY — phase/track/product/docs glance (not pin input)
    decisions.yaml                  # living decision backlog (skill-owned; validator input; not CoW on open-next)
    config.yaml                     # project settings (skill-owned; not validator input; not CoW on open-next)
    agent.plan.md                   # non-patch tripwire (skill-owned; not cascade input)
    inbox/                          # parking (not validator input)
      future.md / tech.md / later.md
    slices/                         # global slice kernels (not CoW on open-next)
      {slice_id}/
        slice.yaml                  # slice kernel, written on slice freeze
        ux-flow.md                  # flow, states and Experience AC of the slice (s-ux --plan)
        brief.md                    # overview every task of the slice reads first (rr-planner)
        show-{n}.md                 # a version that was shown, and the feedback on it (rr-builder; read by rr-planner --replan)
        ux-validate.md              # walk through the Experience AC of the finished slice (rr-builder)
        validate.md                 # slice-validate report (rr-builder)
    tasks/                          # global task tree — registry.yaml + {slice_id}/ (not CoW on open-next)
    0.1/                            # current track (every track is version-first)
      business/                     # Discover output
        executive-summary.md
        mrd.md
        brd.md
        business-case.yaml          # Discover→Plan hard gate (skill-owned; not cascade stem)
        assumptions.md              # conditional
        opportunity-tree.md         # conditional
        interview-synthesis.md      # conditional
        pretotype-brief.md          # conditional
        _state/
          status.yaml               # DETAIL — ES/MRD/BRD revs/pins/challenge/mint_hash; owner: rr-discovery
          session-state.json
          items.json
          decision-ledger.yaml
          *.notes.yaml
          *.challenge.report.md
          raw-history/
      requirements/                 # Plan output — the ask
        prd.md
        journeys.md                 # journeys and primary tasks (s-ux --journeys; user-facing products)
        metrics.yaml                # KPIs and events (skill-owned; validator input; created with the first KPI)
        research-report.md
        _state/
          status.yaml               # DETAIL — PRD + optional slice; owner: rr-requirements
          session-state.json
          items.json
          decision-ledger.yaml
          prd.notes.yaml
          prd.challenge.report.md
          raw-history/
      solution/                     # Plan output — standing law and per-feature solutions
        constitution.md             # ALWAYS-LOAD standing law (brief + INDEX)
        architecture.md             # tech ADRs only (on-demand; optional)
        deltas/                     # per-feature decision-lite product-deltas
          <feature-id>.md
        solution-brief.md           # stack fit, build or buy, patterns, foundation (rr-planner)
        ux/                         # UI structure (owner: s-ux)
          structure.md              # navigation, screens, components, states of the track
          inventory.md              # UI that already exists (brownfield)
        _state/
          constitution.challenge.report.md  # when challenging standing law
          architecture.challenge.report.md  # when challenging tech ADRs
    0.2/                            # next track once opened (same areas)
```

| Doc type | Filename |
|----------|----------|
| executive-summary | `{track}/business/executive-summary.md` |
| mrd | `{track}/business/mrd.md` |
| brd | `{track}/business/brd.md` |
| prd | `{track}/requirements/prd.md` |
| architecture (tech ADRs) | `{track}/solution/architecture.md` (on-demand; Plan-owned; humanize) |
| constitution (standing law) | `{track}/solution/constitution.md` (always-load; `arch_doc_mode: constitution-primary`) |
| feature delta | `{track}/solution/deltas/<feature-id>.md` (decision-lite product-delta; supersede-only once accepted) |
| journeys | `{track}/requirements/journeys.md` (`owner: s-ux`; **not** validator input — § UX structure files) |
| UX structure | `{track}/solution/ux/structure.md` (`owner: s-ux`; **not** validator input) |
| UI inventory | `{track}/solution/ux/inventory.md` (`owner: s-ux`; **not** validator input) |
| slice UX flow | `rr/slices/{slice_id}/ux-flow.md` (`owner: s-ux`; **not** validator input) |
| solution brief | `{track}/solution/solution-brief.md` (`owner: rr-planner`; **not** validator input — § Delivery plan files) |
| slice brief | `rr/slices/{slice_id}/brief.md` (`owner: rr-planner`; **not** cascade validator input — § Delivery plan files) |
| show | `rr/slices/{slice_id}/show-{n}.md` (written by **rr-builder**; conditional; **not** validator input): `skills/rr-builder/refs/show.md` § File |
| slice reports | `rr/slices/{slice_id}/validate.md` and `ux-validate.md` (written by **rr-builder**; **not** validator input): `skills/rr-builder/refs/slice-validate.md`, `skills/rr-builder/refs/ux-validate.md`. A slice delivered earlier has `rr/tasks/{slice_id}/slice-validate.md` instead |
| execute slice kernel | `rr/slices/{slice_id}/slice.yaml` (machine; skill-owned on slice freeze; **skip humanize**) |
| business-case handoff | `{track}/business/business-case.yaml` (machine; Discover freeze; Plan entry gate; **skip humanize**) |
| KPIs and events | `{track}/requirements/metrics.yaml` (always YAML; skill-owned; validator input; **skip humanize**; one per track — [measurement.md](measurement.md)) |
| assumptions map | `{track}/business/assumptions.md` (conditional; humanize) |
| opportunity tree | `{track}/business/opportunity-tree.md` (conditional; humanize) |
| interview synthesis | `{track}/business/interview-synthesis.md` (conditional; humanize) |
| pretotype brief | `{track}/business/pretotype-brief.md` (conditional; humanize) |
| summary status | `rr/status.yaml` (YAML; skill-owned; **not** pin/digest input) |
| area baseline status | `{track}/{business\|requirements}/_state/status.yaml` (YAML; skill-owned; validator input — mechanical codes only) |
| decision backlog | `rr/decisions.yaml` (always YAML; skill-owned; validator input; global, one per project — [decision-horizons.md](decision-horizons.md)) |
| project settings | `rr/config.yaml` (always YAML; skill-owned; **not** validator input; global, one per project — § `config.yaml`) |
| version tripwire | `rr/agent.plan.md` (skill-owned; **not** validator cascade input; pairing SoT is this skill) |
| future inbox | `rr/inbox/future.md` (**not** validator input; no ids; no SEMVER) |
| tech capture | `rr/inbox/tech.md` (**not** validator input; Discover parking only — Plan does not author AC/ADR here) |
| later parking lot | `rr/inbox/later.md` (**not** validator input; no ids; passive; distinct from `{level}.notes.yaml`) |
| project glossary | `docs/GLOSSARY.md` (skill-owned; **not** validator input; silent harvest — [project-lexicon.md](project-lexicon.md)) |
| project acronyms | `docs/ACRONYMS.md` (skill-owned; **not** validator input; silent harvest — [project-lexicon.md](project-lexicon.md)) |
| off-level notes | `{track}/{area}/_state/{level}.notes.yaml` (always YAML; same write/load/delete for every level; exists only while unresolved) |
| item graph | `{track}/{area}/_state/items.json` (always JSON) |
| decision ledger | `{track}/{area}/_state/decision-ledger.yaml` (always YAML; skill-owned; validator input) |
| session checkpoint | `{track}/{area}/_state/session-state.json` (always JSON) |
| Q&A history | `{track}/{area}/_state/raw-history/{UTC compact ISO-8601}.yaml` |
| research report | `{track}/requirements/research-report.md` |
| challenge report | `{track}/{area}/_state/{stem}.challenge.report.md` (the area that holds the doc; one per cascade/standing doc; overwrite on each scan of that stem) |
| tasks | `rr/tasks/registry.yaml` + `rr/tasks/{slice_id}/` — see below |

Create `--output-dir` and its `_state/` if they do not exist. Create `solution/`, `slices/` and `inbox/` on first write to them, `decisions.yaml` with its first entry, `metrics.yaml` with its first KPI, and `config.yaml` with its first recorded choice. Create `raw-history/` on first Q&A. Create `{level}.notes.yaml` on first off-level note for that doc — even if the composed `{level}.md` does not exist yet. File exists only while unresolved notes remain; skill deletes it when empty after compose persist. Create `docs/rr/{next}/{area}/` only when the skill mints `next` after confirm.

### Tasks (`docs/rr/tasks/`)

Global under `docs/rr/tasks/` — **not** per-track folders. **Never** copy-on-write when opening a next track. Out of cascade validator scope; `--delivery-plan` reads them (§ Delivery plan files). Authored by **s-prepare** (a whole slice, loaded by **rr-planner** or called by hand) and by **rr-planner** (one task, `skills/rr-planner/refs/mint.md`). **rr-builder** changes only cursor fields and checkboxes, and adds its sidecars. Not Plan compose.

```
docs/rr/tasks/
  registry.yaml          # next_id + optional index (SoT for global monotonic ids)
  {slice_id}/
    task-summary.md      # L1 ordered list + L3 PR division
    0001.md              # L2 detailed task (id starts at 1, never 0)
    0002.md
    …
    ledger.md            # log of the builder runs: stops, resumes, answers (rr-builder)
    0001.plan.md         # sidecars of rr-builder: {NNNN}[-{step}].plan.md, .refactor.md, .review.md, .validate.md,
    …                    #   .task-validate.md, .ux-validate.md, .pr-validate.md
```

| Rule | |
|------|--|
| `{slice_id}` | Kernel `slice_id` (e.g. `slice-001`) |
| Global task ids | First task ever is `1` → `0001.md`; next slice continues at `N+1` (does not restart). Allocate with the command of `skills/s-prepare/refs/task-template.md` § Id allocation: above `next_id`, the task files and the branches `feat/{NNNN}-*` |
| Filename | Zero-padded four-digit id; frontmatter `id:` integer |
| Frontmatter | `track`, `slice_id`, kernel/PRD pins, `depends_on` (global task ids) |
| Supersedes | Former reserved naming `tsk-{NNN}-{intent}/tsk-{NNN}-{desc}.md` |
| Paths cited in older task files | The layout migration never edits `tasks/`. Resolve `{track}/discovery/<x>` to `{track}/business/<x>`; `{track}/plan/{constitution.md,constitution/…,architecture.md,architecture.*.md,adrs/…,deltas/…}` to `{track}/solution/…`; any other `{track}/plan/<x>` to `{track}/requirements/<x>`; a state file (`status.yaml`, `session-state.json`, `items.json`, ledger, notes, challenge report, `raw-history/`) to `_state/` of that area (challenge reports and notes of constitution and architecture: `solution/_state/`); `{track}/plan/execute-slice.yaml` to `docs/rr/slices/{slice_id}/slice.yaml` |

`--format` allowed value is `md` only. `yaml` and `json` → `UNSUPPORTED_FORMAT` (`skills/rr-discovery/refs/input-resolution.md`). `payload.format` stays `"md"`. `items.json` and `session-state.json` are always JSON. `decision-ledger.yaml`, `decisions.yaml`, `metrics.yaml` and area `status.yaml` are always YAML — skill-owned, validator input, not selected by `--format`. `{level}.notes.yaml` is always YAML — not selected by `--format`, not an item, **not validator input**. `inbox/*`, `config.yaml`, the UX structure files, the delivery plan files, `agent.plan.md`, `docs/GLOSSARY.md`, `docs/ACRONYMS.md`, and the summary `docs/rr/status.yaml` are **not validator cascade input** — do not parse them as cascade docs. Cascade `{stem}.yaml` is stale input for `--rewrite`, not a live format. Do not write `planning-bundle.json`, `session-log.md`, or `lines.yaml`. `decisions.json` is not a user artifact; the session's decision log lives in `session-state.json`, and the project's decision backlog in `decisions.yaml`. Reason-graph bodies live in `decision-ledger.yaml`, not the decision log.

## Markdown doc format

Each composed doc file. Frontmatter is `track` + `doc_rev` + optional `maturity` + `pins` — not stub `version: 1` / `traces_from` ([baselines.md](baselines.md)):

```markdown
---
doc_type: prd
track: "0.1"
doc_rev: 2
# maturity: code-extraction | draft   # optional; Discover from-code only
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

ES `pins: {}`. Unfrozen `doc_rev: "?"`. Optional `maturity: code-extraction` after `--from-code` compose; promote to `draft` on continue-shape (`skills/rr-discovery/refs/from-code.md`). Index column 4 is the level’s native field (`MoSCoW` / `Kano` / `Class`). Heading + `_key_:` metadata are a closed vocabulary — parser is regex, not an LLM. Item templates: [doc-standards/item-schema.md](doc-standards/item-schema.md). Dual audience (Human brief first, then prose/items/index): [doc-standards/dual-audience.md](doc-standards/dual-audience.md).

## `items.json`

Path: `{output_dir}/_state/items.json`. Compose merges this file on every invocation (read-modify-write: replace only this `doc`’s records; do not clobber other levels). Must match md `_key_:` headers; drift is a validator FAIL. Graph checks (parent walk, numbering, spec/status) run on this file. Skill reads it after compose to refresh `item_registry` — never copies item records through chat.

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
  output_dir: /abs/path/docs/rr/0.1/business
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

## Summary `status.yaml` + area `status.yaml`

Summary + detail. Skill-only writers. Schema and mint rules: [baselines.md](baselines.md). Summary is `{PROJECT_ROOT}/docs/rr/status.yaml`; detail is `{PROJECT_ROOT}/docs/rr/{track}/{business|requirements}/_state/status.yaml`. `solution/` has no status file.

On first `--setup` / first compose: mint summary defaults + area detail (`owner`, `track: "0.1"`, `product`/`docs` as `0.1.0?`, `next: null`, area stems `rev: "?"`, `challenge: {}`, `next_challenge: {}`, `claude_config_version` from [agent-config.md](agent-config.md), area `mint_hash` computed). On freeze / lock-target / confirmed major-minor: mint area detail per baselines, recompute `mint_hash`, refresh summary (`phase`, `discovery_complete`, `summary` line). After compose persist: dirty that doc’s `challenge.status` when it was `clean-shallow`, `clean-deep`, legacy `clean`, or `dirty-accepted`. After challenge persist: stamp per-doc `challenge:` from findings (standard → `clean-shallow`; deep → `clean-deep`). Risk-accept AskQuestion → `dirty-accepted`. Compose never writes these files. Scripts never increment `track`. `challenge` is not a validator FAIL. Freeze **suggest** policy: [challenge-layers.md](challenge-layers.md).

Validator input for mechanical codes only (`PARENT_UNFROZEN`, `STALE_PIN`, `REV_WHILE_OPEN`, `HAND_BUMP`) — **area detail only**. Validating `requirements/` loads the `business/` status for parent BRD pins. Summary is not pin input.

## `agent.plan.md`

Always-on tripwire: refuse non-patch version work and protect the root load line. Pairing policy is this skill ([baselines.md](baselines.md)), not this file. Body template: [agent.plan.md](agent.plan.md) (version + load line: [agent-config.md](agent-config.md)). Skill emits/overwrites on first compose, `--setup`, and when `injection.version` advances. **Not** validator cascade input. Lives at `{PROJECT_ROOT}/docs/rr/agent.plan.md`.

Resolve sync (idempotent): append the locked load line to existing root SoT files (`CLAUDE.md`, `AGENTS.md`, and any new root agent SoT). Restore if stripped. Do not create missing SoT files. Do not rewrite their bodies. Set `claude_config_version` in the summary `docs/rr/status.yaml`.

```bash
sh scripts/validate_planning.sh --sync-agent-config --repo-root <PROJECT_ROOT> --docs-root <PROJECT_ROOT>/docs
```

## `inbox/future.md`

One inbox at `{PROJECT_ROOT}/docs/rr/inbox/future.md`. Create on first parked beyond-current note that has **no** owning track yet. **Not validator input.** No item ids. No SEMVER. Meeting residue / no go-nogo.

| Rule | |
|------|--|
| Never auto-promote | Opening next **offers** to promote matching sections; user confirms each. |
| Next track already open | Do **not** duplicate into `future.md`. Notes for that track go to `docs/rr/{next}/{area}/_state/{level}.notes.yaml`. |
| What belongs here | Unassigned, or beyond-next (past the one open next track). |

Rejected: `future/` folder; per-track future files; treating this file as a cascade doc.

## `inbox/tech.md`

One file at `{PROJECT_ROOT}/docs/rr/inbox/tech.md`. Same tier as `later.md` / `future.md`. Create on first Discover mechanism append. **Not validator input.** No item ids, no gates, never composed into cascade docs.

| Rule | |
|------|--|
| Discover parking | Append early mechanism notes before Plan owns standing law / tech ADRs. |
| Plan | Do **not** author product AC, integration contracts, or ADRs here — use `constitution.md` / `architecture.md` / `deltas/`. |
| How | `rr-planner` marks a note it turned into a backlog entry with `→ dec-NNN`; it does not delete notes. |
| Not cascade | Never mint item ids; never run Gates 1–7 against this file. |

## Standing Plan docs (constitution / architecture / deltas)

| Artifact | Role |
|----------|------|
| `{track}/solution/constitution.md` | Standing **law** — always-load brief + Bind/Prevent/Rule INDEX. |
| `{track}/solution/architecture.md` | **Tech ADRs only** (`ADR-n`) — on-demand; not product UX baselines. |
| `{track}/solution/deltas/<feature-id>.md` | Per-feature decision-lite product-delta vs constitution — never restate standing law. Supersede-only once accepted. Ids `DEC-n` / feature revs — not `ADR-*`. |

Standards: Plan `refs/doc-standards/constitution.md`, `architecture.md`, `feature-delta.md`, `refs/decision-lite.md`. Not item-graph validators (no `PRD-*` ids required). Skill may humanize prose bodies.

## UX structure files

Written by **s-ux** only, `owner: s-ux` in the frontmatter. Not cascade docs and not in the item graph: they cite PRD ids and mint none, have no challenge attestation, and are no pins of `slice.yaml`. Content and done-when: `skills/s-ux/refs/structure-template.md`, for the inventory `skills/s-ux/refs/brownfield-inventory.md`. **Skip humanize.**

| File | Written by | Holds |
|------|------------|-------|
| `{track}/requirements/journeys.md` | `s-ux --journeys` | Who wants to get what done, steps as intents, success and failures. No screens |
| `{track}/solution/ux/structure.md` | `s-ux --plan` | Navigation, screens, components, state matrix, patterns, copy slots, responsive strategy |
| `{track}/solution/ux/inventory.md` | `s-ux --inventory` | The UI that exists, with paths, and its drift |
| `rr/slices/{slice_id}/ux-flow.md` | `s-ux --plan --slice` | Flow, states and Experience AC of one slice |

A UX-shape **decision** lives in `decisions.yaml` and, once decided, in the feature delta. These files apply it and cite it; the decision wins when they differ.

## Delivery plan files

Written by **rr-planner** only, `owner: rr-planner` in the frontmatter. Not cascade docs: they cite ids and mint none, have no challenge attestation, and are no pins of `slice.yaml`. They sum up; the cited PRD, decision, ADR, delta or task summary wins when they differ. **Skip humanize.**

`sh scripts/validate_planning.sh --delivery-plan {slice_id}` checks `brief.md` together with `slice.yaml`, `decisions.yaml` and the tasks of the slice, and prints JSON. Codes: `skills/rr-planner/refs/check.md`. Validating an area directory reads neither `brief.md` nor the tasks.

| File | Holds | Content and done-when |
|------|-------|-----------------------|
| `{track}/solution/solution-brief.md` | Stack fit, build or buy, patterns to follow, foundation, open and assumed decisions of the track | `skills/rr-planner/refs/assess.md`; § Foundation: `skills/rr-planner/refs/foundation.md` |
| `rr/slices/{slice_id}/brief.md` | Goal, scope, flow, architecture, task map, decisions and KPIs of one slice | `skills/rr-planner/refs/slice-brief.md` |

## `config.yaml`

Project settings at `{PROJECT_ROOT}/docs/rr/config.yaml`: choices about how the skills work in this project, not about the product (those are `decisions.yaml`). Holds only what a person chose. Top level: `version: 1` and one key per topic. A skill writes its own key and keeps the others. No file or no key means the default.

| Key | Contract |
|-----|----------|
| `external_skills` | `skills/s-ux/refs/external-skills.md` |

## `slices/{slice_id}/slice.yaml` (slice kernel)

Global under `docs/rr/slices/`, like `tasks/`: **never** copy-on-write when opening a next track. The `track` field says which track the slice belongs to. Skill-owned machine handoff on **slice freeze**. **Skip humanize.** Compact — not a PRD dump. It says what the slice must achieve and what binds it; the How phase decides how.

**Pin-complete** (the one definition; other files link here): the version stamps, `slice_id`, the five prose fields and every pin of the table below are present (one of `constitution_rev` / `architecture_rev` is enough), and every `delta_paths` entry exists. An empty `delta_paths` or `metrics` list counts as present. A kernel frozen before `horizon`, `posture` and `metrics` existed has none of the three; it is still pin-complete, and the validator only warns. An undecided mechanism, stack or UX-shape does not make a kernel incomplete.

```yaml
track: "0.1"
docs: "0.1.7"
product: "0.1.0?"
slice_id: slice-001
why: "..."
capabilities:
  - "..."
constraints:
  - "..."   # each cites its source: constitution, delta, ADR, PRD NFR, BRD rule or dec-NNN
non_goals:
  - "..."
success_signal: "observable pass/fail"
pins:
  requirement_ids: [PRD-3.1, PRD-3.2]
  parents: [PRD-3]
  horizon: H1               # the horizon this slice delivers
  posture: greenfield       # the track's posture in decisions.yaml
  metrics: ["checkout completion rate"]   # names from business-case.yaml
  delta_paths: [deltas/PRD-3.md]   # relative to {track}/solution/; files must exist; [] when none
  constitution_rev: draft   # prefer; dual-read architecture_rev during transition
  architecture_rev: draft   # optional during transition
  ac_refs: ["prd.md § Guest checkout AC"]
```

| Field | Rule |
|-------|------|
| `track` / `docs` / `product` | Required stamps from the `requirements/` status at freeze ([baselines.md](baselines.md)) |
| `slice_id` | Required stable id for this freeze unit. Unique across all tracks. Equals the directory name: one path segment of letters, digits, `.`, `_`, `-`, starting with a letter or digit, no `..`, at most 100 characters |
| `why` / `capabilities` / `constraints` / `non_goals` / `success_signal` | Required — the five prose fields, no others. Each constraint cites its source: constitution, delta, ADR, PRD NFR, BRD rule or a `dec-NNN` entry |
| `pins.requirement_ids` / `parents` / `ac_refs` | The selected requirement leaves, their features, and where their AC are |
| `pins.horizon` | The horizon this slice delivers, from the posture's set ([decision-horizons.md](decision-horizons.md) § Horizons) |
| `pins.posture` | `greenfield` \| `brownfield`: the track's posture in `docs/rr/decisions.yaml` when the slice was frozen |
| `pins.metrics` | Names of the metrics this slice moves; `[]` when none. What a metric name is and how to get the list from the KPIs: [measurement.md](measurement.md) § Names and the chain |
| `pins.delta_paths` | Existing files, relative to `docs/rr/{track}/solution/`; `[]` when no feature-level decision exists yet |
| `pins.constitution_rev` / `architecture_rev` | `constitution_rev` (prefer) and/or `architecture_rev` (transition) |
| Fail freeze | `skills/rr-requirements/refs/execute-handoff.md` § Fail freeze when |
| Validator (when file present) | Validating `{track}/requirements/` checks every slice of that track: required fields, `slice_id` = directory name, `delta_paths` file existence, `horizon` / `posture` / `metrics` — `EXECUTE_SLICE_*` codes. None of those three present → one warning, `EXECUTE_SLICE_LEGACY_PINS`; some present → each missing or invalid one is an error. Judgment owns smell/WWAS and whether the pins are well chosen |

Kernel contract detail: Plan `skills/rr-requirements/refs/execute-handoff.md`. The How phase (**rr-planner**) settles the open How decisions, and **s-prepare** writes the tasks. After prepare, implement via **rr-builder** (no auto-chain from prepare).

## `inbox/later.md`

One global file at `{PROJECT_ROOT}/docs/rr/inbox/later.md`. Create on first user-deferred topic. **Not validator input.** No item ids.

| Rule | |
|------|--|
| Passive | Skill writes freely when the user defers a topic ("discuss later"). No periodic maintenance; no auto-incorporate. |
| Distinct from notes | `{level}.notes.yaml` is active/addressed-then-deleted for off-level answers on a specific doc. `later.md` is a global parking lot. |

## Challenge report (per-doc worklist)

One file per stem, in the `_state/` of the area that holds the doc: `{area}/_state/{stem}.challenge.report.md` (e.g. `business/_state/executive-summary.challenge.report.md`, `solution/_state/constitution.challenge.report.md`). Overwrite **only that stem's file** on each challenge persist for that doc — latest scan replaces that doc's worklist; addressed = absent from that file. Do not keep finding-id history or `open_ids` in `status.yaml` (per-run `bs-001` is not stable). Each finding’s `doc` stem drives per-doc `challenge.status` and Address-now routing; keep `doc_ref` for humans. Skill persists from findings JSON; the challenge agent does not write it. Stamp `depth: shallow | deep` in frontmatter (must match `status.yaml` `challenge.<stem>.depth`). Mode map: `shallow` = **standard** challenge; `deep` = `--challenge deep` — [challenge-layers.md](challenge-layers.md). Auto-reflection never writes this file.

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

**Keep one JSON file per area** (`business/_state/`, `requirements/_state/`) + **Python mutator/projector** (`scripts/session_state.sh`). Rejected for now: shard into many small files + raw `jq` — worse atomicity and migrate cost; context budget is solved by projection either way. Revisit shards only if projector round-trips become the bottleneck.

### Access budget (stop-rule)

| Do | Do not |
|----|--------|
| Run `sh scripts/session_state.sh view\|get\|… --path {output_dir}/_state/session-state.json` | `Read` the whole `session-state.json` into agent context |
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
    "output_dir": "{PROJECT_ROOT}/docs/rr/0.1/business/",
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
    "question_mode": "ask"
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
  "from_code_evidence": null
}
```

`raw_history_path` is relative to the directory of `session-state.json` (`{output_dir}/_state/`). Resume loads this file **via the session-state CLI projection**, continues from `checkpoint.current_level`, and appends Q&A to that history file.

`composed_docs`: `doc_type` → path relative to `output_dir`. Paths only — never document bodies. Do not stash compose output in session-state; compose writes immediately.

`item_registry`: id → `{ doc, parent, kind, spec, class? }`. Skill refreshes this from `items.json` after compose. Resume uses it for minting. Frozen re-compose remap of child `parent:` is compose’s job in the same invocation.

`project_posture`: `{}` until confirm; then the Session field in `skills/rr-discovery/refs/project-posture.md`. Resume skips the posture gate when `user_confirmed` is true and uncontradicted.

`from_code_evidence`: `null` until `--from-code` research; then a structured summary of codebase findings (what shipped, actors if inferable, problem signals, constraints, domain language, reflection notes). Skill-owned. Merge only contradiction clarifications into `checkpoint.pending_clarifications`. Cite in cascade inheritance; do not invent market/TAM from package names (`skills/rr-discovery/refs/from-code.md`).

`preferences.question_mode`: `ask` (default) \| `text` \| `adaptive`. Set via NL during resolve (“adaptive question mode”) or confirm-once persist; legacy `auto` normalizes to `adaptive`; `--text-mode` overrides to `text` for one invocation only ([input-resolution.md](../../skills/rr-requirements/refs/input-resolution.md)). When `adaptive`, skill picks per-question `delivery` per [goal-anchor.md](../../skills/rr-requirements/refs/goal-anchor.md) § Question patterns (not skill `--auto` autonomy).

`preferences.questions_per_cycle`: optional, written only when the user sets it. Max **AskQuestion** count per address cycle. Default when the key is absent: `1` in rr-discovery, `3` in rr-requirements, where an interview round never has more than 3. Set via `--questions-per-cycle N` (each skill's `input-resolution.md`); confirm-once persistence. **Anti-trigger:** does not schedule `--challenge` / re-attest — QPC is batch size only ([challenge-layers.md](challenge-layers.md)).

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

`viability[]`: Gate 7 / premise-test verdicts (`skills/rr-discovery/refs/expert-panel.md`). Binding at executive-summary and MRD.

`discovery_complete`: `true` after Discover writes a valid `business-case.yaml` and freezes BRD (`skills/rr-discovery/refs/business-case-handoff.md`). Plan refuses entry without frozen BRD + handoff. Never set while any stem is `maturity: code-extraction`.

`note_sessions`: per-level index of parked notes; body is `_state/{level}.notes.yaml` (`skills/rr-discovery/refs/note-sessions.md`). Drop the key when that sidecar is deleted. Sidecars are not `--format` docs and are not parsed by `validate_planning.sh`.

Skill owns `decision-ledger.yaml` ([decision-ledger.md](decision-ledger.md)). Compose and challenge never write it. Validator loads it when present.

The same holds for the project-wide `docs/rr/decisions.yaml`: shape in [decision-horizons.md](decision-horizons.md) and [schemas/decisions.schema.json](schemas/decisions.schema.json). And for `metrics.yaml` of a track: [measurement.md](measurement.md) and [schemas/metrics.schema.json](schemas/metrics.schema.json).

## `business-case.yaml`

Discover skill-owned machine handoff after BRD freeze. Field contract: `skills/rr-discovery/refs/business-case-handoff.md`. **Skip humanize.** Not a cascade stem — validator may check presence/required keys for Plan entry fixtures; does not participate in item graph.

Required version stamps on every mint (from the `business/` status): `track`, `docs`, `product` — same SemVer model as [baselines.md](baselines.md).

## Cascade prose persist

After compose agent draft: orchestrating skill runs `skills/rr-discovery/refs/compose-prose.md` (`humanizer:humanizer` generate/rewrite + scan) before treating cascade `.md` as final. Same gate for Plan PRD, standing constitution/architecture/deltas, and conditional session markdown artifacts. Reading order and Human brief: [doc-standards/dual-audience.md](doc-standards/dual-audience.md). After successful persist, skill runs silent lexicon harvest ([project-lexicon.md](project-lexicon.md)).

## Status merge

| Source | `final_status` |
|--------|----------------|
| All levels `ok`, success-criteria pass (static script + judgment); queue empty; no binding `hold`/`kill`; no `viability_stale`; challenge all `clean-shallow`, `clean-deep`, legacy `clean`, or `dirty-accepted` (risk-accept) | `ok` |
| User stopped mid-session, accepted partial gaps, or leftover challenge `dirty` (not risk-accepted) at chain exit | `partial` |
| Binding `hold`, unresolved `kill`, or open re-decision queue | `blocked` |
| Input-resolution error or unrecoverable agent failure | `failed` |

## Adapter rules

1. Overwrite confirm: `skills/rr-requirements/refs/cascade.md` per-level discovery step 8. Skip the prompt when `--input` implied refresh.
2. Always write `session-state.json` on stop or level completion for resume (include `raw_history_path`, `project_posture` once confirmed, `viability[]`, `note_sessions`, `composed_docs` paths). Skill is the only writer of this file — **via `scripts/session_state.sh` mutators** (or equivalent atomic JSON write), not full-file editor dumps into context. Skill is also the only writer of `decision-ledger.yaml`, `decisions.yaml`, `metrics.yaml`, `status.yaml`, `agent.plan.md`, and `inbox/*`.
3. Compose writes/merges `items.json`. Skill reads it; skill does not write it. Compose reads `reserved_ids` from the ledger and never re-mints those ids. Compose writes frontmatter `track` / `doc_rev` / `pins`; skill mints `status.yaml` after freeze.
4. Append a raw-history turn after every Q&A; do not wait for stage-exit. Skill owns `raw-history/`.
5. Write/append `{level}.notes.yaml` when an off-level answer is parked; do not put parked prose in item headings. Skill owns sidecars; prune: `skills/rr-requirements/refs/note-sessions.md`. Next-track notes while `next` is open go to that track's sidecar, not `inbox/future.md`.
6. Research and challenge reports are standalone `.md` files, not merged into cascade docs. Skill persists those reports from findings JSON. Challenge overwrites `_state/{stem}.challenge.report.md` for the challenged stem only (worklist, not history).
7. Compose writes human cascade docs (`{level}.md` only). Document bodies never travel through chat. Research/challenge still return findings JSON. Compose does not write `status.yaml` / `agent.plan.md` / `inbox/*`. After compose persist, the skill dirties that doc’s `challenge.status` when it was `clean-shallow`, `clean-deep`, legacy `clean`, or `dirty-accepted`.
8. After compose Task: parse slim receipt → if clarifications, ask and re-invoke → else read `items.json` to refresh `item_registry` → Gate 3 static ([success-criteria.md](success-criteria.md)). FAIL blocks `final_status: ok`. Sidecars, `inbox/*`, and `agent.plan.md` are not validator input.
9. Pause skips pre-save (`skills/rr-requirements/refs/proactivity.md`). Freeze is a `frozen_levels` update plus a docs-patch mint in area `status.yaml` (+ summary refresh), not a second write of the doc (`skills/rr-requirements/refs/cascade.md`, [baselines.md](baselines.md)).
10. First compose: write area `status.yaml`, refresh the summary `docs/rr/status.yaml`, emit `docs/rr/agent.plan.md`, sync the one-liner on existing root SoT, set `claude_config_version` ([agent-config.md](agent-config.md)).
