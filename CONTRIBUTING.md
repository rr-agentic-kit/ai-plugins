# Contributing to ai-plugins

Development tooling applies to the **monorepo checkout** only. Installed plugins (`plugins/<name>/`) do not include `tests/`, root `pyproject.toml`, or CI configs.

## Prerequisites

- [uv](https://docs.astral.sh/uv/)
- **Python 3.14**
- [just](https://github.com/casey/just) (e.g. `brew install just`) — `ruff` / `black` path SoT in [`justfile`](justfile)
- [lefthook](https://lefthook.dev/) — pinned in `mise.toml` (with `uv`, agent CLIs)
- `actionlint` and `just` are pinned in `mise.toml` (installed by `mise install --locked`); actionlint runs when staging `.github/workflows/*`
- [mise](https://mise.jdx.dev/) — pins tools only (`uv`, `just`, `actionlint`, `lefthook`, agent CLIs in `mise.toml` / `mise.lock`); **task bodies live in the `justfile`** and call tools via `mise exec --`; hooks/CI call `just …`

## Setup

From the repository root:

```bash
mise install --locked   # bootstraps just, uv, lefthook, actionlint
just ci-sync
just hooks-install
```

**Hook time budgets:** **pre-commit ≤ 30s** wall clock (parallel jobs), except `test-unit`, which may take up to 1m because the full unit suite runs close to 30s; **pre-push ≤ 3m**. Exceeding that means shrink `test:unit`, tighten globs, or document a worthwhile-wait exception in [`lefthook.yml`](lefthook.yml) (see s-tools lefthook ref).

**pre-commit:** whitespace; YAML/JSON/actionlint on **`{staged_files}`**; **`just ruff --fix`** + **`just black`** (write, not `--check`) on staged Python with **`stage_fixed: true`** so fixes are re-staged automatically; `just test-unit {staged_files}` when product/test Python or `pyproject.toml` / `uv.lock` is in the commit (**doc-only** skips the suite). **pre-push:** verify-only Ruff/Black (`--check`) on **`{push_files}`**; full `just test` when the push includes product/test Python (doc-only push skips it).

Hooks do **not** bump versions — manual or [release-control](.github/workflows/release-control.yml). Skip with `LEFTHOOK=0`, `git commit --no-verify`, or `LEFTHOOK=0 git push --no-verify`.

Baselines (optional):

```bash
lefthook run pre-commit --all-files
lefthook run pre-push --all-files
```

## Quality checks (local)

Same entrypoints as [`.github/workflows/python-quality.yml`](.github/workflows/python-quality.yml) (recipes in the [`justfile`](justfile)):

```bash
just ruff
just black --check
just mypy
just bandit
just pip-audit
```

Format/fix locally:

```bash
just ruff --fix
just black
```

## Tests

| Target | Command | When |
|--------|---------|------|
| Smoke (pre-commit) | `just test-unit` | Fast; parallel; no coverage |
| Full + threshold (pre-push / CI quality) | `just test` | `--cov-fail-under=80`; no XML export |
| Sonar export (CI sonarcloud only) | `just test-coverage` | Writes `coverage.xml` at repo root |

Ad-hoc / plugin-scoped (dev only — not hook surface):

```bash
uv run pytest tests/context-eng-hero/ -v
uv run pytest tests/rrraw/ -v
uv run pytest tests/humanizer/ -v
```

Measured set is `[tool.coverage.run]` in `pyproject.toml` — plugin scripts, skill scripts, and repo `scripts/`. `patch = ["subprocess"]` is required so CLI unit tests that spawn `python script.py` still contribute hits.

SonarCloud analyzes `plugins/*/scripts` + repo `scripts/` only; skill-script hits still land in `coverage.xml` for CI, but stay outside `sonar.sources` until their new-code coverage can clear the 80% gate.

## CI

[`.github/workflows/python-quality.yml`](.github/workflows/python-quality.yml): **quality** job mirrors pre-push (`just test` with threshold, not XML). **sonarcloud** job alone runs `just test-coverage` then Sonar upload.

| Step | Local hook | Local manual | CI-only |
|------|------------|--------------|---------|
| Ruff / Black | pre-commit fix+re-stage; pre-push `--check` | `just …` | quality job (`--check`) |
| mypy / bandit / pip-audit | pre-push | `just …` | quality job |
| `just test` | pre-push | `just test` | quality job |
| `just test-coverage` + Sonar scan | — | `just test-coverage` | sonarcloud job |
| Sonar GitHub App upload | — | — | needs `SONAR_TOKEN` |

### SonarCloud (one-time setup)

1. Import this repository at [sonarcloud.io](https://sonarcloud.io) (GitHub App).
2. Set `sonar.organization` and `sonar.projectKey` in [`sonar-project.properties`](sonar-project.properties) to match the SonarCloud project.
3. Add repository secret **`SONAR_TOKEN`** (SonarCloud → My Account → Security).
4. Disable **Automatic Analysis** if you only want CI-driven scans (recommended for this layout).

Until `SONAR_TOKEN` and placeholders are configured, the `sonarcloud` job will fail; other quality jobs still run.

The `sonarcloud` job is skipped on Dependabot PRs, which cannot read `SONAR_TOKEN`; it runs on every push to `master`.

## Running the static audit script (dev convenience)

From a monorepo checkout, after `uv sync`:

```bash
cd plugins/context-eng-hero
uv run --project ../.. python scripts/audit_static.py . skills/recipe-context-engineer/SKILL.md
```

End users and agents inside the **installed plugin** use plugin-only bootstrap — see `plugins/context-eng-hero/AGENTS.md` **Python runtime**.

## Version alignment

`pyproject.toml` `[project].version` and each plugin’s `.cursor-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and `.antigravity-plugin/plugin.json` `version` fields must match. CI and pre-push run:

```bash
just validate-versions
```

Lockstep bump (lifts every plugin to the PEP 440 max, then increments):

```bash
uv run python scripts/bump_plugins_version.py {major|minor|patch|rc}
```

`rc` starts or ticks a local prerelease (`0.0.4` → `0.0.4-rc-1`, `0.0.2-beta-4` → `0.0.2-beta-5`) so Claude Code / Cursor cache a new version, then runs `install_claude_local`. Use it when you want a fresh local plugin install; release branches use [release-control](.github/workflows/release-control.yml). `stable` graduates a prerelease (`0.0.2-beta-4` → `0.0.2`); `patch` does not (`0.0.2-beta-4` → `0.0.3`). Re-run the validator after a manual bump.

## Releasing

`master` rejects direct pushes, including the bot's, so [release-control](.github/workflows/release-control.yml) bumps versions on the release or hotfix branch **before** the merge. Merging into `master` only publishes.

| Step | Release train | Hotfix |
|------|---------------|--------|
| Start | `release/X.Y` opens automatically after a stable release, or `just release seed X.Y`; the bot sets `X.Y.0-rc-1` | Push `hotfix/X.Y.Z` from `master`; the bot sets `X.Y.Z` on it (pull before you push again) |
| Iterate | Each PR merged into `release/X.Y` ticks the RC and publishes a prerelease | Commit on the branch |
| Finalize | `just release promote release/X.Y` sets the stable version on the branch | Nothing; `just release hotfix hotfix/X.Y.Z` re-runs the bump |
| Ship | Merge the PR into `master` | Merge the PR into `master` |

- The `quality` check fails a `release/*` or `hotfix/*` PR into `master` until its version matches the branch name.
- Merging another PR into the train after `promote` returns it to the next RC; run `promote` again.
- Every push to `master` publishes the version in `pyproject.toml` if it is stable and has no `v<version>` tag, then opens the next minor train unless a newer one is open. If publishing fails, re-run the failed jobs.
- `RELEASE_BOT_TOKEN` must be set: pushes made with the default `GITHUB_TOKEN` do not trigger the checks and follow-up workflows.

## Plugin validation

From repo root (`just validate-plugins`):

- `claude plugin validate` on the repo root and each `plugins/*/` (via mise)
- `scripts/validate_cursor_plugins.py` — Cursor has no CLI `plugin validate`; this mirrors [cursor/plugins `validate-plugins.mjs`](https://github.com/cursor/plugins/blob/main/scripts/validate-plugins.mjs) (JSON Schema + name/source/version parity + `refs/**/skill.md` case-fold guard)

- `scripts/codex_plugins.py --check` — Codex manifests (`.agents/plugins/marketplace.json`, `plugins/*/.codex-plugin/plugin.json`) are generated from the Claude manifests; run `uv run python scripts/codex_plugins.py` to regenerate after manifest edits
- `scripts/antigravity_plugins.py --check --validate-cli` — Antigravity manifests (`.agents/plugins.json`, `plugins/*/.antigravity-plugin/plugin.json`) are generated from Claude + Cursor manifests and validated with `agy plugin validate --json` (rejecting all errors and any warning outside known multi-tool files); run `uv run python scripts/antigravity_plugins.py` to regenerate after manifest edits

```bash
mise install
just validate-plugins   # = validate-claude + validate-cursor + validate-codex + validate-antigravity
```

### Per-runtime marketplace e2e

Register marketplace / stage plugins → install every catalog plugin → list, in a throwaway config dir (`scripts/e2e_marketplace.py`). Not part of `just test`; CI runs them in the `e2e` matrix job.

| Target | What it does |
|--------|--------------|
| `just e2e-claude` | `claude plugin marketplace add/list`, `plugin install/list --json` |
| `just e2e-codex` | `codex plugin marketplace add/list`, `plugin add/list --json` |
| `just e2e-antigravity` | Stages clean plugin trees (no `.venv`), runs `agy plugin install` and `agy plugin list --json` in an isolated `HOME` (verifies enabled state, skills, and hooks) |
| `just e2e-cursor` | Alias of `validate-cursor` (manifest validation). `cursor-agent` has no plugin install/list CLI and its marketplace commands need `CURSOR_API_KEY`, so no register/install flow is run |

`just e2e` runs all four. Cursor install/list gap is tracked here until the CLI adds it.

## Fork notes

Edit `owner` / `author` placeholders in marketplace and plugin manifests when you fork. Add a `repository` URL to plugin manifests once the remote is known.

Fork PRs do not require maintainer **review** approval to merge upstream — quality gates are CI status checks (`quality`, `sonarcloud`) plus CodeQL/code-quality rules on `master`. External contributors **do** need maintainer approval to **run** GitHub Actions on fork PRs (repo setting: all external contributors).
