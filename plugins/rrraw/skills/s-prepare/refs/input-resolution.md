# s-prepare input resolution

**Audience:** Every `s-prepare` invoke (step **resolve**).

## Kernel path

| Input | Action |
|-------|--------|
| Explicit `slice.yaml` path | Load that file |
| `--prepare` / NL without path | Prefer asking parent for an explicit path. If still omitted: read current track from `docs/rr/status.yaml` → `slice.id` from `docs/rr/{track}/requirements/_state/status.yaml` → open `docs/rr/slices/{slice.id}/slice.yaml` only if its `track` matches and it is pin-complete (`refs/planning/output-formats.md` § `slices/{slice_id}/slice.yaml`) → else **Stop** → **rr-requirements**. Emit one `kernel_path` (or empty→stop). **Do not** glob-dump planning trees into context for the LLM to filter. |
| Only `docs/rr/{track}/plan/execute-slice.yaml` exists | Project not migrated. **Stop** → `refs/planning/setup.md` § Migrate an older layout; do not write tasks first |
| Missing or unfrozen | **Stop** → **rr-requirements** (`execute-handoff` / freeze) |

## Load set (after path resolves)

1. Kernel prose fields + `slice_id` + pins (`requirement_ids`, `horizon`, `posture`, `metrics`, `delta_paths`, constitution/architecture revs, AC refs). An older kernel without `horizon`, `posture` and `metrics` is fine: use the current horizon and the posture recorded in the backlog
2. Each `delta_paths` file, relative to `docs/rr/{track}/solution/` (must exist; the list may be empty)
3. Constitution INDEX from `docs/rr/{track}/solution/constitution.md` (always-load standing law)
4. Cited tech ADRs only (on-demand from architecture.md / `adrs/`)
5. AC refs named in pins
6. Entries of this `track` in `docs/rr/decisions.yaml` (`refs/planning/decision-horizons.md`). No file → none.
   - `decided` → use `chosen`
   - `assumed` → apply the ask rule, reading *current horizon* as `pins.horizon`. It holds → set the entry to `open` and treat it as below. It does not → use `default`
   - `open`, due at or before `pins.horizon` → a topic for the tech gate. Owned by `rr-requirements` or `rr-discovery` → **stop** and route to that owner: it is a product decision
   - `open`, due later → leave it
7. `docs/rr/{track}/solution/solution-brief.md`: patterns to follow, choices, § Foundation. No file → go on
8. `docs/rr/slices/{slice_id}/brief.md`. No file → go on
9. A slice with a UI: `ux-flow.md` of the slice (§ UI slice), and of `docs/rr/{track}/solution/ux/structure.md` only the rows of the screens and components that `ux-flow.md` names. Brownfield also **Reuse first** of `ux/inventory.md`
10. KPIs and events of the slice: `refs/planning/measurement.md` § Names and the chain. No `metrics.yaml` → none

Task files written before the layout migration may cite old paths: resolve them with the table in `refs/planning/output-formats.md` § Tasks; do not edit them.

Do not load full PRD into context unless a pin forces a specific section.

## UI slice

`skills/rr-planner/refs/foundation.md` § Does the scope have a UI? decides. Yes, and `docs/rr/slices/{slice_id}/ux-flow.md` is missing or out of date (`skills/rr-planner/refs/shape.md` § Still fits) → load `skills/s-ux/SKILL.md` with `--plan --slice <slice_id>` before the tech gate. It runs its own `--journeys` or `--inventory` first when one is missing. The UX-shape choices it leaves `open` become topics of the tech gate. The planner already ran it → nothing to load.

## Posture classify

Apply [sequencing.md](sequencing.md) posture table (tokens `greenfield` \| `brownfield` \| `docs_ahead` \| `conflict`, including **conflict** stop/AskQuestion). Emit exactly one of those four tokens. It describes the code this slice touches; `pins.posture` describes the whole track and may differ.

## Output payload (session)

```yaml
kernel_path: string
slice_id: string
track: string
posture: greenfield | brownfield | docs_ahead | conflict
pins: object
pending_tech: []   # filled in tech gate; [] or list of {topic, blocked_task_ids, status}
```

## Stop conditions

- No freeze / kernel not pin-complete / missing delta files. An undecided mechanism, stack or UX-shape is not a stop: [tech-decisions.md](tech-decisions.md)
- Planning-only request without prepare intent → **rr-requirements**
- Implement intent without prepare → **s-coder** (parent router)
