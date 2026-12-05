# Shared skill parameters (meanings)

**Audience:** Every rrraw skill that accepts shared flags. **Meanings only** — each adopter declares its own defaults in `refs/params.md` or `refs/input-resolution.md` (Declared defaults block).

**Composition:** `--auto-learn` ≡ `--auto` + `--learn` (context-eng-hero only for `--learn`). Standalone `--auto` never implies learn.

**Cross-ref:** Autonomy behavior → [`auto-policy.md`](auto-policy.md). Commit/push/hooks → `skills/s-git/refs/commit.md`.

## Flag dictionary

| Flag | Meaning |
|------|---------|
| `--auto` | Autonomy on: skip approvals; resolve to the skill’s safe defaults except always-escalate floor and user-gated topics |
| `--manual` | Autonomy off: confirm each material step; escalate more loosely (ask more) |
| `--commit` | After successful work, commit via **s-git** commit protocol |
| `--push` | Push tip after commit (implies `--commit` when dirty work remains) |
| `--fix` | Apply remediations; *what* is fixed is skill-local (**s-git:** hook errors; **s-review:** lane findings; **s-ci:** `--fix --pr` / `--fix --sonar`; …) |
| `--skip-hooks` | Explicit allow for `git commit --no-verify` (never assumed on) |
| `--dry-run` | Plan/show only; no write/commit/push |
| `--max-epochs N` | Cap fix/validate loops (positive integer) |
| `--learn` | CE only: learn action (no autonomy change alone) |
| `--auto-learn` | Alias of `--auto --learn` (CE only) |

## Effective value model

```yaml
# Declared defaults (required shape in every adopter)
defaults:
  auto: true | false      # if true, --manual overrides; if false, --auto overrides
  commit: true | false
  push: true | false
  fix: true | false
  skip_hooks: false       # always false unless user passes --skip-hooks
  dry_run: false
  max_epochs: <n> | null
```

Effective value = declared default, flipped only by an explicit user flag (or documented `--no-*` where the skill supports opt-out).

## Not shared (skill-local)

- Drive scope: `--next` \| `--step` \| `--task` \| `--slice` (**rr-builder** orchestrate; maps to `payload.drive` / `payload.scope` — not the same token as `--auto` autonomy)
- Lanes: `--review --code` \| `--test` \| …
- Forge shapes: `--fix --pr`, `--fix --sonar`, `--draft`, `--create-pr`, …
- Tester action verbs: `--fix-broken-tests`, etc.
- Planning delivery: `question_mode: ask` \| `text` \| `adaptive` (channel selection only; **not** autonomy)

## Retired / aliases

| Legacy | Resolution |
|--------|------------|
| `--epoch-cap N` | Alias of `--max-epochs N` on **s-refactor** only |
| `question_mode: auto` | Rename to `adaptive` (planner/discovery persisted prefs) |
| `--full` (builder scope) | `use --slice` |