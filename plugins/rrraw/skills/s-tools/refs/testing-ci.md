# Testing, hooks, and CI parity

**When to load:** **effective `tools`** includes `--lefthook`, `--mise`, or `--sonar` during setup or validate (cross-cutting; not a CLI flag).

## Hook wall-clock budgets

| Hook | Target | Implication for tests |
|------|--------|------------------------|
| **pre-commit** | **≤ 30s** | `test:unit` only — smallest parallel slice; no coverage export |
| **pre-push** | **≤ 3m** | Full unit + thresholds; glob-gate expensive validators |

Exceeding budget: shrink tasks, add globs, or document a **worthwhile-wait** exception (see lefthook ref). CI has no 30s cap — hooks optimize for developer flow, not full parity on every commit.

**File scope:** pre-commit passes `{staged_files}` into linters/validators; pre-push uses `{push_files}` for sibling jobs. **Globs** exclude doc-only paths so unit/full test jobs skip; pre-commit unit may run only touched test files when product code did not change. Pre-push `test` runs full suite when the glob matches (not doc-only). See lefthook ref §Glob-first consequences.

## Two-target rule

| Target | Coverage | Artifacts | Used by |
|--------|----------|-----------|---------|
| **`test`** / **`test:unit`** | Optional in-process threshold | **No** `coverage.xml` / `lcov` / JaCoCo XML | pre-commit (`test:unit`), pre-push (`test`), CI quality job |
| **`test:coverage`** | Full measure for Sonar | **Exports** report files | CI `sonarcloud` job only (and manual `just test-coverage`) |

Never merge the two when Sonar or upload steps need files on disk.

### Stack → threshold vs export

| Stack | `test` (threshold, no export) | `test:coverage` (export) |
|-------|--------------------------------|---------------------------|
| **uv / pytest** | `--cov --cov-fail-under=N` (no `--cov-report=xml`) | `--cov --cov-report=xml` |
| **Vitest** | `coverage.thresholds` in config; run without file reporters | `coverage.reporter` includes `json`/`lcov` + write to `coverage/` |
| **Jest** | `coverageThreshold` in config | `coverageReporters` + `collectCoverage` writing lcov/xml |
| **Maven** (`mise exec -- mvn`) | Surefire + Jacoco check goal without `report` to CI path | `jacoco:report` / site phase to XML |
| **Gradle** (`mise exec -- gradle`) | `test` + Jacoco verify | `jacocoTestReport` XML |

If the stack cannot threshold without export, document exception in setup report and CONTRIBUTING.

## Min coverage on pre-push

When supported, pre-push runs **`just test`** (`mise` mode: → `mise run test`) with thresholds — not `test:coverage`.

- pytest: `--cov --cov-fail-under=N` without `--cov-report=xml`
- Vitest: enforce via `coverage.thresholds` in `vitest.config.*`
- Jest: `coverageThreshold`
- nyc/Istanbul: `check-coverage`

Keep **N ≤** Sonar new-code expectations so pre-push does not flake before CI.

## Coverage for Sonar

Only **`test:coverage`** (`mise run test:coverage` in `mise` mode; recipe `just test-coverage` in `just` mode) feeds `sonar.python.coverage.reportPaths` / `sonar.javascript.lcov.reportPaths`. Path must match properties file.

e2e coverage is usually **out of** Sonar unit scope — separate task/markers ([stacks/](stacks/)).

## Parallelism defaults

| Stack | Default |
|-------|---------|
| pytest | `pytest-xdist` `-n auto` on `test` / `test:unit` |
| Vitest / Jest | worker pools / `--maxWorkers` in CI |
| Go | `mise exec -- go test ./... -count=1` with `-parallel` |
| Cargo | `mise exec -- cargo test`; **nextest** via `mise exec -- cargo nextest run` when pinned |
| Maven | `mise exec -- mvn … -T 1C` where safe |
| Gradle | `mise exec -- gradle … --parallel` |

Keep e2e on its own task; do not fold into pre-commit `test:unit`.

## Unit vs e2e

- **`test:unit`** — markers excluding e2e/integration; pre-commit.
- **`test`** — full unit scope + threshold; pre-push / CI quality.
- **`test:e2e`** — pre-push only if locally runnable; else **CI-only** with `ci-only: e2e` in CONTRIBUTING.

## Parity matrix (validate / setup report)

For each CI job step, classify:

| Class | Meaning |
|-------|---------|
| **local hook** | Same command as CI via lefthook tier |
| **local manual** | `just …` documented in CONTRIBUTING |
| **CI-only** | Heavy, secrets, or infra — name reason |

Flag **avoidable drift** (different linter args, missing threshold on local `test` when CI has one). Do not punish intentional CI-only steps if documented.

## Validate ids (cross-tool)

| Id | Check |
|----|--------|
| tc-two-targets | `test` and `test:coverage` differ when XML/LCOV required |
| tc-hook-no-export | lefthook uses `test`/`test:unit`, not export task |
| tc-sonar-export | Sonar job uses export task only |
| tc-parity-doc | CI-only steps listed in CONTRIBUTING or hook header |