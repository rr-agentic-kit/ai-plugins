# Merge from target

**When:** Task `merge` (`--merge` / `--auto-merge` / `--merge-auto`). Catch up the current branch by merging a parent or explicit source ref. Not for PR/MR merge (**s-ci**).

Use `git -C "$REPO_ROOT"` per [repo-root.md](repo-root.md). Honor **effective `auto`** per [shared auto-policy.md](../../../refs/shared/auto-policy.md) and [safety.md](safety.md).

## Workflow

1. **Resolve target** — From `$REPO_ROOT`, run `resolve_parent_branch.py` (pass `--target` when the envelope names one). Invoke + stdout contract: [scripts/README.md](../scripts/README.md). Required keys: `status`, `target`, `parent`, `source`, `target_kind`. On error → stop with remediation; do not guess a branch. Announce `parent` and `source` before merging.
2. **Fetch** — When `target_kind` is `origin` or the resolved `target` names `origin/*`, `git fetch origin` (and the remote that holds the ref if not `origin`) so the tip is current. Skip fetch when only a local tip is used and the user did not ask to refresh remotes.
3. **Merge** — `git merge <target>` (no `--no-commit` unless dry-run). Under **effective `dry_run`**, print the planned merge command and stop before mutating.
4. **Conflicts** — If merge stops with unmerged paths or markers, load [conflict-resolution.md](conflict-resolution.md). Under **effective `auto`**, run high-confidence steps and `resolve_version_conflicts.py` without AskQuestion; escalate only low-confidence logic conflicts and always-escalate floor paths in [safety.md](safety.md).
5. **Finish commit** — When the merge produced or requires a finish commit, run `finish_commit_preflight.py`, then **Read** [commit.md](commit.md) and commit per hooks-on protocol (**effective `fix`** default on).

## Guardrails

- Do not force-push or rewrite history as part of this task unless a separate always-escalate path applies.
- Do not open or update PR/MR; local merge only.
- Do not run this ref when task is `conflict` (`--fix-conflicts` only) — that path must not call `git merge`.