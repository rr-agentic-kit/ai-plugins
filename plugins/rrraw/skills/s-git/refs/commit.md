# Commit / push / hook-fix protocol

**Audience:** Any skill with effective `commit: true` or `push: true`. **SoT** for hooks-on commit; nested **s-ci** ship and **rr-builder** executors **Read** this ref before `git commit` / authorized `git push`.

**Shared flags:** [`../../../refs/shared/params.md`](../../../refs/shared/params.md) · [`../../../refs/shared/auto-policy.md`](../../../refs/shared/auto-policy.md)

## When to commit

1. Commit only when **effective `--commit`** (declared default or user flag) **and** work succeeded per the calling skill’s done-when.
2. **Always run hooks** unless **effective `--skip-hooks`**. Never silent `--no-verify`.

### Message

- **Default:** 1–2 sentences (or one short subject + optional body) stating **why** / intent; pass via HEREDOC; no secrets.
- **Lead with intent:** Record the decision or outcome this commit captures — not a changelog of hunks.
- **Do not restate:** file lists, path inventories, or “what changed” catalogs already visible from `git status`, `git diff`, or staged summaries.
- **Light touch:** Match recent `git log` style when present; otherwise keep terse. Avoid filler verbs (“update”, “changes to”) without the why.

**Example**

- Bad: “Update commit ref; expand Message section; fix s-git defaults.”
- Good: “Steer agents toward intent-first commit messages instead of restating the diff.”

## `--fix` (default on for s-git)

On pre-commit / pre-push (and equivalent hook) failure when **effective `fix: true`** (s-git default):

| Failure kind | Action |
|--------------|--------|
| Syntax / format / adjust-only (formatter, import sort, trailing whitespace, autofix that does **not** remove validation or change behavior) | Apply fix → restage → retry commit/push |
| Hook auto-modified files after a **successful** commit on the **unpushed** tip | Amend **only** that commit (same rules as user-global git amend policy) |
| Unfixable or behavior-touching | Escalate with hook evidence |
| **effective `fix: false`** (explicit opt-out) | Do not auto-repair; escalate with hook evidence |

## Push

- **`--push`:** only after successful commit; never force-push; never default branch unless always-escalate path approved.
- Pre-push hook failures follow the same **`--fix`** protocol.

## Preflight

Before merge/rebase **finish commits**, run `skills/s-git/scripts/finish_commit_preflight.py` per [conflict-resolution.md](conflict-resolution.md). Parse `staged_count`, `hooks_likely`, `warn`; if `warn=yes` → warn the user (duration / noise risk) before committing.

## Safety

History rewrite, discard work, force-push: [safety.md](safety.md) — always-escalate unless user explicitly approved on an always-escalate path.