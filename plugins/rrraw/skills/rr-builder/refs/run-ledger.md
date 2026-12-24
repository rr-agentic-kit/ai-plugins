# Run ledger

**Owner:** `{artifact_root}/ledger.md`; which stops a run may repeat by itself, and which ones a person has to answer; what a run prints at its end.

**Load when:** Every run that builds, `--feature` and `--adhoc` included. Not with `--show`, and not on a lane handoff.

**Does not:** Say whether a task is closed (`skills/s-prepare/refs/task-template.md` § State of a task), or where it goes on (the cursor in `{NNNN}.md`). It is a log: when it differs from them, they win.

## File

Default: `docs/rr/tasks/{slice_id}/ledger.md`. Only the parent writes it, never an executor. One `##` block per unit, updated in place. A unit is one task, or `slice-validate`.

```markdown
# Ledger: slice-001

## 0002

- status: running
- branch: feat/0002-guest-pays
- stage: pr_validate
- stop: recoverable: forge_down
- resumes: 2/3
- pr: #41
- not checked: Experience (no browser in this session)
- decisions: card errors shown inline (default, dec-021); 2027-01-12 Ana: continue, the runner is back
- follow-ups: none
```

| Line | Value |
|------|-------|
| `status` | `running` \| `done` \| `stopped` \| `skipped` \| `aborted` |
| `branch` | The settled branch; `none` before there is one |
| `stage` | The `builder_stage` it is in |
| `stop` | `none`, `recoverable: <cause>` or `terminal: <reason>` |
| `resumes` | `n/3`. § Auto-resume |
| `pr` | Number or URL, with `merged` when this run merged it; `none` |
| `not checked` | The rows of the validate report with their reason; `none` |
| `decisions` | Defaults that were taken, with their `dec-NNN` when there is one, and each answer with date and name; `none` |
| `follow-ups` | What somebody has to look at later; `none` |

**Write it** at unit start (after § Branch and plan of [slice-pipeline.md](slice-pipeline.md)), **before** each auto-resume, at each stop, at each answer, and at unit end. Take `decisions:` and `not checked:` from what the executors return.

**Commit it** as [task-run.md](task-run.md) § Parent-owned edits says, in one commit with the summary mirror when both change. No push of its own: it goes out with the next landing, and the closing commit of [pr-validate.md](pr-validate.md) may carry it.

**Reading a block:** `running` although the task is closed and its PR does not wait ([slice-pipeline.md](slice-pipeline.md) § Cursor algorithm) → write `done`. `stopped`, `aborted` or `skipped` → this run takes the unit up again: `running`, `resumes` unchanged.

A run that ends at the boundary of `--next` or `--step` leaves `running`: the task goes on in the next run.

**Before the branch:** a stop at the plan gate has no block, because that gate writes nothing. One at the decision gate gets a block only when HEAD is a task branch of this slice; else it is only printed.

**Git ignores the folder** (`.ai/tasks/` in a project without `docs/rr/`) → the ledger stays uncommitted, and everything here still holds.

## Recoverable

Three causes. Nothing else is recoverable, also when you are not sure.

| Cause | When |
|-------|------|
| `forge_down` | Forge or network cannot be reached: timeout, DNS, 5xx, rate limit |
| `pipeline_pending` | The wall timeout of [pr-validate.md](pr-validate.md) passed while checks were still running |
| `refactor_partial` | **s-refactor** ended `partial` with `confirmation_pending` and `remaining_fix: 0` (`skills/s-refactor/refs/artifacts.md` § Terminal convergence) |

**Terminal**, among others: 401, 403 (unless it names a rate limit) or a missing login; missing approval; branch protection; merge conflict; failing checks; a failing hook; dirty tree; epoch cap; plan gate; decision gate; a context pack that is too large or was not measured; validate FAIL; an executor that returned `failed`; a Critical UX finding.

## Auto-resume

At most 3 per unit, all causes and stages together.

1. **count** — Read `resumes` in the block of the unit, on its branch after § Branch and plan. No block → 0. A block without a readable count, and the unit has started → 3. A new session or a new call does not set it back. Done: n is known.
2. **decide** — n is 3 → the stop is terminal. `drive: manual` → ask instead: again, or stop. Done: resume, or § Terminal.
3. **record** — Write `resumes: n+1/3` with the cause, and commit. Done: it is in a commit, or on disk when git ignores it.
4. **wait** — 1, 5, then 15 minutes, with the timer of the host or a background `sleep`. `refactor_partial` does not wait. Done: time is up.
5. **look** — After `forge_down`, ask the forge first whether the push, the PR or the merge already happened, and go on from there. Never open a second PR, never merge twice. Done: known what is left.
6. **again** — Run the same stage once more. Done: it passed, or the next stop is at step 1.

A resume permits nothing new: no force-push, no `--no-verify`, no skip token beyond the closing-commit rule, no `--admin`, no weaker check, no merge unless `payload.merge` is set and pr-validate allows it now. No stage gets new epochs: pr-validate goes on counting from its report.

**`refactor_partial`:** run **s-refactor** on the same scope with `epoch_cap: 2`; two clean assessments finish it. Every other `partial` keeps its lean note, and the run goes on to review.

## Terminal

Write `stop: terminal: <reason>` (not at the plan gate), then ask once (Delivery channels of SKILL.md), with the reason and the route or fix that resolves it:

| Answer | Do |
|--------|----|
| **Continue after I intervene** | Log it with date and name, set `resumes: 0/3`. Run the plan gate and the stage again |
| **Abort** | `aborted`. § Finish |
| **Skip** — only `scope: slice`, and not at the plan gate or for `slice-validate` | § Skip a task |
| Nobody can answer | `stopped`. § Finish. Do not pick for the user, and do not skip |

### Skip a task

1. The tree has to be clean. Open work → ask to commit it on its branch; never discard it.
2. Write `skipped`. Tasks that depend on it wait.
3. Go on with the next row whose dependencies are all closed and that was not skipped in this run. None → § Finish. Its branch starts from the base of the skipped one, not from its HEAD ([feature-branch.md](feature-branch.md) § Task-run branch).

While a task is skipped, slice-validate does not run. A later run takes it up again.

## Travelling

The run moves to a branch that was not made from the old HEAD: the previous PR is merged, a task was skipped, or the task already has a branch. What the parent wrote after the last push is missing there. List it on the new branch:

```bash
git diff --name-only HEAD {old branch} -- docs/rr/tasks/{slice_id}/ledger.md 'docs/rr/slices/{slice_id}/show-*.md' docs/rr/slices/{slice_id}/ux-validate.md docs/rr/slices/{slice_id}/validate.md
```

- Only on the old branch → `git checkout {old branch} -- {path}`.
- On both → keep what each side has. In the ledger, the block of this branch's own task stays, every other block comes from the old branch. A show file keeps the marks and bullets of both.
- Only on the new branch → leave it.

§ Branch and plan step 3 commits them. They are no part of the plan: its step 1 does not compare them. One of these files is open and git refuses the switch → copy it to `.ai/`, `git checkout -- {path}`, switch, and work the copy in. Do this with these files only.

## Finish

At every end of a run, whatever ended it, print:

- the blocks of the units of this run;
- every decision in them, with its `dec-NNN` when there is one, and the ids that were not in `decisions.yaml`;
- every not-checked row, and what is needed to check it;
- the open Major findings of the `ux-validate.md` reports, with their `due`;
- docs commits that are on no pushed branch (`git log --oneline --branches --not --remotes -- docs/rr`), and files left open on the base;
- one Next Up, the first row that fits:

| State | Next Up |
|-------|---------|
| A stop named a route | That route |
| A stop without one | `rr-builder` with the same flags |
| The newest show file has feedback without a mark | `rr-planner --replan` |
| `--to` boundary | [slice-pipeline.md](slice-pipeline.md) § Horizon limit |
| Tasks are left | `rr-builder` with the same flags |
| Delivered | **s-ci** for what is not shipped; all shipped → nothing |

## Done-when

- Each unit of the run has a block that says how it ended
- No resume without a count committed before it
- § Finish printed, with one Next Up
