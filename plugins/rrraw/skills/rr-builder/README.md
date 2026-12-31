# rr-builder

Builds a slice that `rr-planner` has planned. It works through the tasks under drive×scope (`--auto`\|`--manual` × `--next`\|`--step`\|`--task`\|`--slice`, or up to a horizon with `--to`). `--show` runs what is built so far and writes down what people say about it. With `--feature` (planned) or `--adhoc` (urgent) it takes a single task from request to validated code, and with a lane flag it hands off to one nested skill.

## Why

Building needs one entry point that knows where a slice stands: plan, build, refactor, review, validate, an optional **ship**, **pr-validate**, delivered. This skill keeps that cursor. It loads the rules of a lane only when the lane is due, and it does not go on past what you asked for, be it a single lane or `--next`.

It is done when the run stops (a stage is done, the scope ends, the slice is delivered, a hard stop, or you decline), or when the one skill it handed off to is finished.

## What

It reads your flags or your request and picks a mode: **orchestrate, feature, adhoc, show or handoff**. In the modes that build, it does this:

- Checks that the plan is ready and current, then runs the loop over drive and scope
- Settles branches: the task branch of `--feature`/`--adhoc`, and at the plan stage the **feature branch** `feat/{NNNN}-{step}-{short-desc}` (`feat/{NNNN}-{short-desc}` under Task run)
- Writes the **Ship** part of each step plan (`ship_after`, stacked `base`)
- Loads `s-coder`, `s-tester`, `s-security`, `s-review`, `s-refactor` or `s-ux` when a stage needs it, and **s-ci** for **ship** and **pr-validate**
- Keeps the run ledger, measures what each task hands to its executors, and checks a UI by using it

**Durable artifacts** hold task plans, refactor/review/validate/UX/PR reports, and the run ledger; slice-level reports live alongside the slice kernel. Review, refactor, and UX screenshots stay in scratch and are never committed.

## Actions

| id | outcome | pick when |
|----|---------|-----------|
| `feature` | One planned task: `rr-planner` plans it, then it is built up to task-validate (no slice-validate) | `--feature` / planned “implement feature X” |
| `adhoc` | The same for urgent work, with the same gates | `--adhoc` / urgent / unplanned / ship-now |
| `auto` | Orchestrate with `drive=auto` (default `scope=step`) | `--auto` / “full auto” / “chain without asking” |
| `manual` | Orchestrate with confirm before each execute | `--manual` / “confirm each stage” |
| `next` | Only the next stage | `--next` / “next stage only” |
| `step` | The current task-step, until step-validate passes, its report is on the PR branch and, when something was pushed, pr-validate passes. The last step of a task goes on to the end of the task, like `--task`, and both reports land on the branch | `--step` / “one step” / “continue step” |
| `task` | The active task, until task-validate passes, its report is on the PR branch and, when something was pushed, pr-validate passes | `--task` / “finish this task” |
| `slice` | Remaining stages until **delivered** | `--slice` / “finish the slice” (replaces retired `--full`) |
| `to` (flag) | The tasks of a slice up to one horizon, then stop. When that finishes the slice, it is also validated | `--to H1` / “build up to the dogfood” |
| `show` | Runs the app and the stories, takes screenshots, reads the events the demo sent, and asks for feedback. Writes `show-{n}.md`, builds nothing | `--show` / “show me what we have” |
| `merge` (flag) | After pr-validate passes, **s-ci** merges with `--merge-pull` or `--smerge-pull`: it waits for the CI of the base and pulls the target | `--merge` / `--smerge` / NL “merge when green” |
| `coder` | Production implement/refactor via s-coder | `--coder` / implement-only NL |
| `tester` | Test excellence via s-tester | `--tester` / test-primary flags |
| `security` | OWASP audit via s-security | `--security` without `--review` |
| `review` | Code, test and security review through s-review, and UX when the diff changes the UI. Ends in a report, in fixes repeated until clear (`--fix`), or in comments on the PR/MR (`--ci`) | `--review` (+ nested review flags) |
| `refactor` | Refactor by the coder rules through s-refactor, without changing behavior, repeated until nothing is left | `--refactor` (+ optional `--scope`, `--max-epochs`, paths; `--epoch-cap` aliases `--max-epochs`) |
| `ux` | Journeys, UI structure, usability check or UI inventory via s-ux | `--ux` without `--review` (+ one of its modes, e.g. `--evaluate`) |
| `add_endless_test` | Coverage-first multi-epoch test loop via s-test-endless | `--add-endless-test` |

**Defaults**

| You give | You get |
|----------|---------|
| No drive or scope | `auto` × `step` |
| `--feature` / `--adhoc` | `auto` × `task`. The scope is fixed; `--manual` is allowed |
| Only `--manual` | `scope=step` |
| Only `--next` | `drive=manual` |
| Only `--step` / `--task` / `--slice` | `drive=auto` |
| A lane flag | Drive and scope are ignored |

`--feature` and `--adhoc` exclude each other, lane flags, `--show` and `--slice`/`--to`/`--next`/`--step`. `--task <id>` with them names a task that exists.

`--prepare` and `--intake` are now flags of `rr-planner`. Here they only print the new command and stop. So does `--full`, which is now `--slice`.

## When

### Use when

- Build, or resume building, a slice that has its tasks
- Take one planned or urgent change from request to validated code (`--feature`, `--adhoc`)
- Get a slice to a first horizon and look at it before the rest is built (`--to`, then `--show`)
- Run a chain unattended (`--auto`), or just the next stage (`--next`)
- Implement, test, security-audit or review a scoped change without running the whole slice
- Check a task or slice against its Goal, Verify items or AC before it ships
- Open a PR in the middle of a slice or for one task. The plan's **Ship** says so; validate notices that the PR is missing, **s-ci** opens it, and validate runs again

### Avoid when

- Cascade planning (exec-summary → PRD), or a new idea → **rr-requirements**
- The slice has no tasks, or they no longer match it → **rr-planner**
- You want a task planned but not built → **rr-planner** `--feature`
- Posting to the forge or debugging a pipeline, without a builder run that needs it → **s-ci** directly
- Local git only (rebase, worktree, squash) → **s-git**. The branches that this skill creates at the plan stage and for `--feature`/`--adhoc` are not this case
- Docs humanization → **humanizer:humanizer**

## Philosophy

- **Plan-gated and decision-gated:** Every slice run verifies tasks match the current slice and that no required decision is open before editing code; mismatches stop and route to `rr-planner`.
- **Progressive load and bounded packs:** Only the active stage's lane skill loads, and each executor receives a measured context pack (slice brief, active task, cited sections only).
- **Isolated execution with parent-owned gates:** Under `auto` × `task|slice`, each phase (Task run default) or step (Isolated step run) executes in a fresh Task; the parent enforces the plan gate, dirty-tree gate, ledger, and slice validation without reading source or diffs.
- **Planned ship and verified PRs:** Mid-slice shipping is declared in the plan (`ship_after`, stacked `base`), executed via **s-ci**, and followed by **pr-validate** until CI passes; merging is strictly opt-in (`--merge`/`--smerge`) after CI passes.
- **UI checked by running it:** `ui` tasks and slices with a UI are walked in the running app before passing, with non-blocking preview checkpoints in automatic runs unless disabled.
- **Bounded auto-resume:** Only transient stops (unreachable forge, pending CI timeout, partial refactor) retry automatically (max 3 per task, persisted in the ledger); all other stops escalate to the user.

## UX

### Invoke

Call `rr-builder` with no flags (`auto` × `step`), a drive/scope/horizon flag, `--feature`/`--adhoc`, `--show`, or a single specialist lane flag.

### Intake

Flags and natural language normalize into one mode (`orchestrate`, `feature`, `adhoc`, `handoff`, or `show`), drive/scope, and lane parameters; conflicting or removed flags stop with one line.

### Clarify

Uses AskQuestion (with text-mode fallback) only for ambiguous mode, missing slice/intent, manual stage confirmation, planner questions, or branch/PR disambiguation.

### Output

Writes durable plan, refactor, review, validate, UX, PR-validate, and ledger artifacts beside the task or slice; scratch artifacts stay uncommitted.

### Close

Stops cleanly at the scope boundary, delivered residual (**s-ci** handoff), hard stop, or user decline, summarizing per-task status, decisions taken, unchecked items, and one next command.

## Constraints

- An explicit lane flag wins over the cursor
- A slice is built only with complete tasks that match it; otherwise the run stops and changes nothing
- `rr-planner` does not commit; before building starts, open planning files are committed onto the task branch while other staged files stay out
- `--feature`/`--adhoc` never create the slice planning tree and stop without code when the task is blocked or waits on unfinished tasks
- Isolated execution never runs parallel build units/steps or `git worktree`
- `--show` does not commit; its numbers come from demo events and are not a KPI result
- Retries never widen permissions: no force-push, no skipped hooks, no merge without `--merge` / `--smerge`
- Manual `--slice` never offers **blocked** stages as runnable
- **Refactor** skips when no MR file was touched by build; **review** hard-stops if it hits max epochs without clearing
- Planning-only requests route to **rr-requirements** or **rr-planner**

## Notes

- **Ref layout:** `refs/` (`input-resolution.md`, `routing.md`, `feature.md`, `adhoc.md`, `slice-pipeline.md`, `stage-contracts.md`, `isolated-step-run.md`, `task-run.md`, `plan-knowledge.md`, `plan-schema.md`, `feature-branch.md`, `ship.md`, `task-validate.md`, `pr-validate.md`, `slice-validate.md`, `ux-validate.md`, `run-ledger.md`, `context-pack.md`, `show.md`, `anti-overlap.md`, `executors/`, `templates/`).
- **Artifact paths:** Durable task files under `docs/rr/tasks/{slice_id}/` (or `.ai/tasks/{feature_id|adhoc_id}/` without `docs/rr/`); slice reports under `docs/rr/slices/{slice_id}/`; scratch under `.ai/review/<runId>/`, `.ai/refactor/<runId>/`, and `.ai/ux/`.
- **Sibling lane skills:** `skills/s-coder/`, `skills/s-tester/`, `skills/s-security/`, `skills/s-review/`, `skills/s-refactor/`, `skills/s-ux/`, `skills/s-test-endless/`.
