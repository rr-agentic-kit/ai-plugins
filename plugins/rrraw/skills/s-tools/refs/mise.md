# mise (`mise.toml` / `mise.lock`)

**When to load:** **effective `tools`** includes `mise`.

**Cross-read:** Two-target testing, parallelism, Sonar export → [testing-ci.md](testing-ci.md). Stack tasks → [stacks/detection.md](stacks/detection.md).

**Target files:** Repository root `mise.toml` and committed `mise.lock` when tools are pinned or lock is required by CI.

## Role

- **mise** = env/tool **SoT** (pinned CLIs + `[tasks]` bodies).
- **just** = preferred human/hook façade when present (`just test` → `mise run test`).
- Application deps stay on the project PM (`uv` + `pyproject.toml` here) — mise wraps execution, not duplicate lockfiles.

Pin in `[tools]` anything automation invokes: `uv`, `node`, `bun`, `go`, `rust`, `java`, `maven`, `gradle`, `just`, `lefthook`, linters, agent CLIs (`claude-code`, `cursor-agent`, `agy`). **`[tasks]` bodies use `mise exec -- <cli>`** for those tools (`mise exec -- go`, `mise exec -- cargo`, `mise exec -- gradle`, `mise exec -- npm`, `mise exec -- uv run …` for Python, etc.) — not system PATH, not `./gradlew` / `./mvnw`.

## Task SoT mode

Each repo picks **one** owner for task bodies; never split bodies across both.

| Mode | Detect | Bodies live in | `mise.toml` holds | Hooks / CI call |
|------|--------|----------------|-------------------|-----------------|
| `mise` (default) | `[tasks]` in `mise.toml`, or neither exists | `mise.toml` `[tasks]` | tools + tasks | `just <recipe>` → `mise run <task>`, or `mise run` |
| `just` | `justfile` recipes contain real bodies and `mise.toml` has no `[tasks]` | `justfile` | `[tools]` + lock only | `just <recipe>` |

On `--setup` with neither present → AskQuestion `mise` | `just`. The sections below describe `mise` mode; in `just` mode apply them with these substitutions:

- Task `a:b` → recipe `a-b` (just names cannot contain `:`): `test-unit`, `test-coverage`.
- Every tool call inside a recipe is `mise exec -- <cli>` (hooks and CI have no shell activation).
- Add `set positional-arguments`; dual-mode recipes use a shebang body and forward `"$@"` in **both** branches (invariant 5 / `mi-flags-forwarded` still apply). No `--` hop exists, so the `just` row of *Argument survival* is moot.
- `ci:sync` → recipe `ci-sync` (`mise install --locked` then `uv sync`); bootstrap docs say `mise install --locked` first, then `just ci-sync`.
- Checklist ids: `mi-tasks` → "checks exposed as justfile recipes", `mi-wraps-uv` → "`mise exec -- uv run` inside recipes", `mi-args-hop` → n/a, plus **`mi-just-no-tasks`**: `mise.toml` has no `[tasks]`.

## Task naming convention

| Task | Role |
|------|------|
| `test:unit` | Smoke / pre-commit; parallel; **no** coverage |
| `test` | Full unit; may `--cov-fail-under` / thresholds; **no** XML/LCOV export |
| `test:coverage` | **Only** task that exports Sonar/CI artifacts (`coverage.xml`, etc.) |
| `test:e2e` | Separate markers; pre-push or CI-only |
| `lint:*`, `typecheck`, `audit:*`, `validate:*` | Lint, types, security, manifest checks |
| `ci:sync` | `mise install --locked` + `uv sync` when CI mirrors local |

**Never** alias `test` and `test:coverage` to the same body when export is required.

## Invariants / best practices

1. **Commit** `mise.toml`, `mise.lock`, and any `.mise/locks/**` sidecars the lock references (npm tools) when CI uses `mise install --locked`.
2. **Pin** tools that change observable behavior; lock captures resolved versions after `mise install`.
3. **`[tasks]`** — one body per check; lefthook/just/CI call `mise run <task>` (or `just` → mise).
4. **Path-arg filters** — when hooks pass config triggers (`pyproject.toml`) alongside sources, formatter tasks keep flags + `*.py` only (exit 0 if none); do not feed TOML/lock to Black.
5. **Dual-mode tasks forward flags in both branches** — a task that takes hook path args *or* falls back to a default path set must pass `"$@"` in **both** branches. Dropping it in the default branch makes `just black --check` (no paths, CI) run as a plain format and never fail.
   ```bash
   if has_path_args "$@"; then exec uv run ruff check "$@"; fi
   exec uv run ruff check "$@" <default paths>   # flags survive when no paths
   ```
6. **`[env]`** — document env vars tasks need; hooks use `mise run` / `just`, not ad-hoc shell activation.
7. **Do not** use mise as the app dependency manager when the repo already standardized on `uv`/npm/etc.

## Argument survival

Caller args (`just X --check`, hook `{staged_files}`) must reach the real tool. Check each hop:

| Hop | Rule |
|-----|------|
| `just` recipe | Declare `*args` / `*FILES` and call `mise run <task> -- {{args}}`. Without `--`, mise parses `--check` / `--fix` as its own options |
| Single-command `run = "…"` | mise appends args to the **end** — fine when the tool is last |
| Compound `run` (`&&`, `;`, pipes) | Args attach to the **last** command only (`a && b` → `b ARG`). Use the script form and place `"$@"` on the intended command |
| Script `run = '''#!/usr/bin/env bash …'''` | Args arrive as `"$@"`; forward in **every** branch (invariant 5) |
| Hook `{staged_files}` / `{push_files}` | Task may ignore paths on purpose (`test` runs the full suite) — say so in the task `description` |

## Annotated example

ai-plugins style: pinned `uv`, tasks for test tiers and checks, `just` as hook surface.

```toml
[tools]
uv = "0.9"

[tasks."test:unit"]
description = "Fast unit smoke (pre-commit); parallel; no coverage"
run = "uv run pytest tests/ -q -n auto"

[tasks.test]
description = "Full unit + fail-under; no coverage.xml export"
run = "uv run pytest tests/ -q -n auto --cov --cov-fail-under=80"

[tasks."test:coverage"]
description = "Export coverage.xml for Sonar (CI sonarcloud job only)"
run = "uv run pytest tests/ -q -n auto --cov --cov-report=xml"

[tasks.mypy]
run = "uv run mypy"

[tasks."ci:sync"]
description = "Match CI tool install"
run = "mise install --locked && uv sync --all-groups"
```

**CI snippet** (GitHub Actions):

```yaml
- uses: jdx/mise-action@v2
  with:
    install_args: --locked
```

## Anti-patterns

- **`mi-no-duplicate-uv-in-hooks`:** same `uv run` duplicated in lefthook YAML instead of a task
- `test` and `test:coverage` with identical bodies including `--cov-report=xml`
- **`mi-flags-dropped`:** default-path branch of a dual-mode task omits `"$@"` (CI `--check` / `--fix` silently ignored)
- `mise.toml` without lock in a reproducible CI repo
- Pinning everything `latest` with no lockfile

## Validate checklist

| Id | Check |
|----|--------|
| mi-exists | `mise.toml` when docs/CI reference mise |
| mi-lock | `mise.lock` committed if CI uses `--locked` |
| mi-ci | Workflow or CONTRIBUTING documents `mise install` / mise-action |
| mi-pin | Build-critical tools pinned or lock-resolved (`uv`, etc.) |
| mi-tasks | lefthook/CI checks exposed as `[tasks]` |
| mi-wraps-uv | Python checks run via `uv run` **inside** tasks, not hook YAML |
| mi-two-test-targets | Distinct `test` and `test:coverage` when export required |
| mi-coverage-exports | Only `test:coverage` adds `--cov-report=xml` (or stack equivalent) |
| mi-dup | No duplicate shell in lefthook, just, mise without reason |
| mi-flags-forwarded | With no path args, `just <tool> --check` / `--fix` still applies the flag (default branch passes `"$@"`) |
| mi-args-hop | Each just→mise→tool hop in the table above forwards args; compound `run` strings use script form |
| mi-env | Tasks needing env document `[env]` or project loader |

## Setup defaults

When **action: setup**:

1. Add `[tools].uv` (and agent CLIs if validating plugins).
2. Add `test:unit`, `test`, `test:coverage` per stack ref; add lint/audit tasks hooks need.
3. Point `justfile` recipes at `mise run …` only for the public check API.
4. Run `mise install`; commit updated `mise.lock`.
5. Link CONTRIBUTING prerequisites for mise.

**dry_run:** List would-add tools/tasks and lock action only.