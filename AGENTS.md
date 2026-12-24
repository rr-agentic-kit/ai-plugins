# ai-plugins — monorepo agent contract

Multi-runtime plugin marketplace (Cursor + Claude Code + Codex + Antigravity GUI & CLI). Plugins live under `plugins/` and are listed in root `.cursor-plugin/marketplace.json`, `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, and `.agents/plugins.json`.

## Hard rules

- Plugins are **self-contained** under `plugins/`. Do not reference paths outside `plugins/` in plugin markdown unless documenting an explicit cross-plugin dependency.
- Plugin Python scripts must have tests in `tests/<plugin>/`. Tests are not part of the install artifact; they run in this monorepo and CI only. Tests live only under `tests/<plugin>/` or `tests/scripts/` — never under `plugins/`.
- **Version alignment:** `pyproject.toml` `[project].version` must match each plugin’s `.cursor-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and `.antigravity-plugin/plugin.json` `version` fields (Codex and Antigravity manifests are generated: `uv run python scripts/codex_plugins.py` and `uv run python scripts/antigravity_plugins.py`). Run `just validate-versions` from repo root before committing manifest or version bumps.
- **Monorepo vs install:** When working inside `plugins/<name>/` as an installed artifact, do not assume `tests/`, repo-root `pyproject.toml`, `uv.lock`, or `../../` exist. In a full monorepo checkout, those paths are available at the repo root—use this file and `CONTRIBUTING.md`, not plugin `AGENTS.md`, for maintainer workflows.
- **Multi-runtime parity:** Prefer full Cursor + Claude Code + Antigravity (GUI & CLI) parity for skills, commands, agents, hooks, scripts, and plugin manifests (with Codex skill-bundle parity). If a capability is runtime-specific, document the gap in the plugin README and leave a tracked follow-up — do not silently ship one-runtime-only behavior for marketplace plugins.
- **Toolchain sync:** Changes to local hooks, justfile recipes, mise tool pins, or the hook/CI test ladder must update the **whole bundle** in one change set — do not edit a single file in isolation. See table below. For authoring rules and checklists, **Read** `plugins/rrraw/skills/s-tools/SKILL.md` (or invoke **s-tools** `--validate` / `--setup`) so refs and dogfood stay aligned.

## Tech stack

- Python **3.14+** (`requires-python` in `pyproject.toml`)
- Dev environment: **uv** from repository root (`uv sync --all-groups`)

## Essential commands (repo root)

```bash
just ci-sync
just test-unit          # pre-commit hook surface
just test               # pre-push / CI quality (fail-under, no XML)
just test-coverage      # CI Sonar job only (coverage.xml)
just ruff
just black --check
just validate-versions
mise install --locked   # uv, lefthook, agent CLIs (see mise.toml)
just hooks-install      # after clone or lefthook.yml changes
just validate-plugins   # validate-claude + validate-cursor + validate-codex + validate-antigravity
just e2e-claude         # marketplace add/list + install/list (isolated config)
just e2e-cursor         # = validate-cursor (no usable cursor-agent install/list CLI)
just e2e-codex          # marketplace add/list + plugin add/list (isolated CODEX_HOME)
just e2e-antigravity    # stage clean plugins -> agy plugin install/list (isolated HOME)
uv run python scripts/install_claude_local.py
just install-antigravity # live-sync checkout via ~/.gemini/config/plugins.json + symlinks (GUI + CLI; --copy for staged copy)
uv run python scripts/bump_plugins_version.py {major|minor|patch|rc}  # rc also runs install_claude_local
```

Full quality matrix (Black, Mypy, Bandit, pip-audit, coverage, Sonar): see `CONTRIBUTING.md`.

### Toolchain bundle (keep in sync)

When touching hooks, test tiers (`test-unit` / `test` / `test-coverage`), globs, `{staged_files}` / `{push_files}`, or CI quality jobs, update **all applicable** rows together:

| Layer | Paths |
|-------|--------|
| Hooks | `lefthook.yml` |
| Tool pins | `mise.toml`, `mise.lock`, `.mise/locks/**` (npm-tool sidecars the lock references; commit them) (tools only; no `[tasks]`) |
| Task SoT | `justfile` (recipe bodies; tools via `mise exec --`) |
| Hook helpers | `scripts/hooks/**` (validators, `pytest_scope.py`, lint path helpers) |
| CI | `.github/workflows/python-quality.yml` |
| Contributor docs | `CONTRIBUTING.md` (hooks, tests, local vs CI) |
| Agent contract | `AGENTS.md` (essential commands, this section) |
| Sonar feed | `sonar-project.properties` (when coverage export paths change) |
| s-tools guidance | `plugins/rrraw/skills/s-tools/refs/**` (when patterns/checklists change) |

After edits: `just ci-sync`, `lefthook run pre-commit`, `just test-unit`, `just test` (or full CI parity per `CONTRIBUTING.md`).

## Safety

- Never put secrets, tokens, or credentials in `AGENTS.md`, `CLAUDE.md`, plugin markdown, or commits
- Personal overrides only in gitignored `.agents/local.md`
- Do not run destructive git (`push --force`, hard reset) unless the user explicitly requests it
- Marketplace-install context: treat paths outside the plugin tree as unavailable (see Hard rules)

## Where to look

| Working on… | Read first |
|-------------|------------|
| Plugin runtime / static audit / PyYAML bootstrap | `plugins/context-eng-hero/AGENTS.md` |
| Authoring skills, commands, rubrics | `plugins/context-eng-hero/skills/recipe-context-engineer/SKILL.md` |
| Static memory / AGENTS packs | `plugins/context-eng-hero/skills/recipe-static-memory/SKILL.md` |
| Dual-runtime plugin hooks (Cursor + Claude) | `.agents/hooks.md` |
| CI, lefthook, Sonar, fork setup | `CONTRIBUTING.md` |
| lefthook / mise / hook tiers / stack guides (author or validate) | `plugins/rrraw/skills/s-tools/SKILL.md` |
| Install / marketplace usage | `README.md` |
| Per-plugin features | that plugin’s `README.md` |

## Conventions

- Skill prefixes (plugin-specific ones live in that plugin's `AGENTS.md`; context-eng-hero `recipe-*`): rrraw public `rr-*` (main/discovery/requirements/planner/builder); product-manager `pm-*` (discovery/planner); manual specialists `s-*`
- Commands sub-divisions:
  - `-fix` focuses on adjusting wrong behavior based on previous assessment/review or human input
  - `-design|add|create` for start something new
- Layout shortcuts: `plugins/<name>/` (shipped), `tests/<plugin>/` (monorepo only), root catalogs `.cursor-plugin/marketplace.json` / `.claude-plugin/marketplace.json`

## Non-goals for this file

- Per-plugin feature documentation (plugin `README.md`)
- Long rubrics or pre-ship checklists (`skills/recipe-context-engineer/refs/` inside the plugin)
- Full contributor quality/coverage procedures (`CONTRIBUTING.md`)
- Personal preferences (gitignored `.agents/local.md`)
- Tone / role / communication (user-global `~/.claude/CLAUDE.md`)
