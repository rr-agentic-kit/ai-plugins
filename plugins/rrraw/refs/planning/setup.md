# setup

**Owner:** `--setup` bootstrap/repair of the project `docs/rr/` framework (versioned tracks with `business/`, `requirements/` and `solution/` areas). Host repos keep **planning artifacts only** — `--setup` does **not** install host CI/Actions. Mechanical `validate_planning` ownership stays with the **plugin** (skill steps invoke `scripts/validate_planning.sh`). Section names reused by resolve rewrite/sync.

**Load when:** `payload.action` is `setup`; resolve finds an older layout (§ Migrate an older layout); resolve when rewrite or `--sync-agent-config` already runs (same section names). Phrases: [progress.md](progress.md).

`--setup` is primary-only. It never starts discover/compose. First compose remains the safety net if setup was skipped. Both `rr-discovery` and `rr-requirements` invoke the **same** framework setup.

## Invoke

```bash
sh scripts/validate_planning.sh --setup --repo-root <PROJECT_ROOT>
# optional: --docs-root <dir>   # default {PROJECT_ROOT}/docs
# optional: --dry-run           # print the layout migration plan, write nothing, stop
```

**Before running it in a project with an older layout:** `--setup` migrates without asking. Follow § Migrate an older layout (dry run, show, confirm) first.

**Plugin root:** Run that script from the **same package root as the loaded skill** (`SKILL.md` → plugin root → `scripts/`). Do not Glob an older `~/.claude/plugins/cache/**/0.0.4-rc-N` sibling. Format disputes: Read `refs/planning/doc-standards/item-schema.md` §Canonical item surface from that same root (batch with the script invoke) — never invent format law from memory or an older cache.

Do **not** pass a plans-dir positional. Create dirs if missing. Do **not** invent cascade docs, empty inbox files, `solution/`, `slices/`, `metrics.yaml` or `decisions.yaml`: the first write creates them. Do **not** create missing root SoT files.

Script stdout: one machine line per section (`section\tcreated|fixed|ok|failed\tmessage`). Map to [progress.md](progress.md). Fail a section → that section `failed`; later sections still run; overall exit non-zero if any failed. One exception: when a write error interrupts `layout migrate`, setup stops there, because a default status file would block the user's real one from moving in.

## Sections

| Section | Created | Fixed | was ok |
|---------|---------|-------|--------|
| `docs root` | mkdir `docs/` | — | exists |
| `rr directory` | mkdir `docs/rr/` | — | exists |
| `layout migrate` | — | move every older layout into the area layout; lists each move. **failed** lists each conflict (§ Migrate an older layout) | already migrated / nothing to migrate |
| `tasks directory` | mkdir `docs/rr/tasks/` (empty; `registry.yaml` minted on first prepare) | — | exists |
| `business directory` | mkdir `docs/rr/{track}/business/` | — | exists |
| `requirements directory` | mkdir `docs/rr/{track}/requirements/` | — | exists |
| `root SoT load line` | — (never create missing CLAUDE/AGENTS) | append/restore line | already present (or no root SoT files) |
| `agent.plan.md` | write from template under `docs/rr/` | overwrite if version lag / body mismatch | matches template |
| `summary status.yaml` | mint `docs/rr/status.yaml` defaults | fill missing keys only | complete |
| `business status.yaml` | mint `business/_state/status.yaml` (ES/MRD/BRD, unfrozen) | fill missing keys, including `owner`; never bump track | complete + `mint_hash` |
| `requirements status.yaml` | mint `requirements/_state/status.yaml` (PRD only, unfrozen) | fill missing keys, including `owner`; never bump track | complete + `mint_hash` |
| `cascade format` | — | `--rewrite` per area dir (list-meta, `{stem}.yaml`, **`>` → plain leaf body**); **fail** if `STALE_FORMAT` blockquote remains, or if a doc has content the canonical form has no place for (`REWRITE_SKIPPED`: that file is left unchanged) | already canonical **or no docs** |
| `cascade versioning` | insert `track`/`doc_rev`/`pins`/`created` | drop `version`/`traces_from`; align with area status; keep every other key | already canonical **or no docs** |

Stub `version: 1` / `traces_from` is discarded, not treated as `doc_rev: 1`. Missing area status → mint `track: "0.1"`, `product`/`docs: "0.1.0?"`, area stems `rev: "?"`. Integer revs only if that area `status.yaml` already has them. Do not re-freeze.

Summary `status.yaml` / area `status.yaml` / `agent.plan.md` alone do **not** count as in-progress discover — later `--discover` still routes `from-0` until a cascade `{stem}.md` exists ([input-resolution.md](../../skills/rr-discovery/refs/input-resolution.md)).

Default skill `output_dir`: `rr-discovery` → `docs/rr/{track}/business/`; `rr-requirements` → `docs/rr/{track}/requirements/`. Next track → `docs/rr/{next}/{area}/`.

## Migrate an older layout

**An older layout is present when any of these exist:** `docs/rr/{track}/discovery/` or `docs/rr/{track}/plan/`; `docs/rr/rrr-status.yaml`; `future.md`, `tech.md` or `later.md` directly in `docs/rr/` or `docs/`; `docs/discovery/`, `docs/plan/`; `docs/rrr-status.yaml`; `docs/agent.plan.md`; `docs/plans/` or `docs/planning/`, or a `{track}/` in them, holding a file only rrraw writes: a cascade `{stem}.md` or `{stem}.yaml`, its notes or challenge report, a state file (`status.yaml`, `session-state.json`, `items.json`, ledger, `raw-history/`, `_state/`), `business-case.yaml`, `execute-slice.yaml` or `rrr-status.yaml`. Many projects keep unrelated plans there: without such a file it is not an rrraw layout and nothing in it moves. When in doubt, run the dry run below: `0 move(s), 0 conflict(s)` means there is no older layout. The scripts still read those paths, but every new write goes to the new layout. A skill that writes first splits the project over two layouts, so migrate before the first write.

```bash
sh scripts/validate_planning.sh --migrate-layout --dry-run --repo-root <PROJECT_ROOT>   # list moves, write nothing
sh scripts/validate_planning.sh --migrate-layout --repo-root <PROJECT_ROOT>             # migrate only, mint nothing
```

Procedure:

1. Run the dry run and show the user the `would move`, `conflict` and `left` lines. Everything inside `discovery/` and `plan/` moves. From `docs/plans/` and `docs/planning/`, which other tools also use, only files with an rrraw name move, and common names (`architecture.md`, `deltas/`, `later.md` and the like) only while one of the files above is there too. `left` lines name the rest, which stay where they are, and an old `agent.plan.md` when `docs/rr/` already has the generated one. **Done-when:** the user has seen the list.
2. Ask to migrate (`AskQuestion`; text mode: ask in chat). If the user declines or cannot answer, do not migrate and do not write planning files: report the pending migration and stop. **Done-when:** confirmed or stopped.
3. Run `--migrate-layout` (or `--setup`, which includes it). **Done-when:** exit 0, or conflicts reported.
4. On conflicts, report each `source → destination: reason` line and let the user decide. In `docs/plans/` and `docs/planning/`, settle common names such as `architecture.md` first: once the last file only rrraw writes is gone, they count as another tool's. Re-run after each fix. **Done-when:** a run prints `already migrated`.

| Output | Meaning | Exit |
|--------|---------|------|
| `ok  already migrated` / `ok  nothing to migrate` | No older layout left / no planning layout at all | 0 |
| `fixed  moved …` | Each move, `source → destination` | 0 |
| `failed  …` | At least one conflict or a write error. Files without a conflict did move | 1 |
| `ok  dry run: N move(s), 0 conflict(s), nothing written` | Plan only; `failed` and exit 1 when the plan has conflicts | 0 |

**Safety contract:** a move never overwrites and never deletes a file. A conflict leaves the source untouched. Symlinks are not followed. `docs/rr/tasks/` is not touched. Re-running is safe at any time, also after an interrupted run.

| Conflict reason | What the user does |
|-----------------|--------------------|
| destination exists; more than one source maps to this destination; the same doc exists here under another name or format | Compare the files. Keep one and remove or rename the other |
| source is a symlink; a destination directory is a symlink | Replace the link with the real files, or move them by hand |
| `slice_id` missing, unsafe or already used; not valid YAML; `track` field does not match its directory | Fix `slice_id` or `track` in that `execute-slice.yaml` |
| track is unclear | Write the current track to `docs/rr/status.yaml`, for example `track: "0.1"`. When a `rrr-status.yaml` still waits in the list, write it there instead |
| waits for the other conflicts in its directory | Settle those first, then re-run |
| cannot tell which area owns this file | Move it by hand to `business/_state/` or `requirements/_state/` of its track |

Never resolve a conflict for the user by deleting, overwriting or merging a file. `--setup` does not mint a status file where a conflict waits for the same path. While the track is unclear it creates no area directories and writes no summary, because a guess would decide the next run.

The migration also repoints `metadata.output_dir` and note `sidecar` paths inside a moved `session-state.json`. It changes no other content. An old-format doc keeps its format: `--rewrite` on the new directory converts it (`--setup` does that for the current track). Relative links in user docs that pointed at an old directory need a manual fix.

## Plugin-runtime validate (required)

Hand-edits of `track` / frozen `rev` / pins / `mint_hash` must **FAIL when the plugin validates** (`HAND_BUMP`, `STALE_PIN`, `PARENT_UNFROZEN`, `REV_WHILE_OPEN`, maturity codes) — during skill steps that run `validate_planning.sh` (rewrite, compose gates, explicit validate). See [baselines.md](baselines.md) validator matrix.

**Anti-trigger (hosts):** Do **not** install `.github/workflows/rrr-validate-planning.yml` (or equivalents) into consumer/host repos. Do **not** set host `RRR_PLUGIN_ROOT` / `RRR_VALIDATE_SH` for product CI. Do **not** vendor `plugins/rrraw` into the host so Actions can find the script. Validation is a **plugin exclusive** responsibility; the host stores planning results only. Format mistakes are the plugin’s problem to catch when it runs — not the host’s CI.

Optional agent/local preflight from the **plugin package** (same codes):

```bash
sh scripts/validate_planning.sh docs/rr/0.1/business
sh scripts/validate_planning.sh docs/rr/0.1/requirements
```

## Done-when

All sections reported. No cascade files invented. Existing root SoT files carry the load line. Summary + both area statuses are complete. No older layout remains, or its conflicts are reported. Project `docs/rr/agent.plan.md` matches the template. **No** host PR/Actions validate workflow required or installed. Stop. Do not posture. Do not start discover or Plan compose.
