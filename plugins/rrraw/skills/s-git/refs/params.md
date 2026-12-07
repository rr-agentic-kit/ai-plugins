# s-git parameters

**Audience:** Standalone **s-git** invoke and any peer that delegates local commit/push. Meanings: [`../../../refs/shared/params.md`](../../../refs/shared/params.md).

**Envelope SoT:** Parse order, aliases, `CONFLICTING_FLAGS`, `new_branch_requires_commit`, and `no_conflicts` → [input-resolution.md](input-resolution.md) (`resolve_input.py`). This file is the **flag catalog + declared defaults** only — do not re-implement those rules here.

## Declared defaults

```yaml
defaults:
  auto: true        # --manual flips off; task-routed confirms skip when safe default exists
  commit: true      # when committing
  push: false       # non-force push on --push; force always escalate
  new_branch: false # commit sub-flag: <type>/<slug> tip before commit (requires effective commit)
  fix: true         # hook repair (pre-commit / pre-push)
  skip_hooks: false
  dry_run: false
  max_epochs: null
```

## Task flags (skill-local)

| Flag | Task / effect |
|------|----------------|
| `--merge` | `task: merge` → [merge-from-target.md](merge-from-target.md) |
| `--auto-merge` / `--merge-auto` | Same as `--merge` + force **effective `auto: true`** |
| `--target <ref>` | Merge source; else `resolve_parent_branch.py` implicit parent |
| `--fix-conflicts` | `task: conflict` → [conflict-resolution.md](conflict-resolution.md) only (no `git merge`) |
| `--clean` | `task: clean-branches` → [clean-local-branches.md](clean-local-branches.md) |
| `--update` / `--bump` / `--update-branches` / `--bump-branches` | `task: update-branches` → [update-local-branches.md](update-local-branches.md) |
| NL branch name | Parsed as `--target` when merge intent is clear |
| NL `commit` / `push` | Bare words (plus glue `and` / `then`) map to **effective `commit` / `push`** in `resolve_input.py` — same poles as `--commit` / `--push`. `force-push` is **not** mapped |

## Shared flags

| Flag | Effective when |
|------|----------------|
| `--auto` / `--manual` | Override `defaults.auto` per [auto-policy.md](../../../refs/shared/auto-policy.md) |
| `--commit` / documented opt-out | Force commit pole |
| `--push` | Force push pole (implies commit if dirty) |
| `--fix` / `--no-fix` | Hook auto-repair (default **on**) |
| `--skip-hooks` | Allow `--no-verify` (default **off**) |
| `--dry-run` | Show plan only |

### Commit sub-flags

Require **effective `commit: true`** — see shared [Commit sub-flags](../../../refs/shared/params.md#commit-sub-flags). Composition / stops: [input-resolution.md](input-resolution.md).

| Sub-flag | Effective when |
|------|----------------|
| `--new-branch` | **effective `new_branch: true`** (with commit only) |
| `--commit-new-branch` | **`--commit --new-branch`** — commit on + **effective `new_branch: true`** |

## Safe defaults (effective `auto`)

| Situation | Resolve to |
|-----------|------------|
| Load-ref task classification with one clear row | Load that ref |
| Single safe repo root from script | Use it |
| Merge target from `resolve_parent_branch.py` when ok | Use emitted `target` |
| Dirty-tree clean option with documented default in ref | Default option |
| Version / high-confidence conflict rows | Auto-resolve per [conflict-resolution.md](conflict-resolution.md) |

## Manual ask posture

Confirm before: destructive discard/rewrite ([safety.md](safety.md)), ambiguous load-ref with no row, large hooked stage when `finish_commit_preflight` warns (unless auto safe-default allows warn-only).

## Commit protocol

**Read** [commit.md](commit.md) before any `git commit` or authorized `git push` from this skill.
