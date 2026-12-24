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

**Files that stay** are under `docs/rr/tasks/`, or under `.ai/tasks/{feature_id|adhoc_id}/` for `--feature`/`--adhoc` in a project without `docs/rr/`. Reports about a whole slice are in `docs/rr/slices/{slice_id}/`. **Scratch** is `.ai/review/<runId>/`, `.ai/refactor/<runId>/` and `.ai/ux/`.

**Out of scope:** cutting or planning tasks and settling design decisions (`rr-planner`); squash, worktrees and pruning (**s-git**); its own forge commands (**s-ci**); rewriting the tone of a README. Where to go instead is listed under **Avoid when**.

## Actions

| id | outcome | pick when |
|----|---------|-----------|
| `feature` | One planned task: `rr-planner` plans it, then it is built up to task-validate (no slice-validate) | `--feature` / planned “implement feature X” |
| `adhoc` | The same for urgent work, with the same gates | `--adhoc` / urgent / unplanned / ship-now |
| `auto` | Orchestrate with `drive=auto` (default `scope=step`) | `--auto` / “full auto” / “chain without asking” |
| `manual` | Orchestrate with confirm before each execute | `--manual` / “confirm each stage” |
| `next` | Only the next stage | `--next` / “next stage only” |
| `step` | The current task-step, until step-validate passes, its report is on the PR branch and, when something was pushed, pr-validate passes. The last step of a task goes on to the end of the task, like `--task`, and both reports land on the branch. Exact boundary: `refs/slice-pipeline.md` Scope stop boundaries | `--step` / “one step” / “continue step” |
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

**What runs**

- **Orchestrate is the default.** Feature, adhoc, show and handoff need a flag or a clear request. A lane that you name never goes back into the pipeline by itself, and drive and scope do not change it.
- **Build only what was planned.** Every run that builds a slice first checks that its tasks are complete and were cut from the slice as it is now. If not, it stops before it changes anything and names the `rr-planner` command. You cannot confirm past this check, because code built on an outdated plan often has to be written again.
- **An open decision stops the task that needs it.** If a decision is due by the horizon of the next task and nobody has made it, the run names the decision and who decides, and stops. The builder does not pick an answer.
- **Only what the stage needs is loaded.** Build, for example, loads `s-coder` and `s-tester`; the other lane skills wait for their stage.
- **Small packs.** Each executor gets the slice brief, its task and only the sections that task cites. A script counts the tokens. If the pack is still too large after trimming, the run stops and asks for a smaller task or a shorter brief.

**How far a run goes**

- **No flags means `auto` × `step`.** The run takes the current task-step to the boundary in the table above, in this session. It does not stop halfway at `task_validate`.
- **`--next` alone asks first.** It is `manual` × `next`. `--auto --next` runs one stage without asking.
- **Manual never executes without a confirm.** You are asked before each stage. Under `--slice` the list of ready stages marks the next one **`(next)`**. Only `--auto` chains silently. Without a question tool the same options come as text.
- **`--feature` / `--adhoc` stop at task-validate.** They never reach slice-validate or delivered. The task goes to `docs/rr/tasks/`, or to `.ai/tasks/` in a project without `docs/rr/`. If its requirement is not in the docs, nothing is built. Urgency does not skip a gate.
- **A run picks itself up only after three kinds of stop:** the forge cannot be reached, checks are still running after half an hour, or a refactor needs one more clean pass. It tries again at most three times per task, and writes the count into `ledger.md` first, so a new session does not start at zero.
- **For any other stop, or after the third try, you decide:** continue after you fixed it, abort, or, under `--slice`, skip the task as long as it is not finished. When nobody can answer, the run stops. The next task starts from where the skipped one began. When the skipped task is taken up again, the run first merges what was finished meanwhile into its branch; a conflict in code stops it.

**Who does the work**

- **Task run** is the default for `auto` × `task`\|`slice`. One phase Task runs at a time: plan, build per unit, refactor, review, validate, pr-validate. All use the same working tree, never in parallel. Small phases can run in the parent session instead. The parent session owns the plan gate, the dirty-tree gate, ship and slice-validate. Cursor and stop boundary: `refs/task-run.md`.
- **Isolated step run** is for tasks that are planned step by step, also under `auto` × `task`\|`slice`. One `generalPurpose` Task per remaining step takes it from plan to step-validate, one after the other in the same working tree. The parent owns the plan gate, the dirty-tree gate, ship, **pr-validate**, task-validate and slice-validate. An `ok` from the executor does not mean that CI is green. Files left uncommitted after a Task stop the run; nothing is committed silently or carried to the next step.
- **`--feature` / `--adhoc` build in the main session.** Only the planning of the task runs in a `Task`.

**Branches and ship**

- **The branch is settled before the plan is written.** On `main`/`master` the plan stage creates `feat/{NNNN}-{step}-{short-desc}`. Under `drive: auto`, when HEAD is already a `feat/{NNNN}-*` branch of the same task, the next step branches off from there without a question, with `Ship.base: prior_open_pr`. On an unrelated branch you choose: stay, new from base, rename or abort. Other names are never invented. Under Task run a task has one branch, `feat/{NNNN}-{short-desc}`. `--feature`/`--adhoc` settle `feat/{NNNN}-{short-desc}` first and ask where it starts.
- **The plan has to be on the branch.** A new branch can start from a commit without the task, or without the work it depends on. The run checks this before it commits or builds, and offers to go back or to plan again. The next task of a slice starts from the previous task's branch while that PR is open, and from the updated base once it is merged. In manual mode you are asked first.
- **Ship is planned.** The **Ship** part of each step plan sets `branch`, `ship_after` and `base`. `never` means that the step does not ship and needs no PR. Any other step passes validate only with an open PR, which **s-ci** opens in the **ship** stage. The default base, `prior_open_pr`, stacks onto the open PR whose work is on the branch, and is the default branch when there is none.
- **`--auto` owns ship.** The planned push and the draft PR happen without a confirm, and fixes from pr-validate stay on the PR branch. It never force-pushes. It undrafts and merges only with **`--merge`** / **`--smerge`**, after pr-validate has passed, through **s-ci** `*-pull`. Merging never happens in the **ship** stage. `--manual` asks before the ship and before the merge.
- **The PR has to be clean.** After a push, the run goes on only when CI is clean. This is skipped when the step does not ship or its reports wait for the next ship. **s-ci** does the waiting and fixing. Rules: `refs/pr-validate.md`.
- **Delivered covers only the rest.** Ships in the middle of a slice are already done, so the run only points you to **s-ci** for what is not shipped yet. `--feature`/`--adhoc` do not use it.

**Checking the work**

- **Plan is not build.** The plan stage loads knowledge and edits no application source. The plan goes to `{NNNN}-{step}.plan.md`, with its **Verify hooks** as `- [ ]` checkboxes, so that build loads the plan of one step and not a long task file. Under Task run there is one plan, one refactor note and one review per task, and their names have no `-{step}`.
- **Refactor before review.** The files that the build touched are cleaned up first. The result is a short note, `{NNNN}-{step}.refactor.md`. `.ai/refactor/` is scratch only, and no `report.md` is needed there.
- **Review in the pipeline is always `--fix --all --endless`.** Its result is `{NNNN}-{step}.review.md`, with scratch files under `.ai/review/`. For a report without fixes, use `--review` without `--fix`. `--review --fix` loops as well, until everything is clear and one last probe finds nothing.
- **UI is checked by using it.** A `ui` task passes only after its Experience criteria were walked in the running app, and the whole slice is walked once more at the end. Without a browser the report says `not checked`. Tasks go on, but the slice is not delivered until you make it checkable, check it yourself, or accept the gap by name. It asks once per reason, not once per row. A task is not blamed for a state that a later task delivers.
- **You see it early.** An automatic run on a slice with a UI (not `--next`) shows you the first screen when it is built, and the slice before it closes. It does not wait for your answer. `--no-ux-checkpoint` turns this off.
- **Reports mark checkboxes.** Step, task and slice validate write a report with the plan and a verdict per item: `PASS`, `FAIL`, `N/A` or `NOT CHECKED`. An item that passes gets its `- [x]` under Verify in the plan or task.
- **Reports belong on the PR.** For a step or task that ships, a PASS is complete only when its reports, Verify marks and cursor are on the PR branch or carried to the next ship. Mechanics: `refs/task-validate.md` **Forge landing**.

## UX

### Invoke

`rr-builder` with one of these, or with no flag (`auto` × `step`):

- `--feature` / `--adhoc`
- `--auto|--manual` and/or `--next|--step|--task|--slice|--to <horizon>`
- `--show`
- `--coder|--tester|--security|--review|--refactor|--ux|--add-endless-test`

The lane skills are loaded by path.

### Intake

`refs/input-resolution.md` turns flags and plain requests into `payload.mode` (`orchestrate` \| `feature` \| `adhoc` \| `handoff` \| `show`), `drive` and `scope`, and where needed the feature or adhoc task, the lane or stage, and the review or test flags.

### Clarify

| Situation | What happens |
|-----------|--------------|
| The mode is unclear | One question: feature \| adhoc \| show \| orchestrate with drive and scope \| coder \| tester \| security \| review \| refactor \| ux |
| Manual | Confirm or edit the next stage. Under `--slice`, pick from the ready stages, with the next one marked **`(next)`**. Blocked ones are never offered |
| The slice, its `slice_id` or the wanted feature or adhoc task is missing | A question, or a stop |
| `rr-planner` has questions about a task | They are passed on to you |
| `--feature`/`--adhoc` on a branch that is not for this task | Where to start: `origin/main` \| `origin/master` \| current |
| Plan stage off `main`/`master` | Which branch: stay \| new from base \| rename \| abort. Not under `drive: auto` on a branch of the same task or slice, unless a branch of this very step has another name |
| `prior_open_pr` fits several PRs that are not one stack | Which one |

These stop with a one-line error: `--fix` with `--ci` under `--review`; `--endless` with `--ci`; `--feature`/`--adhoc` with each other, or with a lane or scope flag other than `--task <id>`; `--show` with a scope or lane flag; `--refactor` with another lane flag; two drive or two scope flags; a removed flag.

### Output

Each stage or lane skill writes its own files. The task files come from `rr-planner`, under `docs/rr/tasks/{slice_id}/` or `.ai/tasks/{feature_id|adhoc_id}/`. Review, refactor and validate put their reports next to them.

`ledger.md` has the stops, retries and answers of every task. **Ship** records `active_ship_branch` and `ship_base_branch` before it hands off to **s-ci**. `.ai/review/`, `.ai/refactor/` and the screenshots in `.ai/ux/` are scratch and are not committed.

### Close

A run stops at the end of its scope, when the slice is delivered, when the plan is not ready, at a hard stop or the dirty-tree gate, or when you decline. A handoff does not move the pipeline on.

When validate misses the PR of a step that ships, the order is: **ship** through **s-ci**, validate again, push the reports, then **pr-validate**. Under Isolated step run the executor returns `needs_ship`, and the parent does all of this before the next step starts. When slice validate passes, the slice is **delivered**: the run stops and points you to **s-ci** for what is not shipped yet. **s-ci** is also loaded after a review with `--ci`.

Every run ends with what happened per task, the decisions it took, what was not checked, and one next command.

## Constraints

- An explicit lane flag wins over the cursor
- A slice is built only with complete tasks that match it; otherwise the run stops and changes nothing
- `rr-planner` does not commit. Before building starts, every run puts the open files under `docs/rr/` into one docs commit on the task branch and tells you which branch has the plan. Files you staged elsewhere stay out of it. Under `--auto`, `--task` and `--slice` stop when other files are open too
- `--feature`/`--adhoc` never create `docs/rr/`. Nothing is built when `rr-planner` returns the task as blocked, or when it depends on tasks that are not built yet
- Isolated step run never uses parallel steps or `git worktree`
- `--show` does not commit; the next run that builds does. Its numbers come from demo events and are no KPI result
- Retries do not widen what a run may do: no force-push, no skipped hooks, no merge without `--merge` / `--smerge`
- Lane skills are loaded by path; you can also call them yourself (`/s-coder`, …)
- Manual `--slice` never offers **blocked** stages as runnable
- The **refactor** stage is skipped when no file of the MR was touched by the build (sets `step_refactor_done: true`)
- The **review** stage is a hard stop, with `step_review_done` unset, when it reaches its maximum of epochs without being clear, or when its review report is missing
- Requests that are only about planning → **rr-requirements** or **rr-planner**

## Notes

Layout: `refs/` (router, feature, adhoc, pipeline, validate, plan allowlist/schema, ship, run ledger, context pack, UX validate, show, executors/templates). The lane skills are siblings: `skills/s-coder/`, `skills/s-tester/`, `skills/s-security/`, `skills/s-review/`, `skills/s-refactor/`, `skills/s-ux/`, `skills/s-test-endless/`.
