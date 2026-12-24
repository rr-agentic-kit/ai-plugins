# lefthook (`lefthook.yml`)

**When to load:** **effective `tools`** includes `lefthook`.

**Cross-read:** Hook tiers, two-target testing, and stack-specific quiet flags → [testing-ci.md](testing-ci.md) (load when `--lefthook`, `--mise`, or `--sonar` during setup/validate). Stack detection → [stacks/detection.md](stacks/detection.md).

**Target file:** Repository root `lefthook.yml`. Install hook binaries with `lefthook install` (document in setup report if missing).

## Execution ladder (mandatory)

Every `run:` line must reach **mise** (env + task body) before any package-manager CLI (`uv`, `npm`, `mvn`, `gradle`, …). **No bare `uv run` / `npm test` / `./gradlew` / inline one-offs in hook YAML** (`lh-no-direct-pm`). JVM tasks use `mise exec -- gradle` / `mise exec -- mvn` inside `[tasks]`, not wrapper scripts.

Three equivalent shapes:

| Shape | Hook / CI `run:` | Body |
|-------|------------------|------|
| **(a)** | `mise run <task>` | Task calls PM CLI |
| **(b)** preferred | `just <recipe>` | Recipe → `mise run <task>` |
| **(c)** | `scripts/**/*.sh` → `mise run <task>` | When `{staged_files}` staging belongs in shell |

Team default when a `justfile` exists: **(b)**. Validate **PASS** for (a) or (b) if no direct PM CLI appears in `lefthook.yml`.

## Hook tiering

| Tier | Purpose | Typical jobs | Avoid |
|------|---------|--------------|-------|
| **pre-commit** | Fast, staged-path-gated | whitespace; format/lint; YAML/JSON; **`just test-unit`** (smoke, parallel, no coverage export) | mypy, security audits, full suite, `test:coverage`, exported `coverage.xml` |
| **pre-push** | Heavier CI parity | validate-plugins, versions, mypy, bandit, pip-audit, **`just test`** (min coverage threshold when supported, no XML) | `test:coverage` unless the team deliberately exports on every push (discouraged) |

## Wall-clock budgets

Default targets (parallel jobs: wall clock ≈ **slowest** job, not sum):

| Hook | Target | Per-job `timeout` (guardrail) |
|------|--------|--------------------------------|
| **pre-commit** | **≤ 30s** end-to-end | `30s` (tune slowest job — usually `test:unit`) |
| **pre-push** | **≤ 3m** end-to-end | `3m` |

**Exceptions** — only when the check has clear value worth the wait: name it in `lefthook.yml` header or CONTRIBUTING (`hook-budget-exception: <job> — <why>`), set a higher **per-job** `timeout`, and keep **`glob`** tight so the slow job does not run on every push. Do not inflate the whole tier for one step.

If pre-commit drifts over 30s: shrink `test:unit` scope, drop coverage work from commit tier, or move checks to pre-push/CI. If pre-push drifts over 3m: parallelize, glob-gate, or mark CI-only.

Optional e2e only when locally runnable and within push budget; else **CI-only**.

## File-scoped validation (`{staged_files}` / `{push_files}`)

Keep hook work proportional to what the developer is about to commit or push.

| Hook | Lefthook template | Use |
|------|-------------------|-----|
| **pre-commit** | `{staged_files}` | Linters, format `--check`, YAML/JSON, actionlint — pass paths into `just …` / `mise run` so only staged paths are read |
| **pre-push** | `{push_files}` | **Sibling** jobs to pre-commit (same tools, unpushed commit range) before full suite checks |

Pair every path-aware `run:` with a matching **`glob`** so the job **skips** when no paths remain after filtering ([lefthook `glob` docs](https://lefthook.dev/configuration/glob/)). Without a file template in `run`, lefthook still applies `glob` against `{staged_files}` or `{push_files}` implicitly for skip — prefer explicit templates.

**Path-list friendly:** Ruff, Black, ESLint, Yamllint, `check-yaml`/`check-json` scripts, actionlint, Bandit on explicit `.py` files.

**Glob-gated full run (document why):** pre-push `test` (full suite + threshold once glob fires), mypy (project inference), `pip-audit`, repo-wide `validate-*` when cheap enough.

**Glob-skipped on doc-only:** unit/integration pytest/npm suites — use product+test paths in `glob`, not `**/*.md`.

Pattern:

```yaml
pre-commit:
  jobs:
    - name: ruff
      glob: "**/*.py"
      run: just ruff {staged_files}

pre-push:
  jobs:
    - name: ruff
      glob: "**/*.py"
      run: just ruff {push_files}
```

Mise tasks (or `just` recipes in `just` mode) should accept path args when non-empty and fall back to the CI path set when hooks/CI call with no files (`just ruff` in workflow). Forward flags (`"$@"`) in both branches — see [mise.md](mise.md) invariant 5.

**just façade:** recipes take `*args` and call `mise run <task> -- {{args}}` (the `--` keeps flags like `--check` from being parsed by mise). Full hop table: [mise.md](mise.md) § Argument survival.

## Glob-first consequences

**Principle:** each job’s `glob` is the narrowest set that still catches real regressions. Doc-only, skill-markdown-only, or README-only changes should **not** match Python lint/test globs — those jobs **skip** without running.

| Change shape | Typical glob | Jobs that run |
|--------------|--------------|---------------|
| `**/*.md`, `**/SKILL.md` only | (no Python/test glob) | whitespace; maybe `validate-plugins` if under `plugins/**` on push |
| Product/test `.py`, `pyproject.toml`, lockfile | `tests/**`, `*/scripts/**`, `scripts/**`, config | lint + **test tiers** |
| Workflows / YAML | `*.{yml,yaml}` | check-yaml, actionlint |

**Unit tests (pre-commit):** glob limits *whether* `test:unit` runs; pass `{staged_files}` into the task so **test-only** commits run **only touched test modules**, while product or config touches run the full fast unit slice (`tests/`, parallel). Implementation may be stack-specific (`pytest_scope.py`, Vitest file args, etc.).

**Pre-push / integration-weight `test`:** same **glob** as unit (product + test Python + deps config) so **doc-only pushes skip the suite**; when the job runs, prefer **full** unit+threshold (coverage gates need whole-tree measure). Keep **`test:e2e`** on its own glob (or CI-only).

**Do not** use repo-wide `**/*.py` or `**/*` test triggers when narrower trees exist.

## Invariants / best practices

1. **Per-job `timeout`** — every job under `pre-commit` / `pre-push`.
2. **`output:`** — default quiet: `meta`, `summary`, `failure`. A failing job still prints its full output, and `summary` lists every job that ran. Add `execution_out`, `execution_info`, `success` or `skips` only while debugging, including for jobs that **fix** files (`stage_fixed`): review those with `git show` after the commit.
3. **`parallel: true`** for independent jobs; `piped` / `group` only when ordering is required.
4. **Do not combine `follow` + `parallel`** — hang-prone per lefthook docs.
5. **`glob` + file templates** — `{staged_files}` on pre-commit, `{push_files}` on pre-push for path-scoped tools; skip when filter is empty; `glob_matcher: doublestar` when `**` must match zero depth.
6. **Prefer `jobs:`** (modern) over legacy top-level `commands:`.
7. **Execution ladder** — see above; `lh-mise-sot`, `lh-just-delegates`, `lh-no-direct-pm`.
8. **Formatters** — pre-commit: **write/fix** on `{staged_files}` + **`stage_fixed: true`** (lefthook re-`git add`s touched paths). Pre-push / CI: `--check` only (`just black --check`, `just ruff` without `--fix`). Fix jobs do not need `execution_out`. Config triggers in the same glob (`pyproject.toml`) are fine — the Black task must drop non-`.py` paths (see [mise.md](mise.md) path-arg filters).
9. **Py-only gating** — globs so doc-only edits do not run the Python suite.
10. **Version bumps** — not a pre-commit concern.

## Annotated example

Modeled on the ai-plugins monorepo after mise-first dogfood: **`just …` in `run:`**; mise owns task bodies; staged validators via hook script **(c)** or `just check-staged-*`.

```yaml
# Install: lefthook install
# Budget: pre-commit ≤30s wall; pre-push ≤3m wall (see s-tools lefthook ref).
glob_matcher: doublestar

output:
  - meta
  - summary
  - failure

pre-commit:
  parallel: true
  jobs:
    - name: whitespace
      timeout: 30s
      run: git --no-pager diff --cached --check

    - name: check-yaml
      timeout: 30s
      glob: "*.{yml,yaml}"
      run: just check-yaml {staged_files}

    - name: ruff-fix
      timeout: 30s
      glob:
        - "tests/**/*.py"
        - "src/**"
        - "pyproject.toml"
      run: just ruff --fix {staged_files}
      stage_fixed: true

    - name: black
      timeout: 30s
      glob:
        - "tests/**/*.py"
        - "src/**"
        - "pyproject.toml"
      run: just black {staged_files}
      stage_fixed: true

    - name: test-unit
      timeout: 30s
      glob:
        - "tests/**/*"
        - "src/**"
        - "pyproject.toml"
      run: just test-unit {staged_files}

pre-push:
  parallel: true
  jobs:
    - name: check-yaml
      timeout: 3m
      glob: "*.{yml,yaml}"
      run: just check-yaml {push_files}

    - name: ruff
      timeout: 3m
      glob: "**/*.py"
      run: just ruff {push_files}

    - name: validate-plugins
      timeout: 3m
      run: just validate-plugins

    - name: mypy
      timeout: 3m
      glob:
        - "plugins/*/scripts/**/*.py"
        - "pyproject.toml"
      run: just mypy

    - name: bandit
      timeout: 3m
      glob: "plugins/*/scripts/**/*.py"
      run: just bandit {push_files}

    - name: test
      timeout: 3m
      glob:
        - "**/*.py"
        - "pyproject.toml"
      run: just test
```

**Callee note:** Recipes are defined in the repo `justfile` — in `mise` mode they delegate to `mise run`, in `just` mode they hold the bodies (see [mise.md](mise.md) § Task SoT mode). Lefthook never duplicates bodies.

## Anti-patterns

- **`lh-no-direct-pm`:** `run: uv run pytest …` or `run: npm test` in YAML
- Inline Python heredocs in YAML that CI never runs the same way
- Jobs with no `timeout`
- Full test + coverage XML on every commit
- pre-push missing while pre-commit runs mypy/security (tier inversion)
- `test:coverage` on hooks when a separate Sonar/CI export target exists
- pre-commit jobs or summed wall clock routinely **> 30s** without a documented exception
- pre-push wall clock routinely **> 3m** without `hook-budget-exception` + tight `glob`
- pre-commit linters run the full tree while `{staged_files}` is available
- pre-push missing `{push_files}` siblings for the same path-scoped jobs as pre-commit

## Validate checklist

| Id | Check |
|----|--------|
| lh-install | `lefthook.yml` exists; report mentions `lefthook install` if hooks not verified |
| lh-output | `output:` present; not noisy by default |
| lh-timeout | Every job has `timeout` |
| lh-parallel-safe | No `follow`+`parallel` combo |
| lh-glob | Expensive jobs declare `glob` (or documented always-run) |
| lh-doublestar | `glob_matcher: doublestar` when zero-depth `**` needed |
| lh-tier | pre-commit fast (no coverage export / heavy security); pre-push has heavier checks |
| lh-prepush-exists | pre-push section present when repo documents push-time quality |
| lh-mise-sot | `mise` mode: every `run` reaches `mise run` via `just`, script, or direct `mise run` |
| lh-just-sot | `just` mode: every `run` is `just <recipe>` or a `scripts/hooks/*` helper that a recipe also uses; no bare PM CLI |
| lh-just-delegates | `mise` mode, when `justfile` exists: `run:` prefers `just …` over bare `mise run` |
| lh-no-direct-pm | No `uv run` / `npm` / `mvn` / `./gradlew` / etc. in YAML `run:` lines |
| lh-min-cov | pre-push `test` enforces min coverage when stack supports in-process threshold |
| lh-no-cov-artifact-on-hook | Hooks use `test` / `test:unit`, not `test:coverage`, unless documented exception |
| lh-sot | Each `run` traces to committed `just` / `mise run` / `scripts/*` same as CI |
| lh-format | pre-commit write/fix + `stage_fixed`; pre-push/CI `--check` |
| lh-stage-fixed | Fix jobs use `stage_fixed: true` |
| lh-output-quiet | `output` is `meta`, `summary`, `failure`; other streams only while debugging |
| lh-ci-parity | Hook/just commands match CI where feasible |
| lh-ci-only-documented | Skipped local checks named in CONTRIBUTING or hook header (`ci-only: …`) |
| lh-commit-budget | pre-commit parallel wall clock ≤ **30s** on typical change (or exception documented) |
| lh-push-budget | pre-push parallel wall clock ≤ **3m** on typical change (or exception documented) |
| lh-staged-scope | pre-commit path checks use `{staged_files}` + `glob` where tools support it |
| lh-push-scope | pre-push has `{push_files}` siblings for the same path-scoped pre-commit jobs |
| lh-glob-tight | test/lint jobs omit doc paths; doc-only change skips Python suite (no `**/*.py` laziness) |
| lh-unit-scoped | pre-commit unit task accepts hook file list; test-only → targeted modules when stack supports |

## Setup defaults

When **action: setup** and file missing → start from **Annotated example**, then:

1. Align jobs with `.github/workflows/*` (read quality workflow).
2. Split pre-commit vs pre-push per **Hook tiering**.
3. Replace inline staged validators with `just check-staged-*` or `scripts/hooks/*` → mise.
4. Set timeouts; document CI-only gaps in CONTRIBUTING.
5. Remind `lefthook install` unless **dry_run**.

When file exists → surgical edits (tier split, remove direct PM CLIs, add pre-push) over full replace unless **effective `auto`** and user asked for refresh.