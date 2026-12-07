# s-git input resolution

**Audience:** Every **s-git** invocation before load-ref / execute.

**SoT:** Envelope procedure + stop codes live here. Flag catalog / declared defaults: [params.md](params.md). Shared flag meanings: [`../../../refs/shared/params.md`](../../../refs/shared/params.md). Autonomy apply: [`../../../refs/shared/auto-policy.md`](../../../refs/shared/auto-policy.md) at **execute** (not co-loaded here).

## Procedure

1. From the **rrraw** plugin root (or with cwd set so the path resolves), run:

   ```bash
   python3 skills/s-git/scripts/resolve_input.py --repo "$REPO_CANDIDATE" -- <user tokens…>
   ```

   Omit `--repo` to use cwd toplevel. Prefer `--tokens '…'` when the harness cannot pass a raw `--` argv split.

2. Parse stdout `key=value`. Map `effective_*` → `effective.*`, `task`, `target`, `repo_root`, `stop`.

3. If `status=error` → stop; report `error` / `message` / `remediation`.
4. If `stop` is non-empty → stop with that code (`CONFLICTING_FLAGS` | `new_branch_requires_commit` | `no_conflicts`); do not load-ref / execute.
5. Trust the envelope poles: bare NL `commit` / `push` (and glue `and` / `then` between them) are mapped by `resolve_input.py` into `effective_commit` / `effective_push` — do **not** leave `push=no` when stdout already set `effective_push=yes`, and do **not** invent push when the script left it `no` **unless** remaining `unknown=` still clearly means push after re-read (rare). `force` / `force-push` stay unknown (escalate via [safety.md](safety.md)).
6. If `task=other` (no task flag) → classify **remaining** NL intent (`unknown=` after commit/push consume) → load-ref row in [SKILL.md](../SKILL.md). Commit/push-only invokes (`commit and push`) stay `task=other` and load [commit.md](commit.md) when effective commit/push is on.
7. Confirm `repo_root` via [repo-root.md](repo-root.md) when resolve-root still needs a candidate (script may already emit cwd toplevel).

## Output envelope

```yaml
effective:
  auto: true
  commit: true
  push: false
  new_branch: false   # commit sub-flag; valid only when commit is true
  fix: true
  skip_hooks: false
  dry_run: false
target: <ref | null>   # merge source when task is merge
repo_root: <path>
task: merge | conflict | clean-branches | update-branches | safety | worktree | squash | other
stop: "" | CONFLICTING_FLAGS | new_branch_requires_commit | no_conflicts
```

Stdout uses `effective_<name>=yes|no` and `stop=` (empty when ok to continue).

Done: envelope emitted with empty `stop`. Stop: non-empty `stop`, `status=error`, not a git work tree when `--repo` required; user declined always-escalate gate.
