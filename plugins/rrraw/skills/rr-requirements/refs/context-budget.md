# context-budget

**Owner:** Token budget for Plan standing/PRD/delta docs — detect (script + plugin hooks + skill gate) and optimize (`--optimize`). SoT for thresholds, inject contract, scoped load, and naming migrate hints.

**Load when:** End of `standing`; before research/challenge `Task`; resume when standing dirty; `--optimize`; ambient plugin hooks when installed.

**Does not:** Guess size by characters/`wc`. Does not inject file bodies. Does not auto-rewrite on hard. Does not own Discover stem budgets.

## Thresholds (tiktoken)

| Signal | Rule |
|--------|------|
| Soft | file ≥ **5_000** tokens → attention; offer `--optimize` |
| Hard | file ≥ **8_000** tokens → attention + skill may block full-load strategy |
| Encoding | `cl100k_base` via **tiktoken** (budget unit; not model-exact) |
| Measure | `scripts/context_budget.sh` only — skill/hook must not guess chars |

## Script

| Piece | Path |
|-------|------|
| CLI | `scripts/context_budget.sh` → `context_budget_script` |
| Modes | `--file <path>` (single); `--plan-dir <dir>` (every `.md` in the track's `requirements/` and `solution/` + linked; `<dir>` may be either area or the track); `--pack <path[#anchor]> …` (files and sections as one total; used by **rr-builder**, `skills/rr-builder/refs/context-pack.md`); `--hook --runtime cursor\|claude\|antigravity` (adapter) |
| Output | JSON `{files:[{path,tokens,tier: ok\|soft\|hard}]}` — **no bodies**. `--pack`: `{files:[{path,anchor,lines,tokens}],tokens,tier}`, the tier of the total |
| Exit | `0` measured, nothing `hard`; `1` measured, `hard` (skill gating); `2` not measured: a message on stderr, no JSON, no verdict about the size. Hook adapter always fail-open on infra |

Marketplace runners: monorepo `uv sync` installs `tiktoken`; plugin shell resolves CPython 3.14+ / `uv run --with tiktoken` when needed.

## Plugin hooks

Ambient detect when the **rrraw** plugin is installed in Cursor, Claude Code or Antigravity. Shared adapter, one manifest per runtime — see monorepo `.agents/hooks.md`. None is declared for Codex, and whether Codex loads `hooks/hooks.json` by itself is not tested: rely on § Skill detect there.

| Intent | Cursor | Claude | Antigravity |
|--------|--------|--------|-------------|
| Grow-on-write | `afterFileEdit` → `--file` | `PostToolUse` `Edit\|Write` → `--file` | None: its `PostToolUse` cannot add text |
| Entry scan | `beforeSubmitPrompt` if prompt mentions `rr-requirements` or `rr-planner` → `--plan-dir` | `UserPromptSubmit` same gate | `PreInvocation`, first model call of a turn only, same gate |
| Unused | `sessionStart` | `SessionStart` | `SessionStart` |

| Artifact | Role |
|----------|------|
| `hooks/hooks.json` | Claude discovery |
| `hooks/cursor.json` | Cursor (`plugin.json` `"hooks"`) |
| `hooks.json` in the plugin root | Antigravity |
| `hooks/context_budget_hook.sh --runtime cursor\|claude\|antigravity` | Thin launcher → `context_budget.sh --hook` |
| `scripts/context_budget_script/hook.py` | Filter path/prompt + emit inject JSON |

**Inject:** receipts only (path / tokens / tier / who can shorten it: `--optimize`, or the skill that owns the file). Cursor: `additional_context` / `agent_message`. Claude: `hookSpecificOutput.additionalContext`. Antigravity: `injectSteps` with a `systemMessage`. Silent when under budget or filter miss (Antigravity: `{}`). Fail-open if tiktoken/script missing.

Editing a plan doc is the grow-on-write signal (Cursor, Claude) — no `rr-requirements` string required. Entry scan requires `rr-requirements` or `rr-planner` in the prompt (case-insensitive): both skills load these docs.

## Skill detect (cascade)

After `standing` mint/humanize; before research/challenge `Task`; on resume when standing dirty:

1. Run `sh scripts/context_budget.sh --plan-dir {output_dir}` (or `--file` for one dirty path).
2. Structural smells under budget → link spine-test / challenge-method; no prose duplication here.
3. Soft → surface attention + Next Up `--optimize`; continue.
4. Hard → **do not** auto-rewrite; block full-load strategy; emit `CONTEXT_BUDGET_EXCEEDED`; Next Up `--optimize`. Scoped load only (below).
5. Files with `owner: s-ux` (`journeys.md`, `ux/*.md`) or `owner: rr-planner` (`solution-brief.md`) are measured but do not gate: a `hard` on them alone blocks nothing in this skill. Load only the part in scope.

Skill detect remains authoritative for Plan cascade gates even when hooks are absent.

## `--optimize` (manual side path)

**Flag:** `--optimize` → `payload.action: optimize`  
**NL:** “optimize plan docs”, “context budget”, “split architecture”, rename constitution migrate, etc.

**Scope:** all Plan documents of the track (`requirements/` and `solution/`) **plus** linked docs the script resolves. Not the files with `owner: s-ux` or `owner: rr-planner`: report their size only.

**Procedure (suggest → AskQuestion → apply):**

1. Run script → list soft/hard + structural smell pass.
2. For each problem file, propose **1–3 alternatives** (compress / merge duplicates / split to constitution index + on-demand shards / refile product mechanism → `deltas/` / rename architecture→constitution migrate / `adr-lite`→decision-lite wording).
3. AskQuestion — user picks alternative(s) or abort. **No silent path rewrite.**
4. Apply chosen edits → `compose-prose` humanize → dirty challenge attestation → re-run script.
5. Loop ≤2 then stop + manual triage.

## Progressive disclosure (post-optimize target)

```
docs/rr/{track}/
  requirements/
    prd.md                          # phase-scoped load
    prd/requirements.md             # optional: requirement leaves split out; validated as part of prd
  solution/
    constitution.md                 # ALWAYS-LOAD: brief + invariant INDEX
    constitution/invariants/        # ON-DEMAND: full decision-lite bodies (optional)
    architecture.md or adrs/        # TECH ADRs only (on-demand)
    deltas/<feature-id>.md          # product-delta / decision-lite (on-demand)
```

Pins: dual-read `architecture_rev` during transition; prefer `constitution_rev` once standards land.

## Scoped load contracts

| Phase | Load |
|-------|------|
| `interview` | constitution index + that feature’s delta when one exists (+ cited tech ADR only) |
| `research` | **no** “read all”; brief/sections in scope + constitution index + load-bearing deltas |
| `challenge` | one target; supporting = index + named contradiction candidates + this track's entries in `docs/rr/decisions.yaml` |
| `measure` | `business-case.yaml` metrics, PRD features and Measurement, `metrics.yaml`, this track's posture in `docs/rr/decisions.yaml` |
| `slice-freeze` | existing `delta_paths` + constitution/tech pins as needed |

Hard exceed → refuse corpus dump; use scoped load or `--optimize` first.

## Naming (standing model)

| Role | Path / id |
|------|-----------|
| Standing always-load law | `constitution.md` (brief + Bind/Prevent/Rule INDEX) |
| Tech ADRs only | `architecture.md` / `adrs/` — `ADR-n` |
| Product feature-delta | `deltas/<feature-id>.md` — decision-lite; `DEC-n` or feature-scoped revs — **not** `ADR-*` |
| Shared record shape | `refs/decision-lite.md` (was adr-lite) |

Standards: [doc-standards/constitution.md](doc-standards/constitution.md), [doc-standards/architecture.md](doc-standards/architecture.md), [decision-lite.md](decision-lite.md).

## Done-when

- Soft/hard detected via script (not char guess)
- Hooks inject receipts only when soft/hard; silent otherwise
- Hard blocks full-load; `--optimize` is suggest→AskQuestion→apply
- Scoped load respected for research/challenge/interview
