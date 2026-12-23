# s-prepare input resolution

**Audience:** Every `s-prepare` invoke (step **resolve**).

## Kernel path

| Input | Action |
|-------|--------|
| Explicit `slice.yaml` path | Load that file |
| `--prepare` / NL without path | Prefer asking parent for an explicit path. If still omitted: read current track from `docs/rr/status.yaml` → `slice.id` from `docs/rr/{track}/requirements/_state/status.yaml` → open `docs/rr/slices/{slice.id}/slice.yaml` only if its `track` matches and it is pin-complete → else **Stop** → **rr-requirements**. Emit one `kernel_path` (or empty→stop). **Do not** glob-dump planning trees into context for the LLM to filter. |
| Only `docs/rr/{track}/plan/execute-slice.yaml` exists | Project not migrated. **Stop** → `refs/planning/setup.md` § Migrate an older layout; do not write tasks first |
| Missing or unfrozen | **Stop** → **rr-requirements** (`execute-handoff` / freeze) |

## Load set (after path resolves)

1. Kernel five fields + `slice_id` + pins (`requirement_ids`, `delta_paths`, constitution/architecture revs, AC refs)
2. Each `delta_paths` file, relative to `docs/rr/{track}/solution/` (must exist)
3. Constitution INDEX from `docs/rr/{track}/solution/constitution.md` (always-load standing law)
4. Cited tech ADRs only (on-demand from architecture.md / `adrs/`)
5. AC refs named in pins

Task files written before the layout migration may cite old paths: resolve them with the table in `refs/planning/output-formats.md` § Tasks; do not edit them.

Do not load full PRD into context unless a pin forces a specific section.

## Posture classify

Apply [sequencing.md](sequencing.md) posture table (tokens `greenfield` \| `brownfield` \| `docs_ahead` \| `conflict`, including **conflict** stop/AskQuestion). Emit exactly one of those four tokens.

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

- No freeze / incomplete pins / missing delta files
- Planning-only request without prepare intent → **rr-requirements**
- Implement intent without prepare → **s-coder** (parent router)
