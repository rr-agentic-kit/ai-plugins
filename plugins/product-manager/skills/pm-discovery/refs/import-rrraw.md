# import-rrraw

**Owner:** Brownfield import path — read an engineer's existing rrraw planning output **read-only**, strip engineering content, and land product knowledge in `docs/pm/` as extraction drafts for PM confirm.

**Load when:** `action: import` (`--import <path>` or NL "import the engineer's discovery"). Skill-owned copy + validate — **no** compose `Task`, **no** humanize of imported prose unless the PM later edits it.

**Does not:** write anything under the source path (never write `docs/rr/`); import frozen state; answer or carry forward engineering decisions; mint `business-case.yaml`; freeze.

## Why this path exists

An engineer using rrraw on a live product often has the best written record of what the product is, who it serves, and what was decided. This is how that brownfield product knowledge reaches the PM without the PM reading code: the engineer's discovery/plan docs come in, engineering content stays behind, and the PM confirms what remains.

## Source map (read-only)

`<path>` is the source project root or its `docs/rr/` folder. Track = the source's current track from `docs/rr/status.yaml` unless the user names one. A project that has not migrated to the rrraw 1.0 layout keeps the same files at the older path: when the first path is missing, read the older one.

| Read | Older path | Use |
|------|------------|-----|
| `docs/rr/status.yaml` | `docs/rr/rrr-status.yaml` | Current track, phase, which stems exist — **ignore** freeze, product version, and ship fields |
| `docs/rr/{track}/business/executive-summary.md`, `mrd.md`, `brd.md` | same names in `docs/rr/{track}/discovery/` | Discover stems → land as extraction drafts |
| `docs/rr/{track}/business/_state/items.json` | `docs/rr/{track}/discovery/items.json` | Item records — keep item IDs |
| `docs/rr/{track}/business/_state/status.yaml` | `docs/rr/{track}/discovery/status.yaml` | Which stems exist + challenge history (as evidence only) — never copy revs, pins, digests, `mint_hash` |
| `docs/rr/{track}/business/_state/decision-ledger.yaml` | `docs/rr/{track}/discovery/decision-ledger.yaml` | Product reasons / assumptions / risks — filtered (below) |
| `docs/rr/{track}/business/business-case.yaml` | `docs/rr/{track}/discovery/business-case.yaml` | Evidence only (seed facts, metrics, beachhead) — never landed as a handoff file |
| `docs/rr/{track}/requirements/prd.md` + `_state/items.json` | `docs/rr/{track}/plan/prd.md` + `items.json` | PRD stem + items → land in `docs/pm/{track}/plan/` as extraction draft |
| `docs/rr/{track}/solution/constitution.md` | `docs/rr/{track}/plan/constitution.md` | Product principles + UX baseline rows only (below) |

Anything not listed is not read.

## Strip list

| Drop | Why / what instead |
|------|--------------------|
| `tech.md`, `architecture.md`, `adrs/`, `deltas/` | Engineering decisions — not PM scope; not read |
| Constitution rows about stack, architecture, mechanism, code rules, testing, infra | Keep product principles, global UX baseline, product non-goals only |
| `slices/`, `execute-slice.yaml`, `tasks/` | Engineering execution — not read |
| Decision-ledger entries about mechanism / how-to-build | Drop; when the entry implies a product constraint, restate the constraint and park the open question in `docs/pm/eng-handoff.md` as Engineering handoff (out of PM scope) |
| Item text that prescribes mechanism | Keep the user-observable outcome; park the mechanism wording to `docs/pm/eng-handoff.md` |
| Effort sizes `S`/`M`/`L`/`XL` | Omit `_effort_:` (the validator here accepts only point values); quote the size in the Effort request and mark **Effort pending (eng)** |
| Numeric Effort values without engineering provenance | Keep the value in `_effort_:` but mark **Effort pending (eng)** until engineering confirms (`skills/pm-planner/refs/effort-request.md`); freeze refuses until sourced |
| Product version / patch / ship fields (`product`, `product_status`, `docs_shipped`) | No product versioning in `docs/pm/` |
| Frozen revs, pins, digests, `mint_hash`, challenge attestations | Never import frozen state — every landed stem starts `rev: ?` |

## Landing

1. Resolve target `docs/pm/{track}/` (same track number as the source unless the user names one). Existing stems there → route `ask` (no silent overwrite).
2. Copy each kept stem into `docs/pm/{track}/discovery/` or `docs/pm/{track}/plan/` after the strip pass. Stamp frontmatter **`maturity: code-extraction`** (read as "extraction draft") and mirror it on `status.yaml` `levels.<stem>.maturity`; all revs `?`.
3. Copy filtered `items.json` records and `decision-ledger.yaml` entries. **Keep item IDs** as-is — do not re-mint.
4. Write product-only `constitution.md` when product rows survive the strip.
5. From the plugin root run `sh scripts/validate_planning.sh --rewrite <phase-dir>` for each landed phase dir, then `sh scripts/validate_planning.sh <phase-dir>`. Fix what the validator reports; do not hand-edit around it.
6. Record provenance: `sh scripts/session_state.sh append-decision` per landed stem (`import: <source path> @ <date>`, stripped categories, effort-pending item IDs), and append a `raw-history/` entry noting the import source and what was dropped.
7. Append parked mechanism questions to `docs/pm/eng-handoff.md`.

## Questions

Same as [from-product.md](from-product.md) § Contradiction-only clarification: ask only when imported facts contradict each other or a blocking posture field cannot be read without inventing. Cap stays `preferences.questions_per_cycle`. No polish interview.

## Promote to draft

Same as [from-product.md](from-product.md) § Promote to draft. Accepting the import as-is leaves `code-extraction` and freeze stays blocked.

## Done when

- Kept stems + items landed under `docs/pm/{track}/` with `maturity: code-extraction`, revs `?`, item IDs unchanged
- Strip list applied; nothing written under the source path
- `--rewrite` + validate clean for each landed phase dir
- Provenance in session-state decisions + `raw-history/` note
- Effort values without eng provenance marked **Effort pending (eng)**
- Mechanism questions parked in `docs/pm/eng-handoff.md`
- Contradiction queue drained or explicitly held; **no** freeze / handoff

**Stop when:** source path missing or holds no discovery/plan docs (`INVALID_INPUT_PATH`); user refuses overwrite of existing `docs/pm/{track}/` stems; user abort.
