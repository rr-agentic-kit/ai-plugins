# gh CLI (syntax)

Official docs: [GitHub CLI](https://cli.github.com/manual/). This ref is flags agents actually need.

Title/body SoT: `refs/ci/pr-mr-templates.md`. Default create flags: nested SKILL **Default PR ship**.

```bash
gh auth status
gh pr view
gh pr create --draft --base BASE --title "..." --body-file .ai/ci/pr-mr-body.md --label v::patch
gh label list --search 'v::' --limit 20
gh pr edit --title "..." --body-file .ai/ci/pr-mr-body.md
gh pr edit --base BASE
gh pr edit --add-label v::patch
gh pr ready [<number> | <url> | <branch>]
gh pr merge [<number> | <url> | <branch>]
gh pr checks
gh pr review --approve
gh pr review --request-changes --body "..."
gh run list --branch "$BRANCH" --limit 1
gh run view RUN_ID --log-failed
gh run watch RUN_ID --exit-status
gh run rerun RUN_ID --failed
gh issue create --repo OWNER/REPO --title "..." --body "..."
gh issue create --title "..." --body-file body.md
```

Default ship create always includes `--draft` and `--base` from `mr-add-preflight` `result.base_branch`. When the repo has `v::patch` / `v::minor` / `v::major` / `v::skip` labels, include **one** `--label` on `gh pr create` (pick per `refs/ci/version-labels.md`) — not a separate edit after create. Prefer `gh` over raw `curl` to `api.github.com` when `gh` is authenticated. JSON: `gh … --json fields`. Use `--repo OWNER/REPO` when forge target ≠ cwd origin.

`gh run watch RUN_ID --exit-status` blocks until a run finishes and exits non-zero on failure — the sanctioned wait for a run in progress ([pr-validate.md](../../rr-builder/refs/pr-validate.md) Wait). Prefer it over a manual sleep/re-poll loop.

**Merge-after-green** (parent **rr-builder** pr-validate when `payload.merge`): after `pre-merge-status` verdict is ready, if the PR is still draft run `gh pr ready <PR#>` then `gh pr merge <PR#>` — use the repository default merge method (omit `--squash`, `--rebase`, and `--merge` strategy flags unless the user or ship handoff names one). Stop on blocked merge (required checks, protection, conflicts) — no `--admin` unless the user explicitly asked.

## Open review threads (`scripts/open-review-threads.sh`)

Plugin-relative path: `skills/s-gh/scripts/open-review-threads.sh`. Requires `gh` + `jq`.

**List** (unresolved threads only; stdout JSON array):

```bash
open-review-threads.sh [--owner OWNER] [--repo REPO] [--pr NUMBER]
```

- Owner and repo both omitted → `gh repo view --json nameWithOwner`.
- PR omitted → `gh pr view --repo OWNER/REPO --json number` for the current branch (no `--head`).
- Pass both `--owner` and `--repo`, or neither; a half pair exits **2**.
- No open PR exits **1**. Empty unresolved set is `[]`, exit **0**.
- Each object: `id` (GraphQL thread node id), `path`, `line`, `outdated`, `comments[]` with `author`, `body`. No `url`, no resolved threads. If the thread page hits 100 nodes, one truncation line on stderr (still exit **0**).

**Reply** (by global thread node id; owner/repo/PR not required):

```bash
open-review-threads.sh --reply THREAD_ID (--body TEXT | --body-file PATH)
```

Stdout: `{"thread_id","comment_id"}`. Does **not** call `resolveReviewThread` — false-positive threads stay open per parent triage.
