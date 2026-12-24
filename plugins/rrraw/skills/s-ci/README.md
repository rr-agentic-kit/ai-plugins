# s-ci

Forge router + generic CI/ship. Nested GitLab/GitHub/publish/deployment skills are loaded by path; they are not plugin-listed. Human index only — runtime policy is [SKILL.md](SKILL.md).

## Why

One forge-agnostic ship path: detect GitHub vs GitLab, author PR/MR title/description, draft/create tracker issues (including cross-repo), debug pipelines, then load the right nested skill — without duplicating forge-only facts in the root.

## What

Owns detect-remote, PR/MR templates, issue draft→approve→create routing, pipeline/review CLI helpers, **`--merge` / `--smerge` / `--pull` / `--merge-pull` / `--smerge-pull`** (nested forge merge SoT — distinct from **`--pull-dependabot`**), **`--fix --sonar`** (scripted Sonar issue list + agent remediations; **PR-scoped** commit/push + wait until CI clean), **`--pull-dependabot`** (batch-merge `origin/dependabot/**` with verify), and routing into nested forge / publish / deployment skills. Ship path may commit/push when creating or updating a PR/MR (and for PR-scoped Sonar landings). Forge **target** may differ from cwd origin when the user names `owner/repo`.

**Out of scope:** see **Avoid when**; also Renovate onboarding CLI, inventing unlisted `gh`/`glab` flags, treating `--create-*` / `--update-*` / `--add-*` as JSON-CLI subcommands (those are skill invoke routes only), inventing `dependabot.yml` directory rewrites.

## When

### Use when

- Opening or updating a PR/MR (including commit/push for that flow)
- Named routes: `--create-pr` / `--create-mr` / `--update-pr` / `--update-mr` / `--add-pr` / `--add-mr` (or `-pr-mr` aliases) — all mean upsert; combine with skill `--draft` to gate title/body on disk. Every ship invoke regenerates title/body from `base...HEAD` per `refs/ci/pr-mr-templates.md` (never reuse stale `.ai/ci/pr-mr-*`). A PR/MR of a planned task can also have a UX and a Metrics section, and says what was not checked. Ship opens **forge draft** PRs/MRs into the resolved origin/base (not always trunk).
- Drafting or creating a GitHub/GitLab issue (same or other `owner/repo`)
- Pipeline / Actions failure, CI reports, review submit, pending reviews
- `--fix --sonar` to remediate open SonarQube issues on a PR/branch or the whole project (`--sonar overall|new-code`, or a pasted Sonar issues URL); `CODE_SMELL` edits are handed to **s-refactor** automatically (no human issue dump; PR-scoped closes only on clean CI)
- `--merge`, `--smerge`, `--pull`, `--merge-pull`, or `--smerge-pull` to merge an open PR/MR and/or pull the PR/MR base/target branch locally (forge-owned procedure)
- `--pull-dependabot` to merge `origin/dependabot/**` into the current branch with a verify command (GitHub only; not `--pull`)
- Publishing artifacts or deploying via Helm/K8s/GitOps

### Avoid when

- Local git only (rebase, worktree, conflicts, merged branch cleanup) with no PR/MR → `s-git`
- General implement, refactor, tests, or multi-lane code review → `rr-builder` (Sonar-only under `--fix --sonar` stays here)
- Employer/internal catalogs (pinned versions, cluster inventories, required tracker keys)

## Philosophy

- Eval-first: thicken from FAIL or live miss, not anticipated edges
- Forge-only facts live in nested skills — root stays agnostic
- Named ship routes are invoke/task-shape aliases for one upsert path — not invent JSON-CLI commands
- Happy-path upsert stays turn-cheap (batch loads; conditional safety)
- Hooks-on commit when shipping: `skills/s-git/refs/commit.md`

## UX

### Invoke

Slash `/s-ci` with `--create-pr` / `--create-mr` / `--update-pr` / `--update-mr` / `--add-pr` / `--add-mr` (or `-pr-mr` aliases) — same upsert ship; optional skill `--draft` writes `.ai/ci/pr-mr-title.txt` + `.ai/ci/pr-mr-body.md` and AskQuestions next steps. Forge create is always draft into `result.base_branch` from preflight. Merge/pull: `--merge` \| `--smerge` \| `--pull` \| `--merge-pull` \| `--smerge-pull` (optional `--fix`). `--fix --sonar` remediates Sonar issues (default: open PR/MR for current branch; optional `--pr`/`--branch`; PR-scoped: commit/push + wait CI + re-enter until clean). `--pull-dependabot` batch-merges Dependabot remotes (`--verify-cmd` required unless `--dry-run`; not `--pull`). Nested forge skills are path-loaded only.

### Intake

Need repo root + forge remote; optional `owner/repo` when not cwd origin.

### Clarify

Enumerable forks (forge unknown, task-shape, forge target, `--draft` Ship|Keep|Edit, issue draft approve, pull-dependabot escalate Close|Leave): AskQuestion preferred; same options as short prose if the tool is unavailable.

### Output

PR/MR or issue URL; pipeline/debug envelopes from CLI when that was the ask; Sonar fix summary counts (`fixed`/`skipped`/`failed`) plus PR-scoped tip SHA / CI clean or hard-stop reason — not a full issue table; pull-dependabot `summary` counts only (point at `.ai/ci/pull-dependabot/` logs on escalate).

### Close

After issue create or PR/MR ship: report URL; do not invent follow-on forge commands outside the skill. After PR-scoped `--fix --sonar`: report clean tip (or hard-stop); do not leave unpushed remediations for the human.

## Constraints

- **Invoke:** Nested skills are `disable-model-invocation`; load by path from this skill only
- **CLI:** JSON envelope — [scripts/README.md](scripts/README.md), frozen surface [SCRIPTS-SPEC.md](SCRIPTS-SPEC.md); issue create uses allowlisted `gh`/`glab` in nested forge skills; `sonar-list-issues` needs `sonarqube-cli` on PATH
- **Disk:** Sidecar files under **`.ai/ci/`** only (e.g. `debug-pipeline --save-log` → `.ai/ci/job-<id>.log`; `--draft` ship → `pr-mr-title.txt` / `pr-mr-body.md`)
- **Paths:** Plugin-root relative only — no `..` in skill/ref markdown
- **Eval-first:** Fix FAIL audit ids only when polishing; forge-issue expansion is a capability redesign (re-audit after absorb)

## Notes

```
s-ci/
├── SKILL.md
├── github/SKILL.md
├── gitlab/SKILL.md
├── publish/SKILL.md
├── deployment/SKILL.md
├── refs/
└── scripts/
```
