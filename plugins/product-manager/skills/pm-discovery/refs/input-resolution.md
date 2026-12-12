# input-resolution

**Owner:** Normalize raw flags and natural-language intent into a canonical discovery payload before any agent invocation.

**Scope:** `pm-discovery` only. Plan actions (`--prd`, `--research`, PRD compose) belong to `pm-planner` — do not invent them here.

Shared schemas and freeze rules: `refs/planning/contracts.md`, `refs/planning/baselines.md`, `refs/planning/output-formats.md`, `refs/planning/setup.md`. Load the shared package directly.

Skill autonomy (not question delivery): [`../../../refs/shared/auto-policy.md`](../../../refs/shared/auto-policy.md) — planning floors only.

## Declared defaults

```yaml
defaults:
  auto: false       # --auto skips pure confirms only; never invent founder facts
  dry_run: false
```

## Responsibilities

- Recognize primary action flags (exactly one per invocation).
- Parse shared selectors: `--input`, `--output-dir`, `--format`, `--depth`, `--text-mode`, `--resume`, `--change` + `--section` + `--target`.
- Resolve `PROJECT_ROOT` and default `output_dir`.
- Fall back to NL intent when no explicit action flag is present.
- Apply conflict matrix and precedence rules.
- Emit `NormalizedPayload` (see `refs/planning/contracts.md`) plus `resolution_trace`.

## Primary action flags

| Flag | `action` value |
|------|----------------|
| `--discover` | `discover` |
| `--all` | `discover` |
| `--from-product` | `from-product` |
| `--import <path>` | `import` (sets `import_path`) |
| `--executive-summary` | `executive-summary` |
| `--exec-summary` | `executive-summary` (legacy alias — prefer `--executive-summary`) |
| `--mrd` | `mrd` |
| `--brd` | `brd` |
| `--change` | `change` |
| `--challenge` | `challenge` |
| `--review` | `challenge` |
| `--setup` | `setup` |
| `--resume` | _(selector)_ — sets `resume: true`; not a second primary when paired with continue-intent |

When no primary flag is present, do not emit a payload yet. Run **NL intent fallback**, then **Out-of-scope NL**, then **Status-first routing**. Default `action` = `discover` only when routing picks `from-0` (no cascade `{stem}.md`; `status.yaml` / `agent.plan.md` alone do not count). Bare invoke **never** silent-rediscovers. Combining `--setup` with another primary → `CONFLICTING_FLAGS`. `--setup` never starts discover/compose. `--from-product` and `--import` are exclusive with other primaries and with each other (same conflict class as `--discover`).

### Not discovery primaries

| Flag / intent | Resolution |
|---------------|------------|
| `--prd` | `OUT_OF_SCOPE` — cite `pm-planner` (Plan: PRD+). Do not expand cascade to PRD. |
| `--research` | `OUT_OF_SCOPE` — cite `pm-planner`. Discovery challenge is `--challenge` / `--review` only. |
| NL: product requirements, PRD, features, RICE, stories | `OUT_OF_SCOPE` → `pm-planner` unless a discovery primary is already present |
| NL: market research phase, competitor deep-dive as post-compose research | `OUT_OF_SCOPE` → `pm-planner --research` |

## Project root

`PROJECT_ROOT`:

1. `git rev-parse --show-toplevel` if the working tree is a git repo.
2. Else workspace / current working directory root.

Default `output_dir` = `{PROJECT_ROOT}/docs/pm/{track}/discovery/` (track from `docs/pm/pm-status.yaml`, default `0.1`). `--output-dir` always wins. When phase `status.yaml.next` is set and the route is `continue-next-track` (or `--target` names that track), set `output_dir` to `{PROJECT_ROOT}/docs/pm/{next}/discovery/` unless `--output-dir` was explicit. Summary `pm-status.yaml`, `agent.plan.md`, `future.md`, `eng-handoff.md` (Engineering handoff (out of PM scope) parking file), and `later.md` stay in `{PROJECT_ROOT}/docs/pm/`; phase detail under `docs/pm/{track}/discovery/` (`refs/planning/baselines.md`).

## Shared selectors

| Selector | Values | Default |
|----------|--------|---------|
| `--input` | file path or directory | null (conversation context; for `from-product`, evidence defaults to product docs under `PROJECT_ROOT` — never source code) |
| `--output-dir` | directory path | `{PROJECT_ROOT}/docs/pm/{track}/discovery/` |
| `--format` | `md` | `md` |
| `--depth` | `shallow`, `standard`, `deep` | `standard` |
| `--text-mode` | _(flag, no value)_ | off — questions use `AskQuestion` |
| `--resume` | _(flag, no value)_ | off — start fresh or from `--input` |
| `--change` | _(flag, no value)_ | off — discover/resume/challenge as resolved |
| `--section` | item id, heading, or section name | null — required with `--change` |
| `--target` | cascade level (`executive-summary` \| `mrd` \| `brd`) and/or track (`0.1`, `next`, `current`) | null — required with `--change`; default track is current |
| `--questions-per-cycle` | positive integer | `1` — max AskQuestion count per address cycle |

`--format yaml` and `--format json` are not plan-document formats. Do **not** alias either to md. Emit `UNSUPPORTED_FORMAT`.

Allowed JSON on disk (not selected by `--format`): `items.json` and `session-state.json`. Agent `Task` payloads stay JSON (internal). `payload.format` stays `"md"`. Durable project knowledge is `docs/pm/pm-status.yaml` (summary) + `docs/pm/{track}/discovery/status.yaml` (detail); skill-owned — `refs/planning/baselines.md`. `business-case.yaml` is YAML handoff — [business-case-handoff.md](business-case-handoff.md).

### Question mode

| Layer | Field | Values |
|-------|-------|--------|
| Persisted config | `preferences.question_mode` | `ask` (default) \| `text` \| `adaptive` |
| Payload | `question_mode` | Resolved from preferences; legacy persisted `auto` → normalize to `adaptive` on read |
| Per-question (when effective = `adaptive`) | `delivery` | `ask` \| `text` — chosen per clarification at surface time |

| Flag / signal | `question_mode` |
|---------------|-----------------|
| _(default)_ | `ask` — structured `AskQuestion` |
| `--text-mode` | `text` — questions inline in chat (this invocation only) |
| NL during resolve (“adaptive question mode”, “auto question mode”) | `adaptive` — confirm-once persist to `preferences.question_mode` (**not** skill `--auto`) |
| Resume | Read stored `preferences.question_mode`; default `ask` when absent |

**Effective mode:** `payload.question_mode` after `--text-mode` override. All Q&A surfaces honor **effective** delivery: `text` → inline chat; `ask` → `AskQuestion`; `adaptive` → per-question heuristic ([goal-anchor.md](goal-anchor.md) § Question patterns). Record chosen `delivery` on each raw-history turn and in `pending_clarifications[]`.

### Questions per cycle

Address-loop batch size. Persisted in `session-state.json` `preferences.questions_per_cycle`. Default never silently rises above `1` without explicit opt-in.

**Anti-trigger:** QPC sizes AskQuestion batches only (N Q → N A per address cycle). It does **not** schedule `--challenge` / re-attest — `refs/planning/challenge-layers.md`.

| Flag | `preferences.questions_per_cycle` |
|------|-----------------------------------|
| _(default)_ | `1` — one question per address cycle |
| `--questions-per-cycle N` | `N` (integer ≥ 1) |

Confirm-once (same pattern as [project-posture.md](project-posture.md)): on first explicit `--questions-per-cycle N`, persist to `session-state.json`. Resume reads the stored value; do not re-ask unless the user passes a new explicit value.

### Resume

| Flag | Behavior |
|------|----------|
| `--resume` | Project `session-state.json` via `scripts/session_state.sh view` from `--output-dir`; continue from `checkpoint.current_level`; append Q&A to `raw_history_path`. Route: `resume`. Full-file `Read` of the checkpoint is a procedure fail. |
| Auto-resume | If `session-state.json` exists in `--output-dir` and user says "continue" / "resume" in NL → treat as `--resume` |

`--resume` = continue-open. It does not start `--change` and does not rediscover from 0.

### `--change` (section + target)

`--change` is a primary action. It requires `--section` and `--target`.

| Selector | Meaning |
|----------|---------|
| `--section` | What to change: item id (`ES-1`, `MRD-2.1`, `BRD-3.1`), heading, or doc-standard section name |
| `--target` | Where: cascade level (`executive-summary`…`brd`) and/or track (`0.1`, `0.2`, `current`, `next`) |

`--target prd` → `OUT_OF_SCOPE` (Plan owns PRD). `--discover` overrides status-first (force discover path). `--change` does not combine with `--discover` / level flags / `--challenge`.

After payload emit, the skill **classifies** (judgment):

| Classify as | When |
|-------------|------|
| **patch** | Obligation-preserving on current (defect, lock-target, docs patch). Allowed while next is open. |
| **redirect-to-next** | Minor+ on current while `next` is open → refuse; point at next or `future.md`. |
| **open-next** | Current docs frozen, no next, user wants minor+ → confirm, then mint `next` as `{track+minor}.0?`. Refuse if current docs still `?`. |
| **unfreeze** | Obligations break, no next (or patch-sized). Ask. Never auto-unfreeze. |

Unlock / patch-only-current: `refs/planning/baselines.md`. Do **not** emit `NEXT_LOCKED` or `CURRENT_NOT_PATCH`.

### Depth normalization

| Value | Discovery behavior |
|-------|-------------------|
| `shallow` | Executive-summary only — **no** PRD skip path, **no** MRD/BRD auto-include |
| `standard` | Full discovery cascade (ES → MRD → BRD) with standard gates |
| `deep` | Full discovery cascade + mandatory challenge pass at **deep** layer (`chain` += `challenge`; `challenge_depth: deep`) |

There is no discovery path that writes PRD by skipping middle levels.

### Challenge depth

| Signal | `challenge_depth` | Attestation when clean |
|--------|-------------------|------------------------|
| `--challenge` / `--review` without `deep` | `standard` | `clean-shallow` |
| `--challenge deep` / discover `depth: deep` chain / NL “deep challenge” | `deep` | `clean-deep` |

Parse `deep` as a challenge mode — bare `--challenge` is **standard**, not deep. Layers: `refs/planning/challenge-layers.md`.

### Input normalization

1. If `--input` is a directory, scan for existing discovery docs (`executive-summary`, `mrd`, `brd` with `.md`; accept legacy `exec-summary.md` once and rewrite to `executive-summary.md`). Cascade `{stem}.yaml` in that dir is stale — rewrite (below), not live yaml mode. Presence of `prd.md` alone does not make this Plan — still discovery-scoped for this skill.
2. If `--input` is a file, treat as seed context for discovery.
3. Reject non-existent paths.
4. `--import <path>`: must exist and contain discovery or plan docs per [import-rrraw.md](import-rrraw.md) § Source map; read-only — never write under it.

### Stale cascade rewrite

After a successful payload, before any `Task` (discover, challenge, resume): if `output_dir` already has cascade docs (`{stem}.md` or stale `{stem}.yaml` for `executive-summary`/`mrd`/`brd`), run from the **loaded skill’s plugin root** (same package as this skill — not an older cache version):

```bash
sh scripts/validate_planning.sh --rewrite <output_dir>
```

Same for `--input` when it is a directory of cascade docs and differs from `output_dir`. `--rewrite` migrates list-meta, `{stem}.yaml` → canonical `{stem}.md` (deletes the yaml sibling), and **`>` blockquote leaf bodies → plain prose**. Skip when no cascade files exist (greenfield). Do not treat yaml as a live `--format`. Remaining `>` bodies are `STALE_FORMAT` until rewrite succeeds.

**Anti-trigger:** Never require `>` on leaf bodies. Never refuse removing `>`. Before any format refuse, Read `refs/planning/doc-standards/item-schema.md` §Canonical item surface from the same plugin root as the script (batch) — do not Grep older cache copies or invent `BODY_NOT_BLOCKQUOTE`.

## NL intent fallback

When no primary action flag is detected, map phrases (case-insensitive, first match wins):

| Intent signal | `action` |
|---------------|----------|
| setup, bootstrap planning, init plans | `setup` |
| status, where are we, what's left, what's missing (in discovery / the docs) | `status` — [Status report](#status-report) |
| import engineering docs, take over the engineer's discovery, import from `<path>` | `import` (path required; missing → ask once) |
| from product, extract discovery from our existing product, document the live product from its docs / help center / release notes | `from-product` |
| discover, start discovery, new venture, greenfield problem, validate idea | `discover` |
| exec summary, executive summary, vision, problem statement, proceed/hold/kill memo | `executive-summary` |
| market, MRD, competitive landscape, beachhead | `mrd` |
| business requirements, BRD, stakeholders, objectives | `brd` |
| challenge, review, critique, devil's advocate, pre-mortem, red-team | `challenge` |
| resume, continue discovery, pick up where we left off | `discover` + `resume: true` |
| change, revise, patch the, update the ES/MRD/BRD/… | `change` (extract `--section` / `--target` from NL; missing both → `CHANGE_MISSING_SELECTORS`) |

`status` NL is listed **before** `discover` / `challenge` so “what's missing from discovery” reports instead of composing or challenging. `import` / `from-product` NL are listed **before** generic `discover` so brownfield extraction intent wins. NL asking to read source code or git history is **not** `from-product` — it is code work (out of scope below); point to `--import` for engineering's extraction.

If multiple intent signals match with equal confidence → `AMBIGUOUS_ACTION`.

Match is token-aware, not naive substring: `review` does not match `code review`; `plan` in "plan a refactor" is out-of-scope code work (below), not discover.

### Status report

`action: status` is read-only: **no** compose, **no** challenge `Task`, no doc or session-state writes. Read `status.yaml` + `sh scripts/session_state.sh view --path {output_dir}/session-state.json` (never full-file `Read`), then report:

1. Frozen levels (rev per stem)
2. Challenge verdict per stem (attestation stamp + open finding count)
3. Freeze blockers (mechanical gates, partial notes, open premise-critical findings)
4. Open owner questions — **discovery-scope only**: each passes the Clarification probe ([challenge-method.md](challenge-method.md)); unanswered sub-parts already recorded as holds are not re-asked (`refs/planning/challenge-layers.md` founder-question step)
5. Delivery-level holds as **one line**: count + pointer to `docs/pm/{track}/plan/prd.notes.yaml` — never the list

Next Up per `refs/planning/progress.md`.

### Out-of-scope NL

Runs only when **no primary action flag** is present **and** the NL intent table did not match. If either matched, skip this check (flags and discovery phrases win — e.g. `--discover` or "discover a billing problem").

If the utterance matches a **When not to use** class below → `OUT_OF_SCOPE`. Do not default `discover`. Do not start posture. Do not edit implementation files.

| Class | Match (case-insensitive; examples, not an exhaustive regex) |
|-------|--------------------------------------------------------------|
| Plan / PRD work | Request for PRD, product requirements, RICE/RIC, stories, feature backlog, `--prd`, or Plan entry without discovery freeze |
| Research phase | Post-compose market research, `--research`, competitor deep-dive as a research report |
| Code / ticket work | Implement, refactor, rewrite a service, review **code**, file tickets, tune production config, debug, hotfix, or read source code / config / git history to infer the product (that is engineering's extraction — suggest `--import <path>`) |
| Artifact-type advice | Asking whether something should be a skill, command, agent, rule, or workflow — unless they asked to discover that product as a venture |
| Launch / GTM execution | Launch calendar, campaign plan, battlecard, growth-loop execution |

On `OUT_OF_SCOPE`: return `PhaseError` with `message` citing SKILL **When not to use**, and that they may pass `--discover` (or a level flag) for Discover, or load `pm-planner` for Plan/research.

### Posture hints (not an action)

NL tokens `greenfield`, `brownfield`, `existing`, `signed v1` **seed** the [project-posture.md](project-posture.md) confirm step. They are not a primary action flag and do not change `cascade_levels`. `greenfield` in the table above still maps to `discover` when no other action is present.

## Conflict matrix

| Dimension | Rule |
|-----------|------|
| Action | Exactly one primary action per invocation |
| Cascade focus | `--executive-summary` / `--exec-summary` / `--mrd` / `--brd` are mutually exclusive with `--discover`/`--all`/`--from-product`/`--import` and with `--change` |
| `--change` | Primary only. Requires `--section` and `--target` (flags or NL). Combining with `--discover`/`--all`/`--from-product`/`--import`/level flags/`--challenge` → `CONFLICTING_FLAGS`. Missing selectors → `CHANGE_MISSING_SELECTORS`. `--target prd` → `OUT_OF_SCOPE`. |
| `--challenge` / `--review` | Primary only. Requires existing docs (`--input` or `--output-dir`). Combining with another primary (e.g. `--discover --challenge` or `--from-product --challenge`) → `CONFLICTING_FLAGS`. `depth: deep` appends challenge to the **discover** chain only — not a second primary; never auto-appended for `from-product` / `import`. |
| `--setup` | Primary only. Bootstrap/repair. Combining with `--discover`/`--all`/`--from-product`/`--import`/level flags/`--change`/`--challenge` → `CONFLICTING_FLAGS`. Never starts discover. |
| `--from-product` | Primary only. Exclusive with `--discover`/`--all`/`--import`/level flags/`--change`/`--challenge`/`--setup` → `CONFLICTING_FLAGS`. Depth still trims stems; no auto challenge in chain. |
| `--import <path>` | Primary only. Exclusive with `--discover`/`--all`/`--from-product`/level flags/`--change`/`--challenge`/`--setup` → `CONFLICTING_FLAGS`. Path required. Depth ignored (imports what the source has); no auto challenge in chain. |
| `--prd` / `--research` | Never valid as discovery primaries → `OUT_OF_SCOPE` (not `CONFLICTING_FLAGS`) |
| Format | Single value only; must be `md` |
| Depth | `shallow` cannot combine with `--mrd` / `--brd` (those imply ancestors through that level) |

## Precedence

1. Explicit CLI flags beat NL intent.
2. Among explicit flags, left-to-right order in argv is tie-breaker for logging only; conflicts still error.
3. Defaults apply only after successful resolution (no error).
4. No explicit action flag, no NL intent match, and not out-of-scope → **Status-first routing** (below). `discover` only when that pick is `from-0`.

## Status-first routing

Load `docs/pm/pm-status.yaml` (glance), then `{output_dir}/status.yaml` (or `{PROJECT_ROOT}/docs/pm/{track}/discovery/status.yaml` when `output_dir` is a next-track phase dir). For checkpoint: run `sh scripts/session_state.sh view --path {output_dir}/session-state.json` (preset `resume`) — **never** `Read` the whole `session-state.json` into context. Pick **one** route. Do not start posture until this pick is done. Missing file → no checkpoint (`MISSING_CHECKPOINT` when `--resume`).

| `payload.route` | When |
|-----------------|------|
| `from-0` | No cascade `{stem}.md` for discovery stems. Greenfield discover **or** `--from-product` / `--import` with empty stems. Summary / phase `status.yaml` / `agent.plan.md` alone do **not** count as in-progress. |
| `resume` | `--resume`, or NL continue, or checkpoint `paused` / `in_progress` with pending work. Promote extraction drafts (`code-extraction`) → `draft` when continue-shaping ([from-product.md](from-product.md)). |
| `continue-discover` | Cascade `{stem}.md` exists AND current-track discovery levels still `rev: ?` (unfrozen). Continue the open cascade. |
| `start-change` | `--change` (or NL change) and no in-flight change checkpoint. |
| `continue-change` | `--change` / NL change with an in-flight change on that section+target. |
| `continue-next-track` | `next` set and next-track docs still `?`; user is working that track (or `--target next`). |
| `ask` | Bare invoke, discovery docs frozen / `discovery_complete`, nothing open — **do not** rediscover. Ask: patch / `--change` / open-next / hand off to Plan / stop. **Also** `--from-product` / `--import` when cascade stems already exist — no silent overwrite; ask before replace. |

`--discover` / `--all` / `--from-product` / `--import` / a level flag **overrides** this pick (still expand `cascade_levels` as below). `--from-product` / `--import` with existing stems still routes `ask` (no silent overwrite) unless the user confirms replace. Override does not skip unlock stops in `refs/planning/baselines.md`.

Classify patch vs redirect-to-next vs open-next vs unfreeze per `--change` above. Those are skill stops, not validator codes.

## Normalized payload schema

```json
{
  "action": "discover",
  "input": null,
  "output_dir": "{PROJECT_ROOT}/docs/pm/0.1/discovery/",
  "format": "md",
  "depth": "standard",
  "challenge_depth": "standard",
  "question_mode": "ask",
  "resume": false,
  "from_product": false,
  "import_path": null,
  "route": "from-0",
  "change_section": null,
  "change_target": null,
  "cascade_levels": ["executive-summary", "mrd", "brd"],
  "chain": ["discover", "compose"],
  "resolution_trace": {
    "source": "flags",
    "flags_seen": ["--discover"],
    "nl_matched": null,
    "errors": []
  }
}
```

### `cascade_levels` expansion (skill layer)

| `action` | `cascade_levels` |
|----------|------------------|
| `discover` | All three discovery levels (trimmed by `depth`) |
| `from-product` | Same depth trim as `discover` |
| `import` | Stems present in the import source ([import-rrraw.md](import-rrraw.md)) |
| `executive-summary` | `["executive-summary"]` |
| `mrd` | `["executive-summary", "mrd"]` |
| `brd` | `["executive-summary", "mrd", "brd"]` |
| `change` | Ancestors through `--target` level (same expansion as that level flag). Track from `--target` / `route`. |
| `challenge` | `[]` (reads existing docs) |
| `setup` | `[]` |
| `status` | `[]` |

Never emit `prd` in discovery `cascade_levels`.

### `depth` trimming

| `depth` | Effective `cascade_levels` for `discover` / `from-product` |
|---------|-------------------------------------------|
| `shallow` | `["executive-summary"]` only |
| `standard` | all three |
| `deep` | all three; for `discover` only, `chain` appends `challenge` with `challenge_depth: deep` — **`from-product` never auto-appends challenge** |

### `chain` expansion

| `action` | Default `chain` |
|----------|-----------------|
| `discover` | `["discover", "compose"]` per level; after BRD freeze → handoff ([business-case-handoff.md](business-case-handoff.md)) |
| `from-product` | `["from-product", "compose"]` — **no** auto challenge; **no** freeze-handoff in this chain ([from-product.md](from-product.md)) |
| `import` | `["import"]` — **no** compose, **no** auto challenge, **no** freeze-handoff ([import-rrraw.md](import-rrraw.md)) |
| `challenge` | `["challenge"]` — mode from `challenge_depth` (default **standard**) |
| `setup` | `["setup"]` |
| `status` | `["status"]` — read-only report, no compose / challenge |
| single-level focus | `["discover", "compose"]` for specified levels |
| `change` | `["discover", "compose"]` for `cascade_levels` (patch / lock-target / unfreeze as classified) |

Ideation (when gated) runs skill-inline before L1 compose — not a separate `chain` action. **`from-product` and `import` skip ideation.** Humanize is skill-owned after compose draft — [compose-prose.md](compose-prose.md).

## Deterministic errors

Stop immediately; do not invoke agents. Return `PhaseError` with code below.

| Code | Condition |
|------|-----------|
| `AMBIGUOUS_ACTION` | Multiple primary actions after flag + NL resolution |
| `CONFLICTING_FLAGS` | Mutually exclusive flags (e.g. `--discover` + `--challenge`) |
| `INVALID_INPUT_PATH` | `--input` or `--import` path does not exist (or `--import` source has no discovery/plan docs) |
| `MISSING_DOCS` | `--challenge` with no docs in input or output-dir |
| `MISSING_CHECKPOINT` | `--resume` but no `session-state.json` in `--output-dir` |
| `CHANGE_MISSING_SELECTORS` | `--change` (or NL change) without both section and target |
| `UNSUPPORTED_FORMAT` | Format not `md` (including `yaml` and `json`) |
| `UNSUPPORTED_DEPTH` | Depth not in allowed set |
| `OUT_OF_SCOPE` | `--prd` / `--research`, Plan/PRD NL, research-phase NL, code/ticket work, or artifact-type advice with no discovery primary |

Error response shape: see `refs/planning/contracts.md` `PhaseError`.
