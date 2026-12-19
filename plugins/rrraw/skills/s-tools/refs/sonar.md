# Sonar (`sonar-project.properties`)

**When to load:** **effective `tools`** includes `sonar`.

**Cross-read:** Coverage export task (`test:coverage`), hook thresholds vs XML → [testing-ci.md](testing-ci.md). e2e usually excluded from unit Sonar scope — stack guides under [stacks/](stacks/).

**Target file:** Repository root `sonar-project.properties` (SonarCloud / SonarQube scanner).

**Boundary:** Fixing open issues, PR-scoped remediation loops → **s-ci** `--fix --sonar`. Coverage exclusion *taxonomy* for tests may cross-read **s-tester** patterns; this ref owns **properties file** scope only.

## Coverage export parity

- **Sonar feed SoT:** only **`test:coverage`** (locally `just test-coverage`; in `mise` mode that delegates to `mise run test:coverage`) generates files referenced in `sonar.python.coverage.reportPaths` (e.g. `coverage.xml`).
- **Hooks / pre-push:** use **`test`** with in-process thresholds (`--cov-fail-under`, Vitest `coverage.thresholds`, etc.) — **not** `test:coverage` (`so-no-hook-xml`).
- CI **quality** job may use `just test` (threshold); **sonarcloud** job alone runs `just test-coverage` then scan.

## Invariants / best practices

1. **`sonar.projectKey`** and **`sonar.organization`** (Cloud) must match the Sonar project — no invented keys.
2. **Narrow `sonar.sources` and `sonar.tests`** — explicit paths, not broad wildcards over fixtures/vendored trees.
3. **`sonar.exclusions`** — `__pycache__`, `.venv`, fixtures, script self-test trees under `scripts/tests/` when not product code.
4. **`sonar.test.inclusions`** — clarify test layout when tests sit beside sources.
5. **Language version** — e.g. `sonar.python.version` aligned with `pyproject.toml` / CI interpreter.
6. **`sonar.python.coverage.reportPaths`** — path must match artifact from **`test:coverage`** only (`so-coverage-task`).
7. **Do not exclude production code** to green a gate; shrink by honest product boundaries (monorepo slice).
8. **Monorepo:** one Sonar project per analyzed unit, or one documented combined scope.

## Annotated example

Modeled on ai-plugins (plugin + monorepo scripts slice):

```properties
sonar.projectKey=rr-agentic-kit_ai-plugins
sonar.organization=rr-agentic-kit
sonar.projectName=ai-plugins

sonar.sources=plugins/context-eng-hero/scripts,plugins/rrraw/scripts,scripts
sonar.tests=tests/context-eng-hero,tests/rrraw,tests/scripts
sonar.python.version=3.14
sonar.python.coverage.reportPaths=coverage.xml

sonar.exclusions=**/fixtures/**,**/__pycache__/**,**/.venv/**,**/scripts/tests/**
sonar.test.inclusions=tests/**/*
sonar.sourceEncoding=UTF-8
```

Comment in-file *why* a path is out of `sonar.sources` (e.g. skill scripts in `coverage.xml` but held out until new-code gate) — aids validate reviews.

## Anti-patterns

- Coverage generated only in pre-commit/pre-push hooks instead of `test:coverage` in CI Sonar job
- `sonar.sources=.` on a monorepo without exclusions
- `reportPaths` pointing at a file hooks never export on CI
- Different `projectKey` than `.sonarlint/connectedMode.json` without documenting canonical key

## Validate checklist

| Id | Check |
|----|--------|
| so-key | `sonar.projectKey` set and consistent with team Sonar project |
| so-org | `sonar.organization` set for SonarCloud |
| so-sources | `sonar.sources` lists real dirs; no accidental omission of shipped code |
| so-tests | `sonar.tests` aligns with test tree layout |
| so-excl | Exclusions cover venv/cache/fixtures — not prod shortcuts |
| so-coverage | Report path matches **`test:coverage`** output (`coverage.xml` or documented alt) |
| so-coverage-task | CI Sonar job invokes `just test-coverage` (`mise` mode: `mise run test:coverage`), not hook pytest |
| so-no-hook-xml | lefthook/pre-push does not use export task for routine pushes |
| so-py-ver | Python version property matches project requires-python |
| so-encoding | `sonar.sourceEncoding=UTF-8` (or project charset) |
| so-connected | If present, `.sonarlint/connectedMode.json` `projectKey` matches |

## Setup defaults

When **action: setup**:

1. Discover `projectKey` / `organization` from Sonar project, connected mode, or user — do not invent.
2. Set `sonar.sources` / `sonar.tests` from repo layout.
3. Set `sonar.python.coverage.reportPaths=coverage.xml` when `test:coverage` emits at repo root.
4. Document CI Sonar job dependency on `test:coverage` only.

**validate** failures should cite checklist ids and suggest minimal property edits — not issue-level Sonar API work.