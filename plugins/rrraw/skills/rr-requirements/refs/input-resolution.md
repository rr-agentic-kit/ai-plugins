# input-resolution

**Owner:** Normalize raw flags and natural-language intent into a canonical **Plan** payload before any agent invocation.

**Scope:** `rr-requirements` only. Discover actions belong to `rr-discovery` — route there. Execute / sprint / release-plan inventiveness → OUT_OF_SCOPE or reframe.

Shared schemas: `refs/planning/contracts.md`, `refs/planning/baselines.md`, `refs/planning/output-formats.md`, `refs/planning/setup.md`.

Skill autonomy: `refs/shared/params.md` · `refs/shared/auto-policy.md`.

## Declared defaults

```yaml
defaults:
  auto: false
  commit: false
  push: false
  fix: false
  skip_hooks: false
  dry_run: false
  max_epochs: null
```

## Responsibilities

- Recognize primary action flags (exactly one per invocation).
- Parse shared selectors: `--input`, `--output-dir`, `--format`, `--depth`, `--text-mode`, `--resume`, `--change` + `--section` + `--target`, slice select / `--freeze-slice`.
- Resolve `PROJECT_ROOT` and default `output_dir`.
- Fall back to NL intent when no explicit action flag is present.
- Apply conflict matrix and precedence rules.
- Emit `NormalizedPayload` plus `resolution_trace`.
- Surface **entry-gate** failure when Plan compose is requested without frozen BRD + `business-case.yaml`.

## Primary action flags

| Flag | `action` value |
|------|----------------|
| `--prd` | `prd` |
| `--change` | `change` |
| `--intake` | `intake` |
| `--measure` | `measure` |
| `--research` | `research` |
| `--challenge` | `challenge` |
| `--review` | `challenge` |
| `--optimize` | `optimize` |
| `--setup` | `setup` |
| `--freeze-slice` | `freeze-slice` |
| `--resume` | _(selector)_ — sets `resume: true`; not a second primary when paired with continue-intent |

When no primary flag is present, run **NL intent fallback**, then **Out-of-scope NL**, then **Status-first routing**. Bare invoke **never** silent-rediscovers and **never** silent-composes PRD without entry gate. Combining `--setup` with another primary → `CONFLICTING_FLAGS`. `--setup` never starts Plan compose.

### Not Plan primaries (route away)

| Flag / intent | Resolution |
|---------------|------------|
| `--discover` / `--all` / Discover stems | `OUT_OF_SCOPE` — cite `rr-discovery` |
| NL: problem, market, viability, ideation, GTM, freeze business-case | `OUT_OF_SCOPE` → `rr-discovery` unless a Plan primary is present |
| NL: sprint planning, velocity, capacity, sprint retro-as-Plan | **Anti-trigger** — refuse; reframe as **slice selection** / phase ([execute-handoff.md](execute-handoff.md)) |
| NL: implement / Execute / ship-check / tickets as Plan | Prefer `intake` when intent is “build X” / add requirement (docs+select before code); else `OUT_OF_SCOPE` → **rr-builder** `--feature` (planned) or `--adhoc` (urgent) for stages 5–7 only after intake. “Plan the tasks”, “from idea to task” → **rr-planner** |
| NL: release plan / version bundling of slices | `OUT_OF_SCOPE` this redesign — selection + slice freeze are the building blocks; do not invent release artifacts |

## Project root

`PROJECT_ROOT`:

1. `git rev-parse --show-toplevel` if git repo.
2. Else workspace / cwd root.

Default `output_dir` = `{PROJECT_ROOT}/docs/rr/{track}/requirements/` (track from `docs/rr/status.yaml`, default `0.1`). Constitution, tech ADRs and deltas go to the sibling `{PROJECT_ROOT}/docs/rr/{track}/solution/`. `--output-dir` always wins. When `status.yaml.next` is set and route is `continue-next-track`, set `output_dir` to `{PROJECT_ROOT}/docs/rr/{next}/requirements/` unless explicit. Summary, inbox, slices and tasks stay in `{PROJECT_ROOT}/docs/rr/`.

## Shared selectors

| Selector | Values | Default |
|----------|--------|---------|
| `--input` | file path or directory | null |
| `--output-dir` | directory path | `{PROJECT_ROOT}/docs/rr/{track}/requirements/` |
| `--format` | `md` | `md` |
| `--depth` | `shallow`, `standard`, `deep` | `standard` |
| `--text-mode` | _(flag)_ | off — `AskQuestion` |
| `--resume` | _(flag)_ | off |
| `--change` | _(flag)_ | off |
| `--section` | item id, heading, or section name | null — required with `--change` |
| `--target` | `prd` / standing doc / track | null — required with `--change` |
| `--freeze-slice` | _(flag)_ or with requirement id list | off |
| `--intake` | _(flag)_ | off — situate + stages 1–4 absorb |
| `--questions-per-cycle` | positive integer | `3` |

`--format yaml|json` → `UNSUPPORTED_FORMAT`.

### Question mode / questions per cycle

| Layer | Field | Values |
|-------|-------|--------|
| Persisted config | `preferences.question_mode` | `ask` (default) \| `text` \| `adaptive` |
| Payload | `question_mode` | Resolved from preferences; legacy persisted `auto` → normalize to `adaptive` on read |
| Per-question (when effective = `adaptive`) | `delivery` | `ask` \| `text` — chosen per clarification at surface time |

| Flag / signal | `question_mode` |
|---------------|-----------------|
| _(default)_ | `ask` — structured `AskQuestion` |
| `--text-mode` | `text` — questions inline in chat (this invocation only; does not persist unless confirm-once) |
| NL during resolve (“adaptive question mode”, “auto question mode”) | `adaptive` — confirm-once persist to `preferences.question_mode` (**not** skill `--auto`) |
| Resume | Read stored `preferences.question_mode`; default `ask` when absent |

**Effective mode:** `payload.question_mode` after `--text-mode` override. Challenge / post-report / cheaper-first paths honor **effective** delivery: `text` → inline chat; `ask` → `AskQuestion`; `adaptive` → per-question heuristic ([goal-anchor.md](goal-anchor.md) § Question patterns). Record chosen `delivery` on each raw-history turn and in `pending_clarifications[]`.

`questions_per_cycle` (QPC) = max **AskQuestion** count per **address cycle** (N questions → N answers). Default here: `ask` + `questions_per_cycle: 3`. An interview round is one cycle and never has more than 3, also when QPC is higher ([plan-interview.md](plan-interview.md)); confirm-once persistence on explicit `--questions-per-cycle`.

**Anti-trigger:** QPC sizes AskQuestion batches only. It does **not** schedule `--challenge`, re-attest, or any challenge `Task`. Answering one QPC batch never implies “run challenge next.” Drain open remediations / pending clarifications with cheaper moves first — `refs/planning/challenge-layers.md`.

### Resume

| Flag | Behavior |
|------|----------|
| `--resume` | Project `session-state.json` via `scripts/session_state.sh view`; continue Plan checkpoint; append Q&A. Route: `resume`. Full-file `Read` of the checkpoint is a procedure fail. |
| Auto-resume | NL “continue” / “resume” with checkpoint → treat as `--resume` |

### `--change` / slice select

`--change` requires `--section` and `--target`. Discover-stem targets → `OUT_OF_SCOPE` → `rr-discovery`.

Slice selection: mark requirement leaves `_status_: selected` (and peers `deferred`) without deleting rows. NL “select these for the slice” / “freeze this slice” → `freeze-slice` or change-on-status.

After payload emit, skill **classifies** patch / redirect-to-next / open-next / unfreeze per `refs/planning/baselines.md`.

### Legacy path fallback

Same **Older layout check** as Discover (`skills/rr-discovery/refs/input-resolution.md`): with the default `output_dir`, any older layout goes through the migration procedure in `refs/planning/setup.md` § Migrate an older layout before the first write. Declined, or conflicts left → report and stop.

### Depth normalization

| Value | Plan behavior |
|-------|---------------|
| `shallow` | Gates light; research/challenge optional |
| `standard` | Full Plan gates + smell before freeze; challenge default = **standard** layer |
| `deep` | + research + technical challenge at **deep** layer (exhaustive) |

### Challenge depth

| Signal | `challenge_depth` | Attestation when clean |
|--------|-------------------|------------------------|
| `--challenge` / `--review` without `deep` | `standard` | `clean-shallow` |
| `--challenge deep` / `--depth deep` with challenge in chain / NL “deep challenge” | `deep` | `clean-deep` |

Parse `deep` as a challenge mode, not “`--challenge` means deep.” Layers: `refs/planning/challenge-layers.md`.

### Solid-subset Plan body

Entry gate still requires frozen BRD + handoff for **freeze mint** and default compose. Skill may allow **Plan body work** citing a draft Discover solid subset when that subset is load-bearing-stable — stamp impact obligations; do not mint frozen pins against unfrozen parents (`PARENT_UNFROZEN`). On Discover upstream change, auto-mark Plan downstream impact.

## NL intent fallback

| Intent signal | `action` |
|---------------|----------|
| setup, bootstrap planning, init plans | `setup` |
| intake, coverage check, add requirement, idea for, build X (docs before code) | `intake` |
| product requirements, PRD, features, RICE, stories, requirements, constitution, architecture spine | `prd` |
| freeze this slice, freeze-slice, select slice | `freeze-slice` |
| measure this feature, add KPIs, KPI, metrics for the PRD, repair metrics.yaml, guardrail metric | `measure` |
| research, competitors deep-dive (post-compose) | `research` |
| challenge, review, critique, pre-mortem, red-team (Plan docs) | `challenge` |
| close challenges, clear open challenges, ask until challenges close | `challenge` — **drain-first:** cheaper-first ladder on dirty stems / pending (`refs/planning/challenge-layers.md`); **anti-trigger:** do not invent a standing/spine redesign under this NL |
| optimize plan docs, context budget, split architecture, shrink constitution, rename decision-lite | `optimize` |
| resume, continue planning | `prd` + `resume: true` (or resume route) |
| change, revise, patch the, update the PRD / delta / AC | `change` |
| discover, exec summary, MRD, BRD, viability, ideation, business-case | `OUT_OF_SCOPE` → `rr-discovery` |
| sprint, velocity, capacity planning | anti-trigger → reframe slice selection (no payload inventiveness) |

If multiple intent signals match with equal confidence → `AMBIGUOUS_ACTION`.

### Out-of-scope NL

| Class | Match |
|-------|--------|
| Discover work | Problem/market/viability/ideation/GTM / freeze handoff → `rr-discovery` |
| Execute / code after Plan ready | Implement / ship-check / tickets → peer **rr-builder** `--feature` (default) / `--adhoc` (urgent) or orchestrate — not Plan code; invoke `skills/rr-builder/SKILL.md` + purpose, do not Read builder refs. A slice without tasks → **rr-planner** first |
| Release/version plan | Grouping slices into a version — deferred; cite selection + slice freeze only |

## Conflict matrix

| Dimension | Rule |
|-----------|------|
| Action | Exactly one primary per invocation |
| Plan focus | `--prd` mutually exclusive with `--change` / `--intake` / `--measure` / `--research` / `--challenge` / `--optimize` / `--freeze-slice` |
| `--change` | Requires `--section` and `--target` |
| `--intake` | Mutually exclusive with other Plan primaries; never codes |
| `--measure` | Mutually exclusive with other Plan primaries. Needs an existing PRD, else `MISSING_DOCS`: `--prd` writes Measurement in a new one |
| `--setup` | Never combines with Plan primaries; never starts compose |
| Discover flags | Always `OUT_OF_SCOPE` |
| Format | Single value; must be `md` |

## Precedence

1. Explicit CLI flags beat NL intent.
2. Among explicit flags, left-to-right is tie-breaker for logging only; conflicts still error.
3. Defaults apply only after successful resolution.
4. No explicit action, no NL Plan match, not out-of-scope → **Status-first routing**.

## Status-first routing

Run the older layout check first. Load `docs/rr/status.yaml`, then `{output_dir}/_state/status.yaml`. For checkpoint: run `sh scripts/session_state.sh view --path {output_dir}/_state/session-state.json` (preset `resume`) — **never** `Read` the whole `session-state.json` into context. Entry gate also reads `docs/rr/{track}/business/_state/status.yaml` + `docs/rr/{track}/business/business-case.yaml`. Missing file → treat as no checkpoint (`MISSING_CHECKPOINT` when `--resume`).

| `payload.route` | When |
|-----------------|------|
| `ask-discover` | No frozen BRD / no handoff — point to `rr-discovery` |
| `resume` | `--resume`, NL continue, or paused Plan checkpoint |
| `continue-prd` | PRD draft `rev: ?` and entry gate passes |
| `freeze-slice` | Selected requirements ready / `--freeze-slice` |
| `start-intake` | `--intake` / NL idea / coverage / build-X needing docs |
| `start-change` | `--change` with no in-flight change |
| `continue-change` | In-flight change |
| `start-measure` | `--measure` / NL KPIs for an existing PRD |
| `continue-next-track` | `next` set and next-track docs still `?` |
| `ask` | Bare invoke, nothing open — Ask: patch / change / freeze-slice / open-next / stop |

`--prd` overrides route pick but **does not** skip entry gate.

## Entry gate (Plan compose)

Before `prd`, `change` targeting plan docs, `intake`, `measure`, or `freeze-slice`:

1. Frozen BRD + valid `business-case.yaml` — **required to mint** freeze / handoff pins
2. On fail → `PLAN_ENTRY_REFUSED` for freeze-slice and default silent compose. For exploratory Plan body on a **solid subset** of draft Discover: AskQuestion confirm subset + impact tracking — do not invent frozen pins
3. On hard fail (no path) → AskQuestion: migrate brownfield | run `rr-discovery` | abort

## Normalized payload schema

```json
{
  "action": "prd",
  "input": null,
  "output_dir": "{PROJECT_ROOT}/docs/rr/0.1/requirements/",
  "format": "md",
  "depth": "standard",
  "challenge_depth": "standard",
  "question_mode": "ask",
  "resume": false,
  "route": "continue-prd",
  "change_section": null,
  "change_target": null,
  "slice_requirement_ids": null,
  "cascade_levels": ["prd"],
  "chain": ["compose"],
  "resolution_trace": {
    "source": "flags",
    "flags_seen": ["--prd"],
    "nl_matched": null,
    "errors": []
  }
}
```

### `cascade_levels` / `chain`

| `action` | `cascade_levels` | Default `chain` |
|----------|------------------|-----------------|
| `prd` / `change` | `["prd"]` | `["compose"]` (+ humanize by skill) |
| `intake` | `["prd"]` | `["intake-absorb"]` (+ challenge when stage 3 needs it) |
| `measure` | `["prd"]` | `["measure", "compose"]` (+ humanize and `metrics.yaml` by skill) |
| `freeze-slice` | `[]` | `["slice-freeze"]` |
| `research` | `[]` | `["research"]` |
| `challenge` | `[]` | `["challenge"]` — mode from `challenge_depth` |
| `optimize` | `[]` | `["optimize"]` |
| `setup` | `[]` | `["setup"]` |
| `depth: deep` | — | append `research`, `challenge` after compose when applicable; set `challenge_depth: deep` |

## Deterministic errors

| Code | Condition |
|------|-----------|
| `AMBIGUOUS_ACTION` | Multiple primaries after flag + NL |
| `CONFLICTING_FLAGS` | Mutually exclusive flags |
| `INVALID_INPUT_PATH` | `--input` missing |
| `MISSING_DOCS` | `--challenge` / `--research` with no docs; `--measure` with no PRD |
| `MISSING_CHECKPOINT` | `--resume` without session-state |
| `CHANGE_MISSING_SELECTORS` | `--change` without section and target |
| `UNSUPPORTED_FORMAT` | Format not `md` |
| `UNSUPPORTED_DEPTH` | Depth not allowed |
| `OUT_OF_SCOPE` | Discover / Execute / release-plan inventiveness / When-not-to-use |
| `PLAN_ENTRY_REFUSED` | Frozen BRD + handoff missing |
| `SLICE_REFUSED` | A row of the Fail-freeze table applies ([execute-handoff.md](execute-handoff.md)); name the row |
| `CONTEXT_BUDGET_EXCEEDED` | Hard tier (≥8k tokens) on a plan doc; block full-load strategy — scoped load or `--optimize` ([context-budget.md](context-budget.md)) |

Error shape: `refs/planning/contracts.md` `PhaseError`.
