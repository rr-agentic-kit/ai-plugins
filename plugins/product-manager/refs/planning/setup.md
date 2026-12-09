# setup

**Owner:** `--setup` bootstrap/repair of the project `docs/pm/` framework (versioned discovery + plan phases). Host repos keep **planning artifacts only** — `--setup` does **not** wire anything into host pipelines. Mechanical `validate_planning` ownership stays with the **plugin** (skill steps invoke `scripts/validate_planning.sh`). Section names reused by resolve rewrite/sync.

**Load when:** `payload.action` is `setup`; resolve when rewrite or `--sync-agent-config` already runs (same section names). Phrases: [progress.md](progress.md).

`--setup` is primary-only. It never starts discover/compose. First compose remains the safety net if setup was skipped. Both `pm-discovery` and `pm-planner` invoke the **same** framework setup.

## Invoke

```bash
sh scripts/validate_planning.sh --setup --repo-root <PROJECT_ROOT>
# optional: --docs-root <dir>   # default {PROJECT_ROOT}/docs
```

**Plugin root:** Run that script from the **same package root as the loaded skill** (`SKILL.md` → plugin root → `scripts/`). Do not Glob an older plugin-cache sibling. Format disputes: Read `refs/planning/doc-standards/item-schema.md` §Canonical item surface from that same root (batch with the script invoke) — never invent format law from memory or an older cache.

Do **not** pass a plans-dir positional. Create dirs if missing. Do **not** invent cascade docs or empty `future.md`. Do **not** create missing root SoT files.

Script stdout: one machine line per section (`section\tcreated|fixed|ok|failed\tmessage`). Map to [progress.md](progress.md). Fail a section → that section `failed`; later sections still run; overall exit non-zero if any failed.

## Sections

| Section | Created | Fixed | was ok |
|---------|---------|-------|--------|
| `docs root` | mkdir `docs/` | — | exists |
| `pm directory` | mkdir `docs/pm/` | — | exists |
| `discovery directory` | mkdir `docs/pm/{track}/discovery/` | — | exists |
| `plan directory` | mkdir `docs/pm/{track}/plan/` | — | exists |
| `root SoT load line` | — (never create missing CLAUDE/AGENTS) | append/restore line | already present (or no root SoT files) |
| `agent.plan.md` | write from template under `docs/pm/` | overwrite if version lag / body mismatch | matches template |
| `pm-status.yaml` | mint summary defaults under `docs/pm/` | fill missing keys only | complete |
| `discovery status.yaml` | mint Discover-stem unfrozen shell | fill missing keys; never bump track | complete + `mint_hash` |
| `plan status.yaml` | mint PRD-only unfrozen shell | fill missing keys; never bump track | complete + `mint_hash` |
| `cascade format` | — | `--rewrite` per phase dir (list-meta, `{stem}.yaml`, **`>` → plain leaf body**); **fail** if `STALE_FORMAT` blockquote remains | already canonical **or no docs** |
| `cascade versioning` | insert `track`/`doc_rev`/`pins`/`created` | drop `version`/`traces_from`; align with phase status | already canonical **or no docs** |

Stub `version: 1` / `traces_from` is discarded, not treated as `doc_rev: 1`. Missing phase status → mint `track: "0.1"`, `docs: "0.1.0?"`, phase stems `rev: "?"`. Integer revs only if that phase `status.yaml` already has them. Do not re-freeze.

`pm-status.yaml` / phase `status.yaml` / `agent.plan.md` alone do **not** count as in-progress discover — later `--discover` still routes `from-0` until a cascade `{stem}.md` exists ([input-resolution.md](../../skills/pm-discovery/refs/input-resolution.md)).

Default skill `output_dir`: discovery → `docs/pm/{track}/discovery/`; planner → `docs/pm/{track}/plan/`. Next track → `docs/pm/{next}/{phase}/`.

## Plugin-runtime validate (required)

Hand-edits of `track` / frozen `rev` / pins / `mint_hash` must **FAIL when the plugin validates** (`HAND_BUMP`, `STALE_PIN`, `PARENT_UNFROZEN`, `REV_WHILE_OPEN`, maturity codes) — during skill steps that run `validate_planning.sh` (rewrite, compose gates, explicit validate). See [baselines.md](baselines.md) validator matrix.

**Anti-trigger (hosts):** Do **not** install planning-validation workflows or env wiring into consumer/host repos, and do **not** copy this plugin into the host so a pipeline can find the script. Validation is a **plugin exclusive** responsibility; the host stores planning results only. Format mistakes are the plugin’s problem to catch when it runs.

Optional agent/local preflight from the **plugin package** (same codes):

```bash
sh scripts/validate_planning.sh docs/pm/0.1/discovery
sh scripts/validate_planning.sh docs/pm/0.1/plan
```

## Done-when

All sections reported. No cascade files invented. Existing root SoT files carry the load line. Summary + both phase statuses are complete. Project `docs/pm/agent.plan.md` matches the template. **No** host validate workflow required or installed. Stop. Do not posture. Do not start discover or Plan compose.
