---
name: s-gh
disable-model-invocation: true
description: s-gh — GitHub PR, issue, Actions, and gh/MCP patterns; also loaded by s-ci after detect-remote.
---

# s-ci / GitHub

Invoked directly on GitHub remotes or loaded by parent **s-ci** when `result.forge` is `github`.

## Purpose

Route GitHub PR, **issue**, Actions, review, and check-run work through **gh** (if installed) or GitHub MCP. Title/body SoT: `refs/ci/pr-mr-templates.md` (do not restate).

## When to use

Direct GitHub PR, issue, Actions, review, or Sonar work, or when parent **s-ci** already selected GitHub. Do not load for GitLab remotes.

## When not to use

- GitLab MRs / `glab` → sibling **gitlab** skill
- Local git without a PR → **s-git**
- Helm/K8s/Argo → sibling **deployment** skill
- Pages/releases/packages → sibling **publish** skill

## Procedure

Single-shot N/A for TodoWrite on a single task row; multi-step PR ship or Sonar loops use parent **s-ci** TodoWrite ids. Path bases: markdown links are skill-local (`skills/s-gh/`); bare paths are plugin-root-relative.

1. **Tool** — Check `which gh` in parallel with the task row’s first Read/CLI call (or skip until a `gh` command is needed); if missing, [refs/mcp.md](refs/mcp.md). Done: gh or MCP.
2. **CLI** — `uv run --project <rrraw-plugin>/skills/s-ci/scripts rr-ci <command>` (`skills/s-ci/scripts/README.md`). Same command names as GitLab; GitHub backend maps them. Done: envelope parsed. For issue create, use allowlisted `gh` in [refs/cli.md](refs/cli.md) — not an `rr-ci` subcommand.
3. **Forge target** — If parent set forge target `owner/repo`, pass `--repo owner/repo` on every `gh` issue/PR call that must hit that project. Default: cwd origin from `detect-remote`.
4. **Task row:**

| Task | Read / run |
|------|------------|
| gh syntax | [refs/cli.md](refs/cli.md) |
| **Issue create** | Steps **Issue create** below |
| **PR ship** | `mr-add-preflight` then **Default PR ship** below |
| Review comments on diff lines | `mr-ci-review-preflight` then [refs/inline-comments.md](refs/inline-comments.md) — GitHub `diff_refs` may be empty until parity; still run preflight for allowlist/MR metadata |
| **Open review threads** | `skills/s-gh/scripts/open-review-threads.sh` — filtered stdout (`id`, `path`, `line`, `outdated`, `comments`; no `url`) |
| **Reply to thread** | `skills/s-gh/scripts/open-review-threads.sh --reply <thread_id> --body "…"` (or `--body-file`); use `id` from list output — not a discussion URL |
| **Fix current-PR threads** | Read `skills/s-ci/refs/review-comment-triage.md`; triage each thread; edit this branch when implement; reply with `--reply` + thread `id`; do **not** resolve on false positives (`mr-skip-threads` is skip-only, not reply) |
| Thread disposition (triage rules) | `skills/s-ci/refs/review-comment-triage.md` |
| **Merge / pull** (`--merge` \| `--smerge` \| `--pull` \| `--merge-pull` \| `--smerge-pull`; optional `--fix`) | [refs/merge.md](refs/merge.md) + [refs/cli.md](refs/cli.md); parent payload from `skills/s-ci/refs/input-resolution.md` |
| **Fix PR CI** (`--fix --pr` or prose fix/unblock open PR checks) | `skills/s-ci/refs/task-shapes.md` **`--fix --pr`** + `skills/s-ci/refs/pipeline-fix-rules.md`; `pre-merge-status`; per failing check: job log + live PR state (`gh pr view`, `gh pr checks`) before push or rerun |
| Failed Actions run | `debug-pipeline` `[PR_NUMBER]` — `result.status`, `result.error_lines`, `result.failed_job_id` (check-run / job id); **not** a substitute for **`--fix --pr`** classify step when log and live PR state disagree |
| Code scanning / quality | `code-quality-reports` |
| **Sonar fix** (`--fix --sonar`) | One parallel turn: Read `refs/ci/sonar-fix.md`, `refs/ci/fix/pipeline-fix-rules.md`, [refs/cli.md](refs/cli.md), and run `sonar-list-issues --lean` (skip re-reading parent **s-ci** when invoked directly); follow `refs/ci/sonar-fix.md` end-to-end |
| Security / Dependabot / code scanning | `pipeline-security-reports` — treat `merge_blocked` as merge-state dirty when GitHub reports failing required checks |
| Resolve review threads | `mr-skip-threads` |
| PR add preflight | `mr-add-preflight` |
| Review body note | `mr-ensure-review-instructions` |
| Review decision | `mr-review-submit` (`gh pr review`) |
| Pending reviews | `pending-reviews` |
| Workflow `if:` / artifact paths | [refs/workflow-rules.md](refs/workflow-rules.md) |
| MCP fallback | [refs/mcp.md](refs/mcp.md) |

**Fallback (no matching row):** Use the named `s-ci` subcommand from `skills/s-ci/SCRIPTS-SPEC.md` if listed; else stop — do not invent `gh` flags or issue workflows.

Done: matching row applied (ref loaded or CLI run). Stop: hard failure (`ok: false`, auth missing, preflight escalate).

### Issue create

1. Draft title + body in chat (or body file under `.ai/ci/` if large). Done: draft shown.
2. AskQuestion (or prose options): **Create as drafted** | **Edit draft** | **Abort**. Stop on Abort.
3. On approve: `gh issue create --repo <forge-target> --title "…" --body "…"` (omit `--repo` when target is cwd origin). Syntax: [refs/cli.md](refs/cli.md). Done: issue URL reported. Stop: create fails or auth missing.

### Default PR ship

For `--create-pr` / `--update-pr` / `--add-pr` / `--create-pr-mr` / `--update-pr-mr` / `--add-pr-mr` / prose “create|open|update|add PR” — **one upsert path**. Title/body: `refs/ci/pr-mr-templates.md` **Author every ship invoke** (do not restate). Pass handoff/user base as `mr-add-preflight --base <name>` when known. After `mr-add-preflight`, use `result.base_branch` on forge create/edit. Branch on `result.status`:

- **`exists`** — push commits if needed; `gh pr edit --title … --body-file …` with the current draft; `gh pr edit --base <base_branch>` when the PR base differs from `result.base_branch`. Do **not** convert ready↔draft. Done: existing PR URL (`result.mr_url`). Never open a second PR for the branch.
- **`ready_create`** — Resolve a version label when the repo has `v::*` labels (`refs/ci/version-labels.md` — list labels, pick exactly one, default `v::patch` for product diffs unless handoff/user says otherwise). `gh pr create --draft --base <base_branch> --title "…" --body-file … --label <v::…>` (omit `--fill`; title/body come from the draft). Always pass forge `--draft`, `--base` from preflight, and **`--label` on the same create** when those labels exist — do **not** rely on a follow-up `gh pr edit --add-label` for the first CI run. Do **not** invent merge-method flags on create. Done: draft PR created with label when applicable. Stop: create fails.
- Other preflight statuses (`error`, `no_commits`, `escalate_*`, `needs_branch_from_default`) → stop or escalate per envelope; do not invent a create.

Skill `--draft` is the parent human title/body gate — distinct from forge `--draft` (always on create).

### Pre-merge

When asked — run `pre-merge-status` once; branch on `result.verdict` / `result.blockers`; report one-line verdict. Do **not** invent five sequential probes. Done: report emitted. Stop: `verdict == blocked` (next action from `blockers`; `debug-pipeline` only when checks fail).

## Invariants

- Commit/push allowed after workflow fixes and PR-scoped Sonar remediations (parent **s-ci**); follow `skills/s-ci/refs/pipeline-fix-rules.md` before any `gh run rerun RUN_ID --failed`.
- Do not invent `s-ci` subcommands — `skills/s-ci/SCRIPTS-SPEC.md`.
- Do not invent `gh` flags — only [refs/cli.md](refs/cli.md) + task rows above.
- Inline comment line/diff rules: [refs/inline-comments.md](refs/inline-comments.md).
- Create/update ship routes are aliases; never invent a second PR for the same branch.
