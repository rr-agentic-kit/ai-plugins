# Fix routing (hub handoff)

**Audience:** **s-review** step 8 when **`outcome: fix`**.

## Inline execution

Parent session applies fixes.

| `lanes` includes | After assess + Challenge | **Read** next |
|------------------|--------------------------|---------------|
| `code` | yes | **s-coder** — apply CP findings inline; re-read principles as needed |
| `ux` | yes | **s-coder** — kept Criticals only, inline; which ones, and what stops the run: [ux-lane.md](ux-lane.md) § Fix |
| `test` | yes | **s-tester** — `generalPurpose` Tasks + `refs/executors/*` for write/fix when plan requires |
| `security` | — | report/ci only — no fix |

Multi-lane `--fix`: typically code, then ux, then test unless user requests test-only.

## Endless re-entry

When `endless: true` and [endless.md](endless.md) has not yet exited success:

1. Complete this fix pass for code/ux/test keeps.
2. Return to **s-review** assess + Challenge for the **next epoch** (new epoch-stamped assess stems).
3. Do **not** treat security keeps or an unchecked `ux` lane as fix work — they contribute to the `warnings` exit, not to another fix pass.

## Plan artifact

When fix scope is large, write **`REVIEW_DIR/fixing-plan.md`** (see [artifacts.md](artifacts.md)).

```markdown
# Fixing plan

| Step | Lane | Action | Status |
|------|------|--------|--------|
| 1 | code | <concrete change> | - [ ] |
| 2 | test | <concrete change> | - [ ] |
```

Checkbox states only: `- [ ]`, `- [executed]`, `- [verified]`.

## Worktrees

Destructive or parallel fix work: **`Read`** `skills/s-git/refs/worktree-lifecycle.md` and `skills/s-git/refs/safety.md`.

## `outcome: ci`

Not fix routing — **`Read`** `skills/s-ci/SKILL.md` after Challenge for inline POST.
