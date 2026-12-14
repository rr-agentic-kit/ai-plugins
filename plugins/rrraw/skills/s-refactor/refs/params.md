# Refactor parameters (canonical)

**Purpose:** Define deterministic `rr-builder --refactor` argument parsing and the validated param block passed to the orchestrator.

**Audience:** **s-refactor** via **rr-builder** handoff or orchestrate refactor stage. Parse flags into this block **before** `Read`ing the refactor orchestrator skill. Unknown flags → **stop** with one-line error.

Shared flags: [`../../../refs/shared/params.md`](../../../refs/shared/params.md) · [`../../../refs/shared/auto-policy.md`](../../../refs/shared/auto-policy.md).

Paths in this doc are relative to **`PLUGIN_ROOT`** unless noted.

## Declared defaults

```yaml
defaults:
  auto: false
  commit: false     # opt-in --commit
  push: false       # opt-in --push (implies commit if dirty)
  fix: true         # skill always remediates inline
  skip_hooks: false
  dry_run: false
  max_epochs: 5
```

**Commit / push:** when **effective `commit`** or **effective `push`**, **Read** `skills/s-git/refs/commit.md` before `git commit` / push.

## Grammar

```text
[--scope MR|PR|all|full] [--base <branch>] [--max-epochs N] [--epoch-cap N] [--commit] [--push]
[--auto|--manual] [--sonar-seed PATH] [paths…]
```

Tokens are case-sensitive. Positional `paths…` narrow scope after flag parsing (directories, files, globs as today).

Accept one effective scope selector. Repeated equivalent selectors normalize to one; conflicting selectors stop: `conflicting scope selectors`.

## Scope

| Flag / token | Param | Meaning |
|--------------|-------|---------|
| (none) | `scope: MR` | Current branch vs integration base (merge-base → `HEAD`) |
| `--scope MR` | `scope: MR` | Same as default |
| `--scope PR` | `scope: MR` | Alias of `MR` (GitHub-shaped UX; same diff recipe) |
| `--scope all` | `scope: all` | Entire codebase (production source only) |
| `--scope full` | `scope: all` | Alias of `all` |

**Default:** `scope: MR` when omitted.

**Base:** `--base <branch>` → `base: <branch>` (default `null`; overrides detection). With `scope: all` → stop: `incompatible flags: --base and --scope all`.

**Paths:** Positional `paths…` always narrow after scope resolution. With no `--scope`, default `scope: MR` then apply narrowers (e.g. `rr-builder --refactor src/foo/` → MR diff restricted to `src/foo/`).

**MR recipe** (same as **s-review** report/fix scope): run from the target repo (script path is under the rrraw plugin root); contract: `skills/s-git/refs/change-context.md`:

```bash
python3 skills/s-git/scripts/change_context.py files --target mr [--base <branch>] [--paths <narrowers…>]
```

Candidates = `result.files`; `MERGE_BASE` = `result.target.merge_base`. Announce `result.target.base_ref` and `result.target.source`. `ok: false` → stop with `error.message`; do not pick a base by hand.

**Production source filter:** Exclude test roots, generated output, vendored/third-party trees, and build artifacts from the resolved file list unless a positional path explicitly targets them.

**INVALID:** Path that does not exist → stop; one-line error.

**INVALID:** Unknown flag, missing flag value, or conflicting scope selectors → stop with the corresponding one-line error; do not guess precedence. `--scope=<value>` is unknown syntax; the grammar requires separate tokens.

Empty branch diff → clarify once (path or `all`). Empty resolved path/all scope → stop: `No files to refactor`.

## Epoch cap

| Flag | Param | Meaning |
|------|-------|---------|
| `--max-epochs N` | `max_epochs: N` | Max full-scope assessment epochs (default **5**) |
| `--epoch-cap N` | `max_epochs: N` | **Alias** of `--max-epochs` (s-refactor only) |

**INVALID:** `N < 1` or non-integer → stop: `invalid --max-epochs`.

## Safe defaults (effective `auto`)

| Situation | Resolve to |
|-----------|------------|
| Empty MR diff after one clarify declined | Stop `No files to refactor` |
| Single module split when scope > 50 files | Split per artifacts.md |
| Sonar seed row disposition | fix-disposition.md § Sonar seed |

## Manual ask posture

AskQuestion once on empty MR diff (path or `all`); confirm before `--push`; material scope conflicts.

## Sonar seed

| Flag | Param | Meaning |
|------|-------|---------|
| `--sonar-seed PATH` | `sonar_seed: PATH` | JSON `{repo-relative path: [{key, rule, line}]}` from **s-ci** `--fix --sonar` (`CODE_SMELL` rows). Seed paths **replace** MR scope resolution and count as explicit targets (test files allowed); positional `paths…` may narrow further |

**INVALID:** missing or unparseable file → stop: `invalid --sonar-seed`. Seed rows enter the epoch-1 manifest as `fix` items (**`refs/fix-disposition.md`** § Sonar seed rows).

## Worktree

Inline fixes use the **main working tree** only — no isolated worktree.

## Param block (YAML)

```yaml
scope: MR | all
base: null         # --base <branch>
paths: []          # optional narrowers after scope resolution
max_epochs: 5
sonar_seed: null  # path to s-ci seed JSON, else null
effective:
  auto: false
  commit: false
  push: false
  fix: true
  skip_hooks: false
```
