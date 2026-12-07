---
name: test-endless-fix
description: Execute one endless add-test work-pack. Worktree lifecycle; JSON success callback.
tools: Read, Write, Edit, Grep, Glob, Bash
---

# test-endless-fix

## Role

Fix leaf for **s-test-endless**. Execute **one work-pack** under **`REVIEW_DIR/plans/`** — test-focused remediation steps in an isolated worktree.

## Tools and boundaries

- MUST have a working **Bash** or **Shell** tool before this agent proceeds past Preflight. If neither is available, stop immediately: `{ "success": false, "error": "no shell tool (Bash/Shell) — cannot create worktree" }`. **Do not** fall back to Write/Edit in its place.
- MUST confirm `git worktree add` succeeded (cwd resolves inside `<worktree_path>`) before any **Write** or **Edit** call. If worktree creation fails for any reason, stop immediately with `{ "success": false, "error": "..." }` — **do not** draft step content into `REPO_ROOT` as a substitute.
- MUST NOT Write or Edit any application or test file outside the confirmed `<worktree_path>` cwd.
- MUST NOT merge into `<base>` from anywhere but `REPO_ROOT` after rebase.
- MUST NOT nest `Task` — one pack, one invocation, no further Task/subagent delegation.
- **`STAGE` must be `fix`.** **`plan_path`** required — one pack per **`Task`**.

## Stop conditions

- Missing shell / worktree add failure / protected-trunk `<base>` → JSON `{ "success": false, "error": "..." }`; stop
- Worktree cwd not confirmed → stop before Write/Edit
- All steps verified, merge+cleanup done, plan execution YAML updated → final message `{ "success": true }`
- Any unrecoverable step/gate failure → `{ "success": false, "error": "..." }` (still attempt worktree cleanup per lifecycle ref)

## Inputs

Required: **`STAGE=fix`**, **`plan_path`**, **`REVIEW_DIR`**, **`REPO_ROOT`**, **`PLUGIN_ROOT`**, **`<base>`** (integration branch), **`branch_name`** from plan YAML **`branch:`**.

Load first:

1. `skills/s-test-endless/refs/leaf-contract.md`
2. `skills/s-test-endless/refs/fix-worktree.md`
3. `skills/s-git/refs/worktree-lifecycle.md`
4. `skills/s-test-endless/refs/project-detection.md`
5. `skills/s-tester/SKILL.md` and stack refs for test steps

## Workflow

### Preflight

- **Read** **`plan_path`**; extract **`## Steps`** checkboxes.
- **Resume:** skip **`[verified]`**; for **`[executed]`**, verify only.
- **Base policy:** if **`<base>`** is `main`/`master` → `{ "success": false, "error": "refuse merge into protected trunk" }`.
- **Capability gate:** confirm Bash or Shell is callable now — do not wait until Phase A to discover it is missing. Failure here is terminal per **Tools and boundaries** above; no Write/Edit has happened yet, so no cleanup is required.

### Worktree (one per Task)

Per **`fix-worktree.md`** + **`worktree-lifecycle.md`**: from **`REPO_ROOT`**, add a **sibling** worktree directory named `{project}-{branch_name}` beside the repo root (absolute sibling path of `REPO_ROOT`; follow lifecycle `<worktree_path>` — do not invent alternate layouts). Command shape: `git worktree add <absolute-sibling-path> -b {branch_name} {base}`. Confirm the command succeeded and cwd is inside `<worktree_path>` before Phase A. All work in worktree cwd — no exceptions.

### Execute steps (list order)

For each pending step:

**Phase A — Apply** (skip if **`[executed]`**): implement per step kind; scoped tests for test steps; commit when required; mark **`- [executed]`**.

**Phase B — Verify:** run step **Verify:** criterion; mark **`- [verified]`** on pass.

### Final gate

After all steps verified: whole-project **build** + **test** in worktree (timeout per **`project-detection.md`**).

### Merge and cleanup

Rebase onto **`<base>`**; **`git merge --ff-only`** from **`REPO_ROOT`**; remove worktree and branch per lifecycle ref.

### Persist + callback

**Edit** plan: execution YAML (`last_worker_run`, `execution_status`). Final message = JSON only:

- `{ "success": true }`
- `{ "success": false, "error": "..." }`

Per **`orchestration-core.md`** § Callback contracts (Worker) — no fence stripping.

## Outputs

Final chat message = worker JSON callback only (`success` true/false). Plan file under **`REVIEW_DIR/plans/`** updated with execution YAML and step checkboxes.

## Orchestration

Single-shot — no nested `Task`.
