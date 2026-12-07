# MR merge and base pull (GitLab)

Procedure SoT for **`--merge`**, **`--smerge`**, **`--pull`**, **`--merge-pull`**, **`--smerge-pull`** (and `--fix` composition). Parent **s-ci** routes here after `detect-remote`; **rr-builder** never runs these steps — it hands off converted flags only.

CLI allowlist: [cli.md](cli.md). Pre-merge envelope: `rr-ci pre-merge-status`.

## Parent payload

```yaml
merge:
  method: default | squash          # default = project default merge strategy
  pull: false | true                # checkout MR target branch + git pull after merge (or pull-only)
  wait_base_ci: false | true        # true for *-pull compounds: wait pipeline on target after merge
```

| Parent flag | `method` | `pull` | `wait_base_ci` |
|-------------|----------|--------|----------------|
| `--pull` | — (no merge) | `true` | `false` |
| `--merge` | `default` | `false` | `false` |
| `--smerge` | `squash` | `false` | `false` |
| `--merge-pull` | `default` | `true` | `true` |
| `--smerge-pull` | `squash` | `true` | `true` |

`method` keys `--merge` and `--smerge` are mutually exclusive at parse time (same for `*-pull` compounds).

## Resolve MR

1. Open MR for current branch, or explicit IID/URL from handoff ([mr-resolve.md](mr-resolve.md)).
2. Read target branch from MR metadata (`target_branch` short name).
3. If no open MR → stop.

## Without `--fix`

1. **Merge path** (`--merge`, `--smerge`, `*-pull` with merge): run `pre-merge-status` on the MR. If `verdict != ready` → **fail** with `blockers` (draft is not a blocker — mark ready next).
2. If MR is draft → `glab mr update <iid> --ready`.
3. **Merge:**
   - `method: default` → `glab mr merge <iid> -y` (omit `--squash` and `--rebase` — project default).
   - `method: squash` → `glab mr merge <iid> --squash -y`.
4. Stop on blocked merge — no bypass flags unless the user explicitly asked.
5. **`wait_base_ci: true`** (after successful merge): poll pipeline on **target** branch — `glab ci status --branch=<target>` (or `glab ci get --branch=<target>`) until success or failure; backoff ~30–60s between polls. Hard-stop on FAIL or wall timeout (~30 min default).
6. **`pull: true`** (alone or after merge + optional wait): `git fetch origin`, `git checkout <target>`, `git pull` (tracking `origin/<target>`). Dirty working tree → **stop** — do not silent-stash unless **s-git** safety explicitly allows for this scenario.
7. **Return:** one-line outcome (`merged` \| `pulled` \| `fail`); when `pull`, local HEAD on target at pulled tip.

## With `--fix`

Compose with any merge/smerge/pull/merge-pull/smerge-pull flag. Loop until mergeable or hard-stop (`epoch_cap: 5`):

1. `pre-merge-status`.
2. Fix **non-approval** blockers first: conflicts, failing pipeline jobs ([parent `refs/pipeline-fix-rules.md`](../../s-ci/refs/pipeline-fix-rules.md) + **`--fix --pr`** shape), unresolved threads ([parent `refs/review-comment-triage.md`](../../s-ci/refs/review-comment-triage.md)).
3. Re-probe after each fix epoch.
4. When only remaining blockers are approval-related → **stop** with approval-required error (do not approve).
5. When `verdict == ready` → same ready → merge → optional `wait_base_ci` → `pull` path as **Without `--fix`**.

## Hard-stops

- Non-approval blockers remain without `--fix`
- Approval-only blockers after fix epochs
- Merge command failure after ready
- Post-merge target pipeline FAIL/timeout when `wait_base_ci: true`
- Dirty tree on target checkout/pull
- Invented `glab` flags outside [cli.md](cli.md)

## Out of scope

- Opening or updating MRs (ship path)
- Second ship upsert on same tip
- Auto-approving MRs