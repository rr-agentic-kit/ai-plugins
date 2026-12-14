# Change context (graph-backed)

**Purpose:** One way for any rrraw skill to get *what changed, what it touches, and which tests cover it* for a git target. Consumers name a **view** and a **target**. Base/branch resolution and the graph engine stay inside `scripts/change_context.py`.

**Audience:** s-review, s-refactor, s-test-endless, s-tester, s-ci triage, s-prepare. Paths are relative to the **rrraw** plugin root. Run from the **target repo** (cwd = repo root) or pass `--repo`.

## Invoke (stdout→value)

```bash
python3 skills/s-git/scripts/change_context.py <view> [--target mr|staged|worktree|range|paths|all]
    [--base BRANCH] [--range A..B] [--paths P…] [--symbol S…] [--new-name N]
    [--kind Function|Class] [--min-lines N] [--budget compact|standard] [--out PATH] [--install]
```

Parse the stdout envelope `{command, ok, result, error:{code,message,…}}`. Do not call the engine CLI directly, and do not compute bases by hand.

## Targets

| `--target` | Files | Notes |
|------------|-------|-------|
| `mr` (default) | merge-base → `HEAD` | Base from `rr-ci resolve-base` (open PR/MR target, then integration branch). `--base` overrides |
| `staged` | index vs `HEAD` | Pre-commit context |
| `worktree` | working tree + untracked vs `HEAD` | Uncommitted work |
| `range` | `--range A..B` (or `A...B`) | `notes` warns when B ≠ `HEAD` (graph reflects `HEAD`) |
| `paths` | `--paths` (files/dirs, tracked) | No diff base: impact from files only |
| `all` | whole repo | `dead-code` / `hotspots` only |

`--paths` narrows any diff target to those prefixes.

## Views

| View | Key result fields | Typical consumer |
|------|-------------------|------------------|
| `ensure` | `version`, `installed_now`, `graph{nodes,files,fresh}` | First call in a run |
| `files` | `target`, `files[]` (pure git, no engine) | Scope step (replaces hand-run MR recipes) |
| `review` | `risk`, `changed_symbols[]`, `impacted_files[]` (outside the diff), `impacted_tests[]`, `removed_symbols[]`, `test_gaps[]`, `truncated` | s-review brief |
| `callers` | `symbols[{symbol,status,callers[{symbol,file,line}]\|candidates[]}]`, `caller_files[]`, `outside_files[]` | refactor expand-scope, triage, prepare |
| `tests` | `impacted_tests[]`, `untested_changed[]`, `selection_complete` | refactor verify, endless inner loop |
| `dead-code` | `findings[{name,kind,file,line_start}]` | s-refactor tool seed |
| `hotspots` | `findings[{name,kind,file,line_start,line_end,line_count}]` (≥ `--min-lines`, default 80) | s-refactor tool seed |
| `rename-preview` | `edits[{file,line,column,site,confidence}]`, `edit_count` (never writes) | s-refactor inline-fix |
| `overview` | `modules[]`, `coupling[]`, `warnings[]` | s-prepare L2 research |

`callers --symbol` accepts a bare name, `path::name`, or a file path (then: importers of that file). Without `--symbol` it uses the target's changed symbols. Status `ambiguous` → re-run with one of `candidates`; `not_found` → not indexed, **not** evidence of zero callers.

## Install-confirm gate (hard)

Every view except `files` needs the engine. On `error.code: crg_missing`:

1. AskQuestion: **Install code-review-graph** (`<error.install_command>`)? **Yes** | **Stop**. This applies under effective `auto` too: installing a tool always needs the user's consent.
2. **Yes** → rerun the same command with `--install`.
3. **Stop**, or `install_failed` → **stop:** `change-context unavailable: <code>`. Do not fall back to grep-only context.

`unsupported_version` → same gate with the `install_command` it returns. The engine creates a self-ignoring `.code-review-graph/` under the repo root. The script never runs the engine's `install` (that edits agent configs and git hooks), embeddings, or wiki.

## Other errors

| `error.code` | Action |
|--------------|--------|
| `bad_target` | Fix the target flags or base; one retry, then stop with the message |
| `empty_target` | Caller's empty-scope rule (AskQuestion path \| `all`, or stop) |
| `graph_busy` | Retry once; then stop |
| `graph_build_failed` / `graph_query_failed` | Stop with the message |
| `ambiguous_symbol` / `symbol_not_found` | Pick from `candidates` or pass `path::name` |

## Trust and budget

- Graph results are **leads to verify** by reading code, never findings on their own. Impact is conservative (false positives); dynamic dispatch and string-based registration can hide callers.
- Default `--budget compact` (lists capped at 25). Use `standard` (100) only when a capped list was `truncated` and the step needs more.
- Large results: pass `--out <run-dir>/change-context-<view>.json`; stdout then carries `{out, counts}`. Keep the path, not inline JSON.
- The first call in a fresh clone or worktree builds the graph (seconds to a minute on large repos); later calls update incrementally.
