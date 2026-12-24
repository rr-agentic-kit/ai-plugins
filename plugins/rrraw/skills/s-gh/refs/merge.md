# PR merge and base pull (GitHub)

Procedure SoT for **`--merge`**, **`--smerge`**, **`--pull`**, **`--merge-pull`**, **`--smerge-pull`** (and `--fix` composition). Parent **s-ci** routes here after `detect-remote`; **rr-builder** never runs these steps — it hands off converted flags only.

CLI allowlist: [cli.md](cli.md). Pre-merge envelope: `rr-ci pre-merge-status`.

## Parent payload

```yaml
merge:
  method: default | squash          # omit / default = repo default merge method
  pull: false | true                # checkout PR base + git pull after merge (or pull-only)
  wait_base_ci: false | true        # true for *-pull compounds: wait CI on base after merge
```

| Parent flag | `method` | `pull` | `wait_base_ci` |
|-------------|----------|--------|----------------|
| `--pull` | — (no merge) | `true` | `false` |
| `--merge` | `default` | `false` | `false` |
| `--smerge` | `squash` | `false` | `false` |
| `--merge-pull` | `default` | `true` | `true` |
| `--smerge-pull` | `squash` | `true` | `true` |

`method` keys `--merge` and `--smerge` are mutually exclusive at parse time (same for `*-pull` compounds).

## Resolve PR

1. Open PR for current branch, or explicit PR number/URL from handoff.
2. Read base branch from `gh pr view <PR#> --json baseRefName` (short name, no `origin/`).
3. If no open PR → stop.

## Without `--fix`

1. **Merge path** (`--merge`, `--smerge`, `*-pull` with merge): when checks are pending (PR just created or pushed) → `gh pr checks <PR#> --watch` first (exits non-zero when a check fails; it has no `--exit-status` flag). Then run `pre-merge-status` on the PR. If `verdict != ready` → **fail** with `blockers` (draft is not a blocker — undraft next). **Stale-check exception:** when the only blocker is `checks.failing`, read `gh pr view <PR#> --json statusCheckRollup`; a `CANCELLED` entry is superseded — not a blocker — only when a later entry (by `completedAt`) with the same `name` **and** `workflowName` is `SUCCESS`; continue and state it once. Do **not** rerun it. Any other conclusion, or a pass from a different workflow, stays a blocker.
2. If PR is draft → `gh pr ready <PR#>`.
3. **Merge:**
   - `method: default` → `gh` has no implicit default non-interactively (errors without a strategy flag). Run `gh repo view --json mergeCommitAllowed,squashMergeAllowed,rebaseMergeAllowed`; exactly one allowed → pass its flag; several → prefer `--merge`, then `--squash`, then `--rebase`; state the chosen flag once.
   - `method: squash` → `gh pr merge <PR#> --squash` (stop if `squashMergeAllowed` is false).
4. Stop on blocked merge (protection, checks, conflicts) — no `--admin` unless the user explicitly asked.
5. **`wait_base_ci: true`** (after successful merge): resolve latest run on **base** branch — `gh run list --branch <base> --limit 1`, then `gh run watch <RUN_ID> --exit-status` ([cli.md](cli.md)). Hard-stop on FAIL or wall timeout (~30 min default, same posture as parent pr-validate wait).
6. **`pull: true`** (alone or after merge + optional wait): `git fetch origin`, `git checkout <base>`, `git pull` (tracking `origin/<base>`). Dirty working tree → **stop** — do not silent-stash unless **s-git** safety explicitly allows for this scenario.
7. **Return:** one-line outcome (`merged` \| `pulled` \| `fail`); when `pull`, local HEAD on base at pulled tip.

## With `--fix`

Compose with any merge/smerge/pull/merge-pull/smerge-pull flag. Loop until mergeable or hard-stop (`epoch_cap: 5`):

1. `pre-merge-status`.
2. Fix **non-approval** blockers first: conflicts, failing checks ([parent `refs/pipeline-fix-rules.md`](../../s-ci/refs/pipeline-fix-rules.md) + **`--fix --pr`** shape), unresolved threads ([parent `refs/review-comment-triage.md`](../../s-ci/refs/review-comment-triage.md)).
3. Re-probe after each fix epoch.
4. When only remaining blockers are approval-related (`approvals_*`, `approvals_missing`) → **stop** with approval-required error (do not approve).
5. When `verdict == ready` → same undraft → merge → optional `wait_base_ci` → `pull` path as **Without `--fix`**.

## Hard-stops

- Non-approval blockers remain without `--fix`
- Approval-only blockers after fix epochs
- Merge command failure after ready
- Post-merge base CI FAIL/timeout when `wait_base_ci: true`
- Dirty tree on base checkout/pull
- Invented `gh` flags outside [cli.md](cli.md)

## Out of scope

- Opening or updating PRs (ship path)
- Second ship upsert on same tip
- Auto-approving PRs