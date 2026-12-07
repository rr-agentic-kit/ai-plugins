# glab syntax

Do not copy `glab --help` into context. Run `glab <command> --help` for flags.

## MR title and description

Title/body SoT: `refs/ci/pr-mr-templates.md`. Default create flags: nested SKILL **Default MR ship**.

```bash
glab mr create --draft --target-branch BASE --fill --yes --squash-before-merge --remove-source-branch -t "..." -d "..."
glab mr update -t "..." -d "..."
glab mr update --target-branch BASE
glab mr update <iid> --ready
glab mr merge [<iid> | <branch>]
glab mr merge [<iid> | <branch>] --squash -y
```

Default ship create always includes `--draft` and `--target-branch` from `mr-add-preflight` `result.base_branch`.

**Merge / pull** (parent **s-ci** `--merge` \| `--smerge` \| `--pull` \| `--merge-pull` \| `--smerge-pull`; **rr-builder** hands off `*-pull` compounds only): full procedure [merge.md](merge.md). Summary:

| Flag | Merge | Squash | Wait pipeline on target | Local pull target |
|------|-------|--------|-------------------------|-------------------|
| `--pull` | — | — | — | yes |
| `--merge` | `glab mr merge <iid> -y` | — | — | — |
| `--smerge` | — | `glab mr merge <iid> --squash -y` | — | — |
| `--merge-pull` | default merge | — | `glab ci status` on target | yes |
| `--smerge-pull` | — | `--squash` | `glab ci status` on target | yes |

Mark ready when needed: `glab mr update <iid> --ready`. Target branch from MR metadata — never hardcode trunk. Not **`--pull-dependabot`** ([../../s-ci/refs/pull-dependabot.md](../../s-ci/refs/pull-dependabot.md)).

## Issues

```bash
glab issue create --repo OWNER/REPO -t "..." -d "..."
glab issue create -t "..." -d "..."
```

Use `--repo` when forge target ≠ cwd origin. Draft → approve → create: parent/nested **Issue create** steps — do not invent flags.

## Assignee and reviewer: append vs replace

`--assignee` and `--reviewer` prefix semantics (`glab mr update --help`):

- `+` — add
- `!` or `-` — remove
- (none) — **replace** the whole list

When posting review feedback, append the current user: `--reviewer +@me`.

## Notes vs inline threads

`glab mr note` is a general MR comment (no file/line). For diff-anchored threads, follow [inline-comments.md](inline-comments.md). Bulk resolve: `mr-skip-threads`.

## Failed jobs

Prefer `debug-pipeline` over hand-rolled `glab ci trace`. Retry: `glab ci retry JOB_ID`.
