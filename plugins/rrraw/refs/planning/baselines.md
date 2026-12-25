# baselines

**Owner:** Shared `major.minor` track, independent product/docs patches, freeze pins, unlock policy, product-ship ceremony, `status.yaml`, `agent.plan.md`, and `inbox/`. Skill is the only writer of those artifacts. CI does not mint or classify major/minor — it FAILs mechanical integrity (`HAND_BUMP`, …) on **PRs**.

**Load when:** Every resolve (status-first pick); freeze / `--change` / open-next; compose frontmatter (`track`, `doc_rev`, `pins`); product ship / unlock.

**Package index:** [README.md](README.md) — versioning is Shared under `refs/planning/`; **flow skills only** (Discover, Plan, future Execute). Non-loaders: `humanizer:humanizer`, git helpers, `s-tester` / `s-test-endless`. No skill-local `baselines.md` stubs.

Item identity, spec, PRD `status` / `priority`, and Effort provenance stay in [doc-standards/item-schema.md](doc-standards/item-schema.md). This ref does not change them. Tickets and technical docs stay out — they target `track` + item id.

## Version model

Humans talk in **0.1 / 0.2**. Product and docs share that track. Patches diverge. Major/minor are a **skill decision** after explicit confirm, not a CI bump.

| Token | What it is | Example |
|-------|------------|---------|
| **Track** | Shared `major.minor`. What everyone means by "version 0.1." | `0.1` |
| **Product patch** | Independent. Display `product 0.1.3`. | `0.1.3` or `0.1.0?` |
| **Docs patch** | Independent. Display `docs 0.1.7`. | `0.1.7` or `0.1.0?` |
| **Per-doc rev** | Pin identity only (`BRD@2` + digest). Not the human version. | `2` or `?` |
| **`?`** | Unshipped / unfrozen. Compose does not increment. | `docs 0.2.0?`, `rev: ?` |

Glance from the summary `docs/rr/status.yaml`: `track`, `docs`, `product`, `next` open?, `docs_shipped`, `product_status`.

### SemVer map (track vs patch)

Market SemVer: patch = compatible; minor = additive public surface; major = break. RRRaw maps **track** to the rare minor/major *product-line* decision; **docs/product patches** absorb compatible churn. Pins = content-addressed lineage (not paragraph tags).

| Token | Bumps when | Does **not** bump when |
|-------|------------|-------------------------|
| **Track** `major.minor` | Intentional release / planning fork: new capability set, breaking obligation rewrite, or confirmed “next product line” | Grammar; additive PRD item; bugfix; lock-target pin refresh |
| **Docs patch** `track.N` | Freeze, lock-target, or skill-classified obligation-**preserving** doc change (style, clarify, additive item that does not break upstream/downstream pins) | Product code changes |
| **Product patch** `track.N` | Ship hotfix / bugfix / non-breaking behavior on same track | Doc-only edits |
| **doc_rev** (integer) | Freeze / lock-target identity of that stem | Human “version” talk |

| Change | Classify as | Version effect |
|--------|-------------|----------------|
| Grammar / style; same meaning | **docs patch** (or compose-only if still `rev: ?`) | `docs`++; pins unchanged if digest obligations identical path; else lock-target |
| Bug fix in code; no behavior contract change | **product patch** | `product`++; track unchanged |
| New PRD item; upstream BRD still satisfied; no child obligation break | **docs patch** on same track | `docs`++; PRD `rev`++ on freeze/lock-target — **not** `0.1→0.2` |
| Measurement added or repaired; no obligation change (`--measure`) | **docs patch** (or compose-only if still `rev: ?`) | `docs`++; no item changes, so the digest and pins stay |
| Same item’s meaning changes so architecture/AC/downstream break | unfreeze or **open-next** (skill confirm) | track minor/major — rare |
| First implementation of a selected slice ships | product ship ceremony | `product`++; may set `docs_shipped` / lock per below |

**Anti-pattern `0.999`:** Treating every small PRD edit as a track minor. That misuses **track**. Hundreds of PRD/doc edits stay on `0.1.x` docs / `0.1.y` product. Humans still say “we’re on 0.1.” Track minor is a **fork decision** (one unshipped `next` at a time).

**Additive PRD ≠ track bump:** Doc addition is not a docs-breaking change. Behavior risk is priced at **product** ship / slice selection — not by minting `0.2` every time someone types a new requirement.

### Control split

| Who | May bump | May not |
|-----|----------|---------|
| Skill (Discover or Plan; future Execute) | **docs patch** on freeze / lock-target / obligation-preserving edit; **product patch** on ship/hotfix; **track** open-next after confirm | hand-edit `track` / frozen rev / pins / mint_hash |
| Compose | prose/items only; no version fields | all version fields |
| Plugin `validate_planning.sh` (skill-invoked) | FAIL on `HAND_BUMP`, `STALE_PIN`, … | mint or classify track major/minor; install host CI |

### Rejected patterns

| Pattern | Why reject |
|---------|------------|
| Shared patch across product and docs | Patches must diverge independently |
| Per-doc SEMVER as the human version | Humans talk track; `doc_rev` is pin identity only |
| Plugin validator minting or failing major/minor policy | Skill judgment after confirm; validator is mechanical only |
| Host-repo PR CI for planning validation | Plugin owns validate at skill runtime; host keeps artifacts only ([setup.md](setup.md)) |
| Inline forward markers (`[0.2]` tags inside living `0.1` files) | Dual systems, digest death, noisy diffs, task races, per-doc SemVer creep |
| Every PRD / doc tweak → track minor | **0.999 failure mode** — use docs patch instead |
| Immutable full-tree CoW (`docs/0.1/`, `docs/0.2/` as default) | Heavy duplication; weak patch-on-shipped-track — compliance zip-per-release only, not default |

## Project knowledge vs session-state

`session-state.json` is a **resume checkpoint** (one per area, in `_state/`). It is not project knowledge.

Durable record uses **three files** under `{PROJECT_ROOT}/docs/`. All three are named `status.yaml`; tell them apart by path:

| File | Role |
|------|------|
| `rr/status.yaml` | **Summary only** — human glance + routing (`phase`, `track`, `product`/`docs`, `discovery_complete`, `docs_shipped`, `next`, one-line `summary`). Skill refreshes on phase transitions / freeze / ship. **Not** validator pin input. Do **not** write `levels`, digests, `challenge`, or `mint_hash` here. |
| `rr/{track}/business/_state/status.yaml` | **Detail** — ES/MRD/BRD revs, digests, pins, challenge, `mint_hash` |
| `rr/{track}/requirements/_state/status.yaml` | **Detail** — PRD revs, digests, pins, challenge, `mint_hash`, optional **slice** freeze unit |

Any agent in the repo must see them. First key on each is the injection version from [agent-config.md](agent-config.md) (`claude_config_version` on summary is authoritative for SoT sync).

### Summary `docs/rr/status.yaml`

```yaml
claude_config_version: 1
track: "0.1"
phase: discovery          # discovery | plan | complete — workflow phase, not a directory
product: "0.1.0?"
docs: "0.1.0?"
discovery_complete: false
docs_shipped: false
product_status: "?"
next: null                # "0.2" when open
summary: "Discovering — BRD in progress"
```

### Area `_state/status.yaml` (detail)

```yaml
claude_config_version: 1
owner: rr-discovery       # skill that writes this area; requirements → rr-requirements
track: "0.1"
product: "0.1.3"          # or 0.1.0?
docs: "0.1.7"             # or 0.1.0?
next: null                # or "0.2"
docs_shipped: true
product_status: shipped   # or "?"
mint_hash: "sha256:..."   # skill-written; mismatch → HAND_BUMP
levels:
  executive-summary:      # ES/MRD/BRD only in business/_state/status.yaml
    rev: 2                # integer frozen; "?" unfrozen
    digest: "sha256:..."  # of this doc's items.json records; null while "?"
    pins: {}
    # maturity: code-extraction | draft   # optional; from-code reverse only
  mrd:
    rev: 1
    digest: "sha256:..."
    pins:
      executive-summary: { rev: 2, digest: "sha256:..." }
  brd:
    rev: "?"
    digest: null
    pins: {}
  # requirements/_state/status.yaml levels contain prd only
  # optional Plan slice freeze (selection unit — not a sprint):
  # slice:
  #   id: slice-001
  #   status: frozen | draft | ?
  #   requirement_ids: [PRD-3.1, PRD-3.2]
  #   execute_kernel: docs/rr/slices/slice-001/slice.yaml
  #   constitution_rev: draft | integer   # prefer
  #   architecture_rev: draft | integer   # dual-read during transition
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
| `owner` | Skill that owns the area: `rr-discovery` (business) or `rr-requirements` (requirements). Filled when missing. Not part of `mint_hash`. Directories are named by artifact, so the owner is recorded here. |
| `track` | `major.minor` only. Skill mints after confirm. Hand-edit → `HAND_BUMP`. |
| `product` / `docs` | Same track prefix + independent patch. Trailing `?` = that line unshipped. Mirrored on summary. |
| `phase` / `summary` | Summary-only. Skill refreshes on freeze / handoff / ship. |
| `next` | At most one unshipped next track. `null` if none. |
| `docs_shipped` | `true` only after current-track docs freeze/ship. Unlock gate reads this. |
| `product_status` | `"?"` until product ships. Skill refuses ship while docs still `?`. Not part of `mint_hash`. |
| `mint_hash` | Area detail only. SHA-256 of canonical `track`, `product`, `docs`, `next`, `docs_shipped`, `levels`, `next_levels`. Skill writes it on every mint. Slice block is **not** part of `mint_hash` (selection stamps independently). |
| `discovery_complete` | Summary-only. `true` after Discover BRD freeze + valid `business-case.yaml`. Plan entry requires this (or equivalent frozen BRD + handoff). |
| `levels` | Current `track` stems for **this area**. Child `pins` name the immediate parent stem. The PRD in `requirements/` pins against BRD digests in `business/`. Optional `maturity: code-extraction \| draft` on Discover stems — mirror of cascade frontmatter; freeze mint **refuses** while any stem is `code-extraction`. |
| `slice` | Plan detail only. Optional. Selected requirement ids + path to `docs/rr/slices/{slice_id}/slice.yaml`. An `execute_kernel: execute-slice.yaml` written before the layout change means that same path. Language: **slice / phase**, never sprint. Future release/version grouping may reference frozen slices — not designed here. |
| `next_levels` | Next-track revs/pins when `next` is set. Empty object otherwise. |
| `challenge` / `next_challenge` | Per-doc attestation on area detail. Not part of `mint_hash`. Never a validator FAIL. Skill is the only writer. |

Digest = `sha256:` + hex of canonical JSON for that doc’s `items.json` records (`sort_keys`, no whitespace variance). Do not hash markdown (frontmatter would be circular).

Skill writes area detail on first compose, freeze / lock-target / confirmed major-minor, and challenge attestation updates. Skill refreshes summary on phase transition / freeze / ship. Compose does not write either.

**Pre-challenge sync (batch):** Before any challenge `Task`, skill refreshes `levels.*.digest` from live `items.json` and aligns `slice.requirement_ids` to the `slice.yaml` pins when a slice exists — one write step (with attestation dirtiness as usual). Do not challenge against lagged `status.yaml`. Run `sh scripts/validate_planning.sh --sync-status <area-dir>` (`docs/rr/{track}/business` or `…/requirements`) (plugin root): it refreshes `levels.*.digest` for **open** (`rev: ?`) stems from the parsed docs, dirties stale `challenge.*` rows, recomputes `mint_hash` only when the recorded hash was valid, then validates; stdout lists changed fields only. Frozen stems with digest drift are reported as `skip`, never changed — minting stays a skill decision. Run it after any wording-only absorb instead of hand-computing digests.

### Challenge attestation

Four-state per stem. Absent row = never scanned = `dirty`. `dirty-accepted` = **risk-accept** for **this digest only**. `status.yaml` `challenge:` is the only aggregate — no `challenge-index.yaml`. Layer contract: [challenge-layers.md](challenge-layers.md). Process-ownership UX: [INTENT.md](../../INTENT.md) UX.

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

Legacy helper may write `clean` — treat as standard-clear for skill freeze-suggest. Each row also stores `depth: shallow | deep` from the last scan. Stamp the same `depth` in `_state/{stem}.challenge.report.md` frontmatter.

**CI vs skill suggest:** Mint freeze mechanical gates stay independent of attestation (never a validator FAIL). **Skill auto-suggest freeze** requires standard-clear (`clean-shallow` / legacy `clean`) or risk-accept (`dirty-accepted`) for the freeze unit’s load-bearing stems — [challenge-layers.md](challenge-layers.md). Quality veto: no freeze-by-user-say-so over open quality debt without risk-accept.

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
# maturity: code-extraction | draft   # optional; Discover from-code only
pins:
  brd: { rev: 2, digest: "sha256:..." }
created: 2026-06-24T10:00:00Z
---
```

ES `pins: {}`. Child pins the immediate parent only. `doc_rev` must match `status.yaml` for that stem on this track. Optional `maturity` is **doc-level** (`code-extraction` \| `draft`) — not an item `spec`; omit on interview-sourced docs. Mirror on `levels.<stem>.maturity`.

## Layout / directory fork

**Default (version-first):** every track lives under `docs/rr/{track}/`. Discover cascade → `docs/rr/{track}/business/`; Plan → `docs/rr/{track}/requirements/` (PRD) and `docs/rr/{track}/solution/` (standing docs, deltas). Inbox, tripwire, summary, slices and tasks live at `docs/rr/`. When a next major.minor opens, create `docs/rr/{next}/{area}/` — **not** area-subdir forks.

**Copy-on-write on open-next:** only the track's own areas fork — the docs in `business/`, `requirements/` and `solution/` that the next track edits. Never copy `slices/`, `tasks/`, `inbox/`, `decisions.yaml`, `config.yaml`, `status.yaml` or `agent.plan.md`: they are global, one per project, and a slice, task or decision names its track in a field. Never copy a `_state/` directory as a whole. The next track mints its own `status.yaml` and `session-state.json`, and starts without notes, `raw-history/` and challenge reports. Carry over only what the copied docs point at: their records in `items.json`, and `decision-ledger.yaml` with its `reserved_ids`, so `_rationale_: r-NNN` still resolves and a buried id is never reused. `metrics.yaml` goes with a copied `prd.md`, and KPI ids stay the same. When the next track has another posture, give each KPI and event a new `due` ([measurement.md](measurement.md) § Due).

```
{PROJECT_ROOT}/docs/
  GLOSSARY.md / ACRONYMS.md  # project domain lexicon (skill-owned; not under rr/; not validator)
  rr/
    status.yaml              # SUMMARY
    decisions.yaml           # decision backlog (global; not CoW on open-next)
    config.yaml              # project settings (global; not CoW on open-next)
    agent.plan.md            # tripwire
    inbox/                   # future.md / tech.md / later.md
    slices/{slice_id}/       # slice.yaml — slice kernel, ux-flow.md, brief.md (global; not CoW on open-next)
    tasks/                   # global ids + {slice_id}/ (not CoW on open-next)
    0.1/
      business/
        executive-summary.md | mrd.md | brd.md
        business-case.yaml
        _state/              # status.yaml (DETAIL — ES/MRD/BRD), session-state.json, items.json, …
      requirements/
        prd.md
        journeys.md          # journeys and primary tasks
        metrics.yaml         # KPIs and events of the PRD Measurement section
        _state/              # status.yaml (DETAIL — PRD + optional slice), session-state.json, …
      solution/
        constitution.md      # standing law (always-load INDEX)
        architecture.md      # tech ADRs only (on-demand)
        deltas/              # per-feature decision-lite product-deltas
          <feature-id>.md
        solution-brief.md    # stack fit, build or buy, patterns, foundation
        ux/                  # structure.md, inventory.md
        _state/              # challenge reports of standing docs
    0.2/                     # next track once opened (same areas)
```

Full tree and file naming: [output-formats.md](output-formats.md) § Layout.

Project lexicon (`docs/GLOSSARY.md`, `docs/ACRONYMS.md`): skill-owned silent harvest — [project-lexicon.md](project-lexicon.md). Not parking, not cascade, not validator input.

`--output-dir` for Discover next-track work is `{PROJECT_ROOT}/docs/rr/{next}/business/`; Plan → `docs/rr/{next}/requirements/`. Validator pointed at an area dir loads that area’s `_state/status.yaml` (never the summary `docs/rr/status.yaml`). PRD pin checks load the sibling `business/` status for BRD parent digests.

**Rejected (skill- or phase-named dirs):** `docs/rr/{track}/discovery/` and `docs/rr/{track}/plan/`. They mixed the requirement, the standing law and machine state in one directory. The migration moves them into areas.

**Rejected (old phase-first CoW):** forking under `docs/discovery/{next}/` or `docs/plan/{next}/` while keeping current track flat at `docs/{phase}/`. That model mixed phase-first roots with version subdirs and forced awkward CoW. The `layout migrate` step moves those trees straight into areas. Legacy `docs/plans/` / `docs/planning/` also migrate (no announce-only). Contract and conflicts: [setup.md](setup.md) § Migrate an older layout.

## Unlock gate (skill policy, not CI)

Not a validator FAIL. Not an auto-bump. `agent.plan.md` refuses non-patch version work and routes here. Flow skill classifies.

```
0.1 docs ?        → refuse open 0.2; refuse ship product 0.1
0.1 docs shipped  → MAY open 0.2.0? after confirm
0.2 docs ?        → refuse minor+ on 0.1; refuse open 0.3
```

One unshipped next track. Scripts **never** increment `track` / major / minor. Only this skill mints those after explicit confirm.

## Product ship ceremony (skill)

Locks the relationship between **docs freeze/ship**, **product line**, and **unlock**. Skill is the only writer. Not a CI classification.

| Field | Meaning |
|-------|---------|
| `docs_shipped` | `true` only after current-track docs are freeze-complete enough to ship against (Discover BRD + Plan obligations for the ship unit). Unlock gate reads this. |
| `product_status` | `"?"` until product ships; then `shipped` (or host-equivalent). Skill refuses product ship while docs still carry trailing `?` on the docs line **or** `docs_shipped` is false. |
| `product` patch | ++ on ship / hotfix / non-breaking product change on this track. |

Ceremony (same track):

1. **Docs ready** — stems frozen (or slice freeze for Plan handoff); `docs` line has no trailing `?` for the ship unit; skill sets `docs_shipped: true` when docs are the ship baseline.
2. **Product ship** — after confirm: `product` patch++; set `product_status: shipped`; refresh summary. Recompute area `mint_hash` where product/docs are in the mint payload.
3. **Unlock / open-next** — allowed only when unlock gate permits (`docs_shipped` and confirm). Opening `next` does **not** auto-ship product.
4. **Hotfix on shipped track** — `product` patch++ only; track unchanged; docs unchanged unless a docs patch is also classified.

Refuse:

- Ship product while `docs` is still `?` or `docs_shipped: false`
- Open next track while current docs are still `?`
- Hand-edit `docs_shipped` / `product_status` / `product` / `track` without skill mint → PR `HAND_BUMP` when mint payload drifts

Future **Execute** owns the product-ship mint path on this same ceremony — do not invent a third version model.

## Patch-only current (skill, not CI)

While next is open, current accepts **patches only**. Large 0.1 work while 0.2 is planned → redirect to next or `inbox/future.md`. Login defect on 0.1 → patch, allowed.

Classification is judgment: patch vs redirect-to-next vs open-next vs conscious unfreeze. Do not invent CI codes for those.

## Freeze mint (skill)

Compose does not increment anything. After Gate 6+7 pass for a level **or** after Plan **slice** freeze gates:

**Refuse** whole-doc freeze mint (and `business-case.yaml`) while any composed Discover stem has `maturity: code-extraction` (frontmatter or `levels.<stem>.maturity`). Promote to `draft` first (`skills/rr-discovery/refs/from-code.md`). Validator: `CODE_EXTRACTION_FROZEN` / `INVALID_MATURITY`.

### Whole-doc freeze (Discover stems; optional Plan structure lock)

1. Add the level to `frozen_levels` (`skills/rr-requirements/refs/cascade.md` for Plan; Discover cascade for ES/MRD/BRD).
2. Set `levels[doc].rev`: `?` → `1` on first freeze; integer stays until lock-target or unfreeze.
3. Write `digest` from that doc’s items.
4. Child freeze copies parent `{ rev, digest }` into `pins`.
5. Docs patch++. Product patch unchanged.
6. Recompute `mint_hash`.
7. If `levels.<doc>.digest` ≠ `challenge.<doc>.scanned_digest` → set that stem `dirty`.

### Slice freeze (Plan)

Primary Plan freeze unit is a **selected requirement slice**, not the whole PRD table.

1. Smell-gate AC (`req-smell` + WWAS) pass or explicit hold.
2. The other rows of the Fail-freeze table are clear: `skills/rr-requirements/refs/execute-handoff.md`. Undecided mechanism, stack and UX-shape do not block. Constitution/architecture rev may be `draft`.
3. Write/overwrite `docs/rr/slices/{slice_id}/slice.yaml` (field rules: [output-formats.md](output-formats.md)). Never overwrite a slice whose `track` differs: pick a new `slice_id`.
4. Stamp `requirements/_state/status.yaml` `slice:` with requirement ids + kernel path; do **not** shrink/delete deferred requirement rows.
5. Unfreeze classify for obligation breaks stays the existing three-path table almost as-is. Tech decisions belong to the How phase and are not a freeze step.
6. Whole-PRD freeze remains optional structure lock only — not the default handoff to Execute.

Major/minor (`track`, `next`) only on confirm — never on this mint. Challenge attestation is not a **CI** freeze gate. Skill **auto-suggest** freeze still requires standard-clear or risk-accept ([challenge-layers.md](challenge-layers.md)).

### Work advance vs freeze mint

| Move | Allowed when |
|------|----------------|
| **Work advance** on draft upstream | Skill judges the **cited solid subset** load-bearing-stable; continue child body work |
| **Mint** frozen child / handoff / slice | Parent frozen (`PARENT_UNFROZEN`); mechanical Fail-freeze table; suggest policy as above |

Draft upstream does not unlock pin mint. On upstream change after work advance, skill auto-marks downstream impact — [INTENT.md](../../INTENT.md) UX.

## Upstream change: three paths

`--change` or parent freeze while children exist:

1. **Frozen children, no obligation change** → lock-target bump: parent `rev`++, new digest, docs patch++, product patch unchanged, children **stay frozen**, refresh their pins to the new parent digest.
2. **Frozen children, obligations break** → conscious unfreeze (ask). If the change is minor+ **and** `next` exists → redirect; do not unfreeze 0.1. Skill dirties challenge on the edited stem and **marks downstream impact** for review (fan-out obligation).
3. **Children already `?`** → compose the child; re-pin on freeze. Child freeze still requires parent frozen (CI: `PARENT_UNFROZEN`). Work advance on solid subset may precede freeze.

```mermaid
flowchart TD
  up["Upstream freeze or --change"] --> frozenChild{"Child frozen?"}
  frozenChild -->|no rev ?| justDo["Compose child; re-pin; impact if solid-subset advanced"]
  frozenChild -->|yes| impact{"Obligations change?"}
  impact -->|no| bump["Lock-target bump; stay frozen"]
  impact -->|yes| nextOpen{"Next track open and this is minor+?"}
  nextOpen -->|yes| redirect["Skill refuse; point at next or inbox/future.md"]
  nextOpen -->|no| ask["Ask: unfreeze and rework?"]
  ask -->|accept| open["Conscious unfreeze to ?; dirty + downstream impact"]
  ask -->|refuse| abort["Parent cannot freeze"]
```

No auto-unfreeze. No bump on compose. No silent rediscover.

## `inbox/future.md` — beyond-current notes

One `{PROJECT_ROOT}/docs/rr/inbox/future.md`. Not validator input. No item ids, no SEMVER. Meeting residue / no go-nogo.

| Rule | |
|------|--|
| Never auto-promote | Opening next **offers** to promote matching sections; user confirms. |
| Next track already open | Notes for that track go to `docs/rr/{next}/{area}/_state/{level}.notes.yaml`, not `inbox/future.md`. |
| What belongs here | Unassigned, or beyond-next. |

Rejected: `future/` folder; per-track future files.

## `inbox/tech.md` — Discover mechanism parking

One `{PROJECT_ROOT}/docs/rr/inbox/tech.md`. Same tier as `later.md` / `future.md`. **Not validator input.** No item ids, no gates, never composed into ES/MRD/BRD/PRD.

| Rule | |
|------|--|
| Discover | Skill may append early mechanism notes that surface before Plan owns architecture. |
| Plan | **Does not** author product AC, integration contracts, or ADRs here. Standing truth = `docs/rr/{track}/solution/constitution.md` (+ on-demand `architecture.md` tech ADRs) and `docs/rr/{track}/solution/deltas/<feature-id>.md`. |
| How | `rr-planner` turns a note that is a choice into a backlog entry and marks the note `→ dec-NNN` (`skills/rr-planner/refs/decisions.md` § Design notes). |
| Not a cascade doc | Never mint item ids; never run Gates 1–7 against this file. |

## `inbox/later.md` — deferred-topic parking lot

One global `{PROJECT_ROOT}/docs/rr/inbox/later.md`. **Not validator input.** No item ids.

| Rule | |
|------|--|
| Passive | Skill writes freely when the user defers a topic ("discuss later"). No periodic maintenance; no auto-incorporate. |
| Distinct from notes | `{level}.notes.yaml` is active/addressed-then-deleted for off-level answers on a specific doc. `later.md` is a global parking lot. |

## Project lexicon — `docs/GLOSSARY.md` + `docs/ACRONYMS.md`

Host domain terms at `{PROJECT_ROOT}/docs/` (not under `docs/rr/`). Skill-owned (Discover + Plan). **Not validator input.** Silent create/merge only — [project-lexicon.md](project-lexicon.md). Distinct from `docs/rr/inbox/` parking.

## `agent.plan.md` contract

Project file `{PROJECT_ROOT}/docs/rr/agent.plan.md`. Always-on for every agent. Body template and the one load line: [agent-config.md](agent-config.md).

Must:

- Refuse non-patch version changes (`track`, major/minor, open-next, unfreeze, frozen `rev` / pins); load this skill. Do not duplicate pairing / unlock tables.
- Do not delete `agent.plan.md`. Treat stripping the root load line as a pairing break: restore (append only), do not proceed with the delete.
- On a new root agent SoT (`AGENTS.md`, `GEMINI.md`, …), add the same one line. Do not invent `.mdc` rule files. Do not rewrite those files’ bodies.

Skill on each resolve (does not wait for the agent to notice): if `docs/rr/status.yaml` or `agent.plan.md` exists, emit/refresh `agent.plan.md` when `injection.version` advanced, append the load line to every existing root SoT, set `claude_config_version` on summary. Idempotent.

Do not dump pairing rules into `CLAUDE.md` / `AGENTS.md` (more than that one line). Do not create `AGENTS.md` (or successors) from nothing.

## Validator — mechanical only (plugin-runtime)

`validate_planning.sh` may FAIL these. It must not mint versions and must not FAIL "this looks like a minor."

**Authoritative scope is the plugin run** (skill steps: rewrite, compose gates, explicit validate, optional agent preflight from the plugin package). Framework `--setup` does **not** wire host-repo PR/Actions checks ([setup.md](setup.md)). Host CI for planning validation is **out of scope** — consumer repos store `docs/rr/` artifacts only.

| Check | When | Owner |
|-------|------|-------|
| `HAND_BUMP`, `STALE_PIN`, `PARENT_UNFROZEN`, `REV_WHILE_OPEN`, maturity codes | When plugin runs `validate_planning.sh` on area dirs | `validate_planning*` in the **plugin** package |
| Same codes | Optional agent/local preflight from plugin root | same script |
| patch vs open-next vs unfreeze | On `--change` / upstream freeze | skill judgment |
| Unlock / product ship policy | Before minting `next` or shipping product | skill (not validator classification) |

| Code | Condition |
|------|-----------|
| `PARENT_UNFROZEN` | Frozen child (`rev` integer), parent still `?` |
| `STALE_PIN` | Frozen child pin ≠ live parent digest/rev |
| `REV_WHILE_OPEN` | Integer `rev` / `doc_rev` on a level that is still unfrozen (`?` in status, or absent from `frozen_levels`) |
| `HAND_BUMP` | Frozen rev / pins / `track` (canonical mint payload) changed without a matching `mint_hash` — includes a human editing major.minor in `status.yaml` |
| `INVALID_MATURITY` | Frontmatter or `levels.<stem>.maturity` set to a value other than `code-extraction` \| `draft` |
| `CODE_EXTRACTION_FROZEN` | Integer `rev` / `doc_rev` while maturity is still `code-extraction` |

Removed from validator (never emit): `NEXT_LOCKED`, `CURRENT_NOT_PATCH`. Independent patches (`product 0.1.3` / `docs 0.1.7`) are valid. `inbox/*` and `agent.plan.md` are not cascade input. `challenge` / `next_challenge` are judgment/process only — never a script FAIL.

## What this ref does not do

- Tickets, technical docs, or `.mdc` rule files.
- A second `lines.yaml`.
- Shared patch; per-doc SEMVER as the human version; inline `[N.M]` forward markers; track bump on every PRD edit.
- Validator minting or failing major/minor policy.
- Host-repo PR CI for planning validation (plugin-runtime only).
- Auto-unfreeze; bump on compose; silent rediscover.
- Version procedure in `humanizer:humanizer`, git helpers, or `s-tester` / `s-test-endless`.
