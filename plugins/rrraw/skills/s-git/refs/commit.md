# Commit / push / hook-fix protocol

**Audience:** Any skill with effective `commit: true` or `push: true`. **SoT** for hooks-on commit; nested **s-ci** ship and **rr-builder** executors **Read** this ref before `git commit` / authorized `git push`.

**Shared flags:** `refs/shared/params.md` · `refs/shared/auto-policy.md` (plugin-root relative)

## When to commit

1. Commit only when **effective `--commit`** (declared default, user flag, or implied by **effective `push`**) **and** work succeeded per the calling skill’s done-when. **effective `new_branch`** only changes *how* commit runs (tip-branch create); it does not enable commit.
2. **Always run hooks** unless **effective `--skip-hooks`**. Never silent `--no-verify`.
3. Before every `git commit` (including merge/rebase finish and `--amend` of the current tip), run preflight and **Commit tip branch** when required — do not land on trunk/release tips, and honor **effective `new_branch`** on any tip.

### Message

- **Default:** 1–2 sentences (or one short subject + optional body) stating **why** / intent; pass via HEREDOC; no secrets.
- **Lead with intent:** Record the decision or outcome this commit captures — not a changelog of hunks.
- **Do not restate:** file lists, path inventories, or “what changed” catalogs already visible from `git status`, `git diff`, or staged summaries.
- **Light touch:** Match recent `git log` style when present; otherwise keep terse. Avoid filler verbs (“update”, “changes to”) without the why.

**Example**

- Bad: “Update commit ref; expand Message section; fix s-git defaults.”
- Good: “Steer agents toward intent-first commit messages instead of restating the diff.”

## Commit tip branch

Create a new branch from HEAD **before** `git commit` when preflight reports `divert_required=yes` **or** (**effective `commit: true`** and **effective `new_branch: true`** from `--commit --new-branch` or `--commit-new-branch`). One path — when both triggers are true, create **one** branch only (no double divert).

### Naming

| Piece | Rule |
|-------|------|
| `type` | Pick one from commit intent: `feat` \| `fix` \| `chore` \| `docs` \| `refactor` \| `test` \| `ci` \| `build` \| `perf` \| `style`. Default **`feat`** when unclear. |
| `slug` | Concise kebab from commit intent; ≤40 chars; `[a-z0-9-]`; no ticket/`NNNN` slice tokens (**rr-builder** owns `feat/{NNNN}-*`) |
| Collision | Append `-2`, `-3`, … until the name is free locally |
| Command | `git switch -c <type>/<slug>` from current HEAD |

Under **effective `auto`**, pick `type` and `slug` without AskQuestion.

### Procedure

1. From `$REPO_ROOT`, run `skills/s-git/scripts/finish_commit_preflight.py` (optional `--repo`). Parse at least `divert_required`, `tip_class`, `branch`. Invoke + stdout: `skills/s-git/scripts/README.md`.
2. If `divert_required=no` **and** **effective `new_branch`** is false → commit in place (`tip_class=other` and no user branch-create flag).
3. If `divert_required=yes` **or** **effective `new_branch: true`**:
   - **Stop** creating a commit on the current `branch` when `divert_required=yes`. Do not ask to override under **effective `auto`**.
   - Create tip branch per **Naming** above, then commit on the new tip (same message / hooks / `--fix` rules).
4. **`tip_class` meaning** (preflight only; `divert_required=yes` for `trunk` and `release`):

| `tip_class` | Match | Enforcement |
|-------------|-------|-------------|
| `trunk` | `main`, `master` | Skill divert **and** plugin PreToolUse hook `git_branch_guard` (deny writes on trunk) |
| `release` | `release/*` | Skill divert **only** — hook does **not** block (avoids surprising human/agent workflows on release tips) |
| `other` | everything else | Commit in place unless **effective `new_branch`** |

5. Detached HEAD (`git_failed` / no branch) → stop; checkout or create a branch before committing.
6. Hook alignment: trunk deny message may still fire if an agent skips this ref — treat **Commit tip branch** as the happy path so the hook is fail-closed, not the primary UX.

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
- After tip-branch create (divert or **effective `new_branch`**), push the **new** branch tip — never push trunk/release as the commit carrier.

## Preflight

Before **any** effective commit (including merge/rebase finish), run `skills/s-git/scripts/finish_commit_preflight.py` (same invoke as **Commit tip branch**). Parse `divert_required` / `tip_class` first; then `staged_count`, `hooks_likely`, `warn`. If `warn=yes` → warn the user (duration / noise risk) before committing.

## Safety

History rewrite, discard work, force-push: [safety.md](safety.md) — always-escalate unless user explicitly approved on an always-escalate path.