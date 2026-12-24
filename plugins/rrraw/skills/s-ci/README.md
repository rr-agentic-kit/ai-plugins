# s-ci

Opens and updates PRs and MRs, creates issues, debugs CI, and finds the right skill for your forge. It loads `s-gh`, `s-glab`, `s-publish` and `s-deploy` by path; you can also call those yourself. This page is for people; at runtime the skill reads [SKILL.md](SKILL.md).

## Why

Shipping should work the same way on GitHub and GitLab. This skill detects the forge, writes the title and description of a PR/MR, creates it as a draft or updates it, drafts tracker issues (also in another repo), and debugs pipelines. What only one forge knows is in the skill for that forge and is not repeated here.

## What

- Detects the remote, and holds the PR/MR templates
- Takes issues from draft to approval to creation
- Has CLI helpers for pipelines and reviews
- **`--merge` / `--smerge` / `--pull` / `--merge-pull` / `--smerge-pull`**: merge a PR/MR and pull the target. The forge skills own the details. This is not **`--pull-dependabot`**
- **`--fix --sonar`**: lists Sonar issues with a script and fixes them. For a PR it also commits, pushes and waits until CI is clean
- **`--pull-dependabot`**: merges `origin/dependabot/**` in one batch and verifies the result

It may commit and push when it creates or updates a PR/MR, and for Sonar fixes on a PR. When you name an `owner/repo`, the forge **target** can differ from the origin of the current folder.

**Out of scope:** see **Avoid when**. Also a Renovate setup, `gh`/`glab` flags that are not listed, and rewriting directories in `dependabot.yml`. `--create-*` / `--update-*` / `--add-*` are flags of this skill, not commands of its JSON CLI.

## When

### Use when

- You want to open or update a PR/MR, with the commit and push that belong to it
- You use a named route: `--create-pr` / `--create-mr` / `--update-pr` / `--update-mr` / `--add-pr` / `--add-mr` (or `-pr-mr` aliases). All of them create the PR/MR or update the one that exists. With `--draft` you see title and body on disk first
- You want to draft or create a GitHub/GitLab issue, in this or another `owner/repo`
- A pipeline or Actions run failed, or you need CI reports, a review submitted, or pending reviews
- `--fix --pr`: checks on the open PR of the current branch fail
- `--fix --sonar`: open SonarQube issues on a PR, a branch or the whole project have to go (`--sonar overall|new-code`, or a pasted Sonar issues URL). `CODE_SMELL` edits go to **s-refactor** by themselves. You are not shown a list of issues, and work on a PR ends only when CI is clean
- `--merge`, `--smerge`, `--pull`, `--merge-pull` or `--smerge-pull`: merge an open PR/MR, pull its base branch locally, or both
- `--pull-dependabot`: merge `origin/dependabot/**` into the current branch with a verify command (GitHub only; not `--pull`)
- You want to publish artifacts, or deploy via Helm, K8s or GitOps

Each ship writes title and body again from `base...HEAD` per `refs/ci/pr-mr-templates.md` and never reuses an old `.ai/ci/pr-mr-*`. A PR/MR of a planned task can also have a UX and a Metrics section, and says what was not checked. PRs/MRs are opened as **forge drafts** into the resolved base, which is not always trunk.

### Avoid when

- Local git only (rebase, worktree, conflicts, merged branch cleanup) with no PR/MR → `s-git`
- General implement, refactor, tests, or multi-lane code review → `rr-builder` (Sonar fixes under `--fix --sonar` stay here)
- Catalogs of an employer (pinned versions, cluster inventories, required tracker keys)

## Philosophy

- What only one forge knows is in its own skill. This one stays neutral
- The named ship routes are names for one path: create or update. They add no CLI commands
- The normal ship takes few turns. Safety rules are loaded when something risky is about to happen
- Hooks run on commits: `skills/s-git/refs/commit.md`
- The skill grows from checks that failed or cases that were missed, not from cases somebody imagined

## UX

### Invoke

| Call | Effect |
|------|--------|
| `/s-ci` with `--create-pr` / `--create-mr` / `--update-pr` / `--update-mr` / `--add-pr` / `--add-mr` (or `-pr-mr` aliases) | One ship path: create or update. A new PR/MR is always a forge draft into `result.base_branch` from the preflight |
| `--draft` with one of them | Writes `.ai/ci/pr-mr-title.txt` and `.ai/ci/pr-mr-body.md`, then asks how to go on |
| `--merge` \| `--smerge` \| `--pull` \| `--merge-pull` \| `--smerge-pull` | Merge, pull or both, with optional `--fix` |
| `--fix --pr` | Finds the root cause of failing checks on the open PR of the current branch and fixes it |
| `--fix --sonar` | Fixes Sonar issues, by default those of the open PR/MR of the current branch; `--pr`/`--branch` pick another. On a PR it commits, pushes, waits for CI and repeats until clean |
| `--pull-dependabot` | Merges the Dependabot branches in one batch. `--verify-cmd` is required unless `--dry-run`. Not `--pull` |

### Intake

It needs the repo root and a forge remote, and the `owner/repo` when that is not the origin of the current folder.

### Clarify

You are asked when the forge, the kind of task or the forge target is unclear, how to go on after `--draft` (Ship|Keep|Edit), before an issue is created, and what to do with Dependabot branches that need you (Close|Leave). Without a question tool the same options come as text.

### Output

- The URL of the PR/MR or issue
- For a pipeline question, the result of the CLI
- For Sonar fixes, the counts (`fixed`/`skipped`/`failed`), and on a PR also the last commit and “CI clean” or the reason it stopped. No full table of issues
- For `--pull-dependabot`, only the counts of its `summary`. When it needs you, it points to the logs in `.ai/ci/pull-dependabot/`

### Close

After an issue or a ship it reports the URL and invents no further forge commands. After `--fix --sonar` on a PR it reports a clean commit, or why it stopped, and leaves no unpushed fixes for you.

## Constraints

- **Invoke:** Manual or by path (`disable-model-invocation: true`), and so are the forge, publish and deploy skills
- **CLI:** JSON output, see [scripts/README.md](scripts/README.md) and the fixed command list in [SCRIPTS-SPEC.md](SCRIPTS-SPEC.md). Issues are created with the `gh`/`glab` commands that the forge skills list. `sonar-list-issues` needs `sonarqube-cli` on PATH
- **Disk:** Files it writes go under **`.ai/ci/`** only, for example `debug-pipeline --save-log` → `.ai/ci/job-<id>.log`, or `pr-mr-title.txt` / `pr-mr-body.md` from `--draft`
- **Paths:** Relative to the plugin root, without `..`, in skill and ref markdown
- **Maintenance:** Fix only audit ids that FAIL when polishing. A new kind of issue work is a redesign and needs a new audit

## Notes

```
s-ci/
├── SKILL.md
├── SCRIPTS-SPEC.md
├── refs/
└── scripts/
```

The forge, publish and deploy skills are siblings: `skills/s-gh/`, `skills/s-glab/`, `skills/s-publish/`, `skills/s-deploy/`. Templates and Sonar rules are in the plugin's `refs/ci/`.
