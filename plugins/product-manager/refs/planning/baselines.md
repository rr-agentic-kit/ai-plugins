# baselines

**Owner:** Shared `major.minor` track, docs patch, freeze pins, unlock policy, `status.yaml`, `agent.plan.md`, and `future.md`. Skill is the only writer of those artifacts. The plugin validator does not mint or classify major/minor — it FAILs mechanical integrity (`HAND_BUMP`, …) when the skill runs it.

**Load when:** Every resolve (status-first pick); freeze / `--change` / open-next; compose frontmatter (`track`, `doc_rev`, `pins`); slice freeze / unlock.

**Package index:** [README.md](README.md) — versioning is Shared under `refs/planning/`; **flow skills only** (`pm-discovery`, `pm-planner`). Non-loader: `humanizer:humanizer`. No skill-local `baselines.md` stubs.

Item identity, spec, PRD `status` / `priority`, and the engineering-sourced Effort rule stay in [doc-standards/item-schema.md](doc-standards/item-schema.md). This ref does not change them. Tickets and technical docs stay out (engineering-owned) — they target `track` + item id.

## Version model

Humans talk in **0.1 / 0.2**. Docs share that track. Major/minor are a **skill decision** after explicit confirm, not a validator bump.

| Token | What it is | Example |
|-------|------------|---------|
| **Track** | Shared `major.minor`. What everyone means by "version 0.1." | `0.1` |
| **Docs patch** | Independent patch on the track. Display `docs 0.1.7`. | `0.1.7` or `0.1.0?` |
| **Per-doc rev** | Pin identity only (`BRD@2` + digest). Not the human version. | `2` or `?` |
| **`?`** | Unfrozen. Compose does not increment. | `docs 0.2.0?`, `rev: ?` |

Glance from `pm-status.yaml`: `phase`, `track`, `docs`, `next` open?, `discovery_complete`, `summary`.

### SemVer map (track vs patch)

Market SemVer: patch = compatible; minor = additive public surface; major = break. This plugin maps **track** to the rare minor/major *product-line* decision; the **docs patch** absorbs compatible churn. Pins = content-addressed lineage (not paragraph tags).

| Token | Bumps when | Does **not** bump when |
|-------|------------|-------------------------|
| **Track** `major.minor` | Intentional planning fork: new capability set, breaking obligation rewrite, or confirmed “next product line” | Grammar; additive PRD item; lock-target pin refresh |
| **Docs patch** `track.N` | Freeze, slice freeze, lock-target, or skill-classified obligation-**preserving** doc change (style, clarify, additive item that does not break upstream/downstream pins) | Anything outside the planning docs |
| **doc_rev** (integer) | Freeze / lock-target identity of that stem | Human “version” talk |

| Change | Classify as | Version effect |
|--------|-------------|----------------|
| Grammar / style; same meaning | **docs patch** (or compose-only if still `rev: ?`) | `docs`++; pins unchanged if digest obligations identical path; else lock-target |
| New PRD item; upstream BRD still satisfied; no child obligation break | **docs patch** on same track | `docs`++; PRD `rev`++ on freeze/lock-target — **not** `0.1→0.2` |
| Same item’s meaning changes so AC / downstream obligations break | unfreeze or **open-next** (skill confirm) | track minor/major — rare |

**Anti-pattern `0.999`:** Treating every small PRD edit as a track minor. That misuses **track**. Hundreds of PRD/doc edits stay on `0.1.x` docs. Humans still say “we’re on 0.1.” Track minor is a **fork decision** (one unfrozen `next` at a time).

**Additive PRD ≠ track bump:** Doc addition is not a docs-breaking change. Delivery risk is priced at **slice selection** (with engineering-sourced Effort) — not by minting `0.2` every time someone types a new requirement.

### Control split

| Who | May bump | May not |
|-----|----------|---------|
| Skill (`pm-discovery` or `pm-planner`) | **docs patch** on freeze / slice freeze / lock-target / obligation-preserving edit; **track** open-next after confirm | hand-edit `track` / frozen rev / pins / mint_hash |
| Compose | prose/items only; no version fields | all version fields |
| Plugin `validate_planning.sh` (skill-invoked) | FAIL on `HAND_BUMP`, `STALE_PIN`, … | mint or classify track major/minor; install host CI |

### Rejected patterns

| Pattern | Why reject |
|---------|------------|
| Product / release version fields in planning status | Releasing is engineering-owned; planning versions docs only |
| Per-doc SEMVER as the human version | Humans talk track; `doc_rev` is pin identity only |
| Plugin validator minting or failing major/minor policy | Skill judgment after confirm; validator is mechanical only |
| Host-repo PR CI for planning validation | Plugin owns validate at skill runtime; host keeps artifacts only ([setup.md](setup.md)) |
| Inline forward markers (`[0.2]` tags inside living `0.1` files) | Dual systems, digest death, noisy diffs, per-doc SemVer creep |
| Every PRD / doc tweak → track minor | **0.999 failure mode** — use docs patch instead |
| Immutable full-tree CoW (`docs/0.1/`, `docs/0.2/` as default) | Heavy duplication; weak patch-on-frozen-track — compliance zip-per-release only, not default |

## Project knowledge vs session-state

`session-state.json` is a **resume checkpoint** (per phase dir). It is not project knowledge.

Durable record uses **three files** under `{PROJECT_ROOT}/docs/pm/`:

| File | Role |
|------|------|
| `pm-status.yaml` | **Summary only** — human glance + routing (`phase`, `track`, `docs`, `discovery_complete`, `next`, one-line `summary`). Skill refreshes on phase transitions / freeze. **Not** validator pin input. Do **not** write `levels`, digests, `challenge`, or `mint_hash` here. |
| `{track}/discovery/status.yaml` | **Detail** — ES/MRD/BRD revs, digests, pins, challenge, `mint_hash` |
| `{track}/plan/status.yaml` | **Detail** — PRD revs, digests, pins, challenge, `mint_hash`, optional **slice** freeze unit |

Any agent in the repo must see them. First key on each is the injection version from [agent-config.md](agent-config.md) (`claude_config_version` on summary is authoritative for SoT sync).

### `pm-status.yaml` (summary)

```yaml
claude_config_version: 1
track: "0.1"
phase: discovery          # discovery | plan | complete
docs: "0.1.0?"
discovery_complete: false
next: null                # "0.2" when open
summary: "Discovering — BRD in progress"
```

### Phase `status.yaml` (detail)

```yaml
claude_config_version: 1
track: "0.1"
docs: "0.1.7"             # or 0.1.0?
next: null                # or "0.2"
mint_hash: "sha256:..."   # skill-written; mismatch → HAND_BUMP
levels:
  executive-summary:      # discovery stems only under docs/pm/{track}/discovery/
    rev: 2                # integer frozen; "?" unfrozen
    digest: "sha256:..."  # of this doc's items.json records; null while "?"
    pins: {}
    # maturity: code-extraction | draft   # optional; extraction drafts only (from-product / import)
  mrd:
    rev: 1
    digest: "sha256:..."
    pins:
      executive-summary: { rev: 2, digest: "sha256:..." }
  brd:
    rev: "?"
    digest: null
    pins: {}
  # plan/status.yaml levels contain prd only
  # optional Plan slice freeze (selection unit — not a sprint):
  # slice:
  #   id: slice-001
  #   status: frozen | draft | ?
  #   requirement_ids: [PRD-3.1, PRD-3.2]
  #   brief: slice-brief.yaml
  #   constitution_rev: draft | integer
next_levels: {}           # populated iff next is set; same per-doc shape
challenge:                # current track; next_challenge mirrors next_levels
  prd:
    status: dirty         # dirty | clean-shallow | clean-deep | dirty-accepted (risk-accept)
    depth: deep           # shallow (=standard) | deep; last scan depth; null if never scanned
    scanned_digest: "sha256:..."  # items.json records hash; null if never scanned
next_challenge: {}
```

| Field | Rule |
|-------|------|
| `claude_config_version` | Last `injection.version` synced into root agent SoT. Not part of `mint_hash`. Summary file is authoritative for sync. |
| `track` | `major.minor` only. Skill mints after confirm. Hand-edit → `HAND_BUMP`. |
| `docs` | Same track prefix + patch. Trailing `?` = current-track docs not yet frozen. Mirrored on summary. |
| `phase` / `summary` | Summary-only. Skill refreshes on freeze / handoff. |
| `next` | At most one unfrozen next track. `null` if none. |
| `mint_hash` | Phase detail only. SHA-256 of canonical `track`, `docs`, `next`, `levels`, `next_levels`. Skill writes it on every mint. Slice block is **not** part of `mint_hash` (selection stamps independently). |
| `discovery_complete` | Summary-only. `true` after Discover BRD freeze + valid `business-case.yaml`. Plan entry requires this (or equivalent frozen BRD + handoff). |
| `levels` | Current `track` stems for **this phase**. Child `pins` name the immediate parent stem. Plan PRD pins against Discovery BRD digests across dirs. Optional `maturity: code-extraction \| draft` on Discover stems (extraction draft) — mirror of cascade frontmatter; freeze mint **refuses** while any stem is `code-extraction`. |
| `slice` | Plan detail only. Optional. Selected requirement ids + path to `slice-brief.yaml`. Language: **slice / phase**, never sprint. |
| `next_levels` | Next-track revs/pins when `next` is set. Empty object otherwise. |
| `challenge` / `next_challenge` | Per-doc attestation on phase detail. Not part of `mint_hash`. Never a validator FAIL. Skill is the only writer. |

Digest = `sha256:` + hex of canonical JSON for that doc’s `items.json` records (`sort_keys`, no whitespace variance). Do not hash markdown (frontmatter would be circular).

Skill writes phase detail on first compose, freeze / slice freeze / lock-target / confirmed major-minor, and challenge attestation updates. Skill refreshes summary on phase transition / freeze. Compose does not write either.

**Pre-challenge sync (batch):** Before any challenge `Task`, skill refreshes `levels.*.digest` from live `items.json` and aligns `slice.requirement_ids` to `slice-brief.yaml` `selected_items` when a slice exists — one write step (with attestation dirtiness as usual). Do not challenge against lagged `status.yaml`. Run `sh scripts/validate_planning.sh --sync-status <phase-dir>` (plugin root): it refreshes `levels.*.digest` for **open** (`rev: ?`) stems from the parsed docs, dirties stale `challenge.*` rows, recomputes `mint_hash` only when the recorded hash was valid, then validates; stdout lists changed fields only. Frozen stems with digest drift are reported as `skip`, never changed — minting stays a skill decision. Run it after any wording-only absorb instead of hand-computing digests.

### Challenge attestation

Four-state per stem. Absent row = never scanned = `dirty`. `dirty-accepted` = **risk-accept** for **this digest only**. `status.yaml` `challenge:` is the only aggregate — no `challenge-index.yaml`. Layer contract: [challenge-layers.md](challenge-layers.md). Process-ownership UX: [progress.md](progress.md).

| `status` | Meaning |
|----------|---------|
| `dirty` | Never scanned, digest moved, or last scan had findings — not accepted |
| `clean-shallow` | Last **standard** challenge (`depth: shallow` legacy name) had zero open **medium-or-higher** findings for this doc (parked `low` and `carried` do not count; [challenge-layers.md](challenge-layers.md) Convergence) **and** `scanned_digest == levels.<doc>.digest` |
| `clean-deep` | Last **deep** challenge had zero open findings for this doc **and** `scanned_digest == levels.<doc>.digest` |
| `dirty-accepted` | User completed **risk-accept** AskQuestion for this snapshot without a `clean-*` scan |

`clean-*` means "last scan of this digest found nothing open" — not "doc finished."

| Mode | Flag | Stamp when clean |
|------|------|------------------|
| standard | `--challenge` (default) | `clean-shallow` |
| deep | `--challenge deep` | `clean-deep` |

Legacy helper may write `clean` — treat as standard-clear for skill freeze-suggest. Each row also stores `depth: shallow | deep` from the last scan. Stamp the same `depth` in `{stem}.challenge.report.md` frontmatter.

**Validator vs skill suggest:** Mint freeze mechanical gates stay independent of attestation (never a validator FAIL). **Skill auto-suggest freeze** requires standard-clear (`clean-shallow` / legacy `clean`) or risk-accept (`dirty-accepted`) for the freeze unit’s load-bearing stems — [challenge-layers.md](challenge-layers.md). Quality veto: no freeze-by-user-say-so over open quality debt without risk-accept.

Invalidation (skill, not compose, not the challenge agent):

- After compose persist of a doc: if that doc’s `challenge.status` is `clean-shallow`, `clean-deep`, `clean` (legacy), or `dirty-accepted` → set `dirty`. Dirtiness fans out to the edited doc only — dual-stub partners stay `dirty` until their own address pass.
- After freeze mint: if `levels.<doc>.digest` ≠ `challenge.<doc>.scanned_digest` → `dirty`.
- Stamp after challenge persist: `clean-shallow` or `clean-deep` iff no findings for that stem, `scanned_digest` recorded from the live digest, and `depth` matches the run (standard → shallow; deep → deep).
- **Obligation-breaking upstream edit** (path 2 below): after conscious unfreeze or redirect, dirty challenge on the edited stem **and** skill-mark downstream impact for review (do not rely on the user to remember).

Do not store `open_ids` in status (per-run `bs-001` is not stable). Challenge attestation is not a Gate 1–7 wait — but freeze **suggest** waits on standard-clear or risk-accept.

### `viability_stale` (session-state)

AI field on binding levels (`executive-summary`, `mrd`) in `session-state.json`. Set `true` when compose changes load-bearing ES facts: premises, verdict prose, consent/privacy constraints, named Musts. Orchestrator must not treat a stale `proceed` as current. Gate 7 re-sit clears it. Challenge may `flag_risk` but never rewrites `viability[]`.

## Frontmatter (cascade docs)

Replace stub `version: 1` + `traces_from`. Each `{level}.md`:

```yaml
---
doc_type: prd
track: "0.1"
doc_rev: 2          # or "?"
# maturity: code-extraction | draft   # optional; Discover extraction drafts only
pins:
  brd: { rev: 2, digest: "sha256:..." }
created: 2026-06-24T10:00:00Z
---
```

ES `pins: {}`. Child pins the immediate parent only. `doc_rev` must match `status.yaml` for that stem on this track. Optional `maturity` is **doc-level** (`code-extraction` \| `draft`; `code-extraction` = "extraction draft") — not an item `spec`; omit on interview-sourced docs. Mirror on `levels.<stem>.maturity`.

## Layout / directory fork

**Default (version-first):** every track lives under `docs/pm/{track}/`. Discover cascade → `docs/pm/{track}/discovery/`; Plan → `docs/pm/{track}/plan/`. Parking + tripwire + summary live at `docs/pm/`. When a next major.minor opens, create `docs/pm/{next}/{phase}/` — **not** phase-subdir forks.

```
{PROJECT_ROOT}/docs/
  GLOSSARY.md / ACRONYMS.md  # project domain lexicon (skill-owned; not under pm/; not validator)
  pm/
    pm-status.yaml           # SUMMARY
    agent.plan.md            # tripwire
    future.md / later.md     # parking
    eng-handoff.md           # engineering parking (out of PM scope; not validator input)
    0.1/
      discovery/
        status.yaml          # DETAIL — ES/MRD/BRD
        session-state.json
        executive-summary.md | mrd.md | brd.md
        business-case.yaml
        items.json | …
      plan/
        status.yaml          # DETAIL — PRD + optional slice
        session-state.json
        prd.md
        constitution.md      # product standing law (always-load INDEX)
        features/            # per-feature product briefs
          <feature-id>.md
        slice-brief.md       # human product slice brief (on slice freeze)
        slice-brief.yaml     # machine product slice brief (on slice freeze)
        …
    0.2/                     # next track once opened
      discovery/
      plan/
```

Project lexicon (`docs/GLOSSARY.md`, `docs/ACRONYMS.md`): skill-owned silent harvest — [project-lexicon.md](project-lexicon.md). Not parking, not cascade, not validator input.

`--output-dir` for Discover next-track work is `{PROJECT_ROOT}/docs/pm/{next}/discovery/`; Plan → `docs/pm/{next}/plan/`. Validator pointed at a phase dir loads that phase’s `status.yaml` (walk-up). Plan pin checks load Discovery status across sibling phase dirs for BRD parent digests.

**Rejected (phase-first CoW):** forking under `docs/discovery/{next}/` or `docs/plan/{next}/` while keeping current track flat at `docs/{phase}/`. That model mixed phase-first roots with version subdirs and forced awkward CoW.

## Unlock gate (skill policy, not validator)

Not a validator FAIL. Not an auto-bump. `agent.plan.md` refuses non-patch version work and routes here. Flow skill classifies.

```
0.1 docs ?        → refuse open 0.2
0.1 docs frozen   → MAY open 0.2.0? after confirm
0.2 docs ?        → refuse minor+ on 0.1; refuse open 0.3
```

“Docs frozen” = current-track `docs` line has no trailing `?` (Discover BRD frozen and, for Plan, the slice brief frozen). One unfrozen next track. Scripts **never** increment `track` / major / minor. Only this skill mints those after explicit confirm. Opening `next` never implies anything was built or released — that is engineering’s record, not this one.

## Patch-only current (skill, not validator)

While next is open, current accepts **patches only**. Large 0.1 work while 0.2 is planned → redirect to next or `future.md`. A small clarifying fix on 0.1 → patch, allowed.

Classification is judgment: patch vs redirect-to-next vs open-next vs conscious unfreeze. Do not invent validator codes for those.

## Freeze mint (skill)

Compose does not increment anything. After Gate 6+7 pass for a level **or** after Plan **slice** freeze gates:

**Refuse** whole-doc freeze mint (and `business-case.yaml`) while any composed Discover stem has `maturity: code-extraction` (frontmatter or `levels.<stem>.maturity`). Promote the extraction draft to `draft` first (`skills/pm-discovery/refs/from-product.md`). Validator: `CODE_EXTRACTION_FROZEN` / `INVALID_MATURITY`.

### Whole-doc freeze (Discover stems; optional Plan structure lock)

1. Add the level to `frozen_levels` (`skills/pm-planner/refs/cascade.md` for Plan; Discover cascade for ES/MRD/BRD).
2. Set `levels[doc].rev`: `?` → `1` on first freeze; integer stays until lock-target or unfreeze.
3. Write `digest` from that doc’s items.
4. Child freeze copies parent `{ rev, digest }` into `pins`.
5. Docs patch++.
6. Recompute `mint_hash`.
7. If `levels.<doc>.digest` ≠ `challenge.<doc>.scanned_digest` → set that stem `dirty`.

### Slice freeze (Plan) → product slice brief

Primary Plan freeze unit is a **selected requirement slice**, not the whole PRD table. Output = **product slice brief** handed to engineering.

1. Smell-gate AC (`req-smell` + WWAS) pass or explicit hold.
2. Same-sitting standing record exists for selected capabilities (`constitution.md` and/or `features/<feature-id>.md`) with a product/UX **Decision**; UI-facing needs **UX-shape** (or `n/a` + reason). Constitution rev may be `draft` — **draft ≠ missing** Decision.
3. Every selected item has **engineering-sourced Effort** (`_effort_:` value + `effort_sources` entry `eng:<who>/<YYYY-MM-DD>`). Missing → refuse with `SLICE_REFUSED: effort_unsourced` and offer the engineering request (`skills/pm-planner/refs/effort-request.md`). PM never estimates Effort.
4. Write/overwrite `docs/pm/{track}/plan/slice-brief.md` (human) + `slice-brief.yaml` (machine; required keys in [output-formats.md](output-formats.md)). Constraints cite constitution / feature-brief obligations and product-facing NFRs stated as user-observable properties.
5. Stamp `plan/status.yaml` `slice:` with requirement ids + brief path; docs patch++; do **not** shrink/delete deferred requirement rows.
6. Unfreeze classify for obligation breaks stays the three-path table below. How the slice gets built is engineering-owned — Plan runs no tech-planning ceremony; open tech questions go to `docs/pm/eng-handoff.md`.
7. Whole-PRD freeze remains optional structure lock only — not the default handoff.

Refuse freeze when any selected item lacks engineering-sourced Effort, UI-facing selected features lack UX-shape, or Constraints only restate product goals. See `skills/pm-planner/refs/slice-brief.md`.

Major/minor (`track`, `next`) only on confirm — never on this mint. Challenge attestation is not a **validator** freeze gate. Skill **auto-suggest** freeze still requires standard-clear or risk-accept ([challenge-layers.md](challenge-layers.md)).

### Work advance vs freeze mint

| Move | Allowed when |
|------|----------------|
| **Work advance** on draft upstream | Skill judges the **cited solid subset** load-bearing-stable; continue child body work |
| **Mint** frozen child / handoff / slice | Parent frozen (`PARENT_UNFROZEN`); mechanical Fail-freeze table; suggest policy as above |

Draft upstream does not unlock pin mint. On upstream change after work advance, skill auto-marks downstream impact — [challenge-layers.md](challenge-layers.md).

## Upstream change: three paths

`--change` or parent freeze while children exist:

1. **Frozen children, no obligation change** → lock-target bump: parent `rev`++, new digest, docs patch++, children **stay frozen**, refresh their pins to the new parent digest.
2. **Frozen children, obligations break** → conscious unfreeze (ask). If the change is minor+ **and** `next` exists → redirect; do not unfreeze 0.1. Skill dirties challenge on the edited stem and **marks downstream impact** for review (fan-out obligation).
3. **Children already `?`** → compose the child; re-pin on freeze. Child freeze still requires parent frozen (`PARENT_UNFROZEN`). Work advance on solid subset may precede freeze.

```mermaid
flowchart TD
  up["Upstream freeze or --change"] --> frozenChild{"Child frozen?"}
  frozenChild -->|no rev ?| justDo["Compose child; re-pin; impact if solid-subset advanced"]
  frozenChild -->|yes| impact{"Obligations change?"}
  impact -->|no| bump["Lock-target bump; stay frozen"]
  impact -->|yes| nextOpen{"Next track open and this is minor+?"}
  nextOpen -->|yes| redirect["Skill refuse; point at next or future.md"]
  nextOpen -->|no| ask["Ask: unfreeze and rework?"]
  ask -->|accept| open["Conscious unfreeze to ?; dirty + downstream impact"]
  ask -->|refuse| abort["Parent cannot freeze"]
```

No auto-unfreeze. No bump on compose. No silent rediscover.

## `future.md` — one inbox

One `{PROJECT_ROOT}/docs/pm/future.md`. Not validator input. No item ids, no SEMVER. Meeting residue / no go-nogo.

| Rule | |
|------|--|
| Never auto-promote | Opening next **offers** to promote matching sections; user confirms. |
| Next track already open | Notes for that track go to `{level}.notes.yaml` under `docs/pm/{next}/{phase}/`, not `future.md`. |
| What belongs here | Unassigned, or beyond-next. |

Rejected: `future/` folder; per-track future files.

## `eng-handoff.md` — engineering parking

One `{PROJECT_ROOT}/docs/pm/eng-handoff.md`. Same tier as `later.md` / `future.md`. **Not validator input.** No item ids, no gates, never composed into ES/MRD/BRD/PRD. Heading: "Engineering handoff (out of PM scope)".

| Rule | |
|------|--|
| What lands here | Feasibility / implementation concerns that surface during Discover or Plan — phrased as a **question or constraint for engineering**, never answered by PM. |
| PM does not | Decide or record tech choices, system design, data model, APIs, infra, or estimates here. |
| Not a cascade doc | Never mint item ids; never run Gates 1–7 against this file. |

## `later.md` — deferred-topic parking lot

One global `{PROJECT_ROOT}/docs/pm/later.md`. **Not validator input.** No item ids.

| Rule | |
|------|--|
| Passive | Skill writes freely when the user defers a topic ("discuss later"). No periodic maintenance; no auto-incorporate. |
| Distinct from notes | `{level}.notes.yaml` is active/addressed-then-deleted for off-level answers on a specific doc. `later.md` is a global parking lot. |

## Project lexicon — `docs/GLOSSARY.md` + `docs/ACRONYMS.md`

Host domain terms at `{PROJECT_ROOT}/docs/` (not under `docs/pm/`). Skill-owned (Discover + Plan). **Not validator input.** Silent create/merge only — [project-lexicon.md](project-lexicon.md). Distinct from `eng-handoff.md` / `later.md` / `future.md` parking.

## `agent.plan.md` contract

Project file `{PROJECT_ROOT}/docs/pm/agent.plan.md`. Always-on for every agent. Body template and the one load line: [agent-config.md](agent-config.md).

Must:

- Refuse non-patch version changes (`track`, major/minor, open-next, unfreeze, frozen `rev` / pins); load this skill. Do not duplicate pairing / unlock tables.
- Do not delete `agent.plan.md`. Treat stripping the root load line as a pairing break: restore (append only), do not proceed with the delete.
- On a new root agent SoT (`AGENTS.md`, `GEMINI.md`, …), add the same one line. Do not invent `.mdc` rule files. Do not rewrite those files’ bodies.

Skill on each resolve (does not wait for the agent to notice): if `pm-status.yaml` or `agent.plan.md` exists, emit/refresh `agent.plan.md` when `injection.version` advanced, append the load line to every existing root SoT, set `claude_config_version` on summary. Idempotent.

Do not dump pairing rules into `CLAUDE.md` / `AGENTS.md` (more than that one line). Do not create `AGENTS.md` (or successors) from nothing.

## Validator — mechanical only (plugin-runtime)

`validate_planning.sh` may FAIL these. It must not mint versions and must not FAIL "this looks like a minor."

**Authoritative scope is the plugin run** (skill steps: rewrite, compose gates, explicit validate, optional agent preflight from the plugin package). Framework `--setup` does **not** wire host-repo checks ([setup.md](setup.md)). Host CI for planning validation is **out of scope** — consumer repos store `docs/pm/` artifacts only.

| Check | When | Owner |
|-------|------|-------|
| `HAND_BUMP`, `STALE_PIN`, `PARENT_UNFROZEN`, `REV_WHILE_OPEN`, maturity codes, slice brief codes | When plugin runs `validate_planning.sh` on phase dirs | `pm_validate` in the **plugin** package |
| Same codes | Optional agent/local preflight from plugin root | same script |
| patch vs open-next vs unfreeze | On `--change` / upstream freeze | skill judgment |
| Unlock / open-next policy | Before minting `next` | skill (not validator classification) |

| Code | Condition |
|------|-----------|
| `PARENT_UNFROZEN` | Frozen child (`rev` integer), parent still `?` |
| `STALE_PIN` | Frozen child pin ≠ live parent digest/rev |
| `REV_WHILE_OPEN` | Integer `rev` / `doc_rev` on a level that is still unfrozen (`?` in status, or absent from `frozen_levels`) |
| `HAND_BUMP` | Frozen rev / pins / `track` (canonical mint payload) changed without a matching `mint_hash` — includes a human editing major.minor in `status.yaml` |
| `INVALID_MATURITY` | Frontmatter or `levels.<stem>.maturity` set to a value other than `code-extraction` \| `draft` |
| `CODE_EXTRACTION_FROZEN` | Integer `rev` / `doc_rev` while maturity is still `code-extraction` (extraction draft) |
| `SLICE_BRIEF_FIELDS` / `SLICE_BRIEF_EMPTY` / `SLICE_BRIEF_PARSE` / `SLICE_BRIEF_SHAPE` / `SLICE_BRIEF_PINS` / `SLICE_BRIEF_SELECTION` / `SLICE_BRIEF_EFFORT` | `slice-brief.yaml` present but missing required keys, empty `why` / `success_signal` / `slice_id`, not a mapping, `pins` / `effort_sources` not mappings, or `selected_items` empty / not in `items.json` |
| `EFFORT_UNSOURCED` | A selected item has no `eng:<who>/<YYYY-MM-DD>` entry in `effort_sources`, or no `effort` in `items.json` |

Removed from validator (never emit): `NEXT_LOCKED`, `CURRENT_NOT_PATCH`. `future.md`, `later.md`, `eng-handoff.md`, and `agent.plan.md` are not cascade input. `challenge` / `next_challenge` are judgment/process only — never a script FAIL.

## What this ref does not do

- Tickets, technical docs, release/version records of the built product, or `.mdc` rule files.
- A second `lines.yaml`.
- Per-doc SEMVER as the human version; inline `[N.M]` forward markers; track bump on every PRD edit.
- Validator minting or failing major/minor policy.
- Host-repo PR CI for planning validation (plugin-runtime only).
- Auto-unfreeze; bump on compose; silent rediscover.
- Version procedure in `humanizer:humanizer`.
