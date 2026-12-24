# rr-builder

Builds a slice that `rr-planner` has planned. It works through the tasks under drive×scope (`--auto`\|`--manual` × `--next`\|`--step`\|`--task`\|`--slice`, or up to a horizon with `--to`). `--show` runs what is built so far and writes down what people say about it. With `--feature` (planned) or `--adhoc` (urgent) it takes a single task from request to validated code, and with a lane flag it hands off to one nested skill.

## Why

Execute needs one entry that owns the pipeline cursor (plan → build → refactor → review → validate → optional **ship** → **pr-validate** → delivered) without preloading every lane rubric, and without silently chaining past an explicit single-lane request or a `--next` intent. Done when the run loop stops (stage done-when, scope boundary, delivered, hard stop, or user decline), or the nested handoff skill finishes.

## What

Owns flag/NL normalization, **orchestrate vs feature vs adhoc vs show vs handoff** mode, the check that a plan is ready and current, the drive×scope run loop, the task branch of `--feature`/`--adhoc`, stage→load contracts, plan-stage **feature branch ensure** (`feat/{NNNN}-{step}-{short-desc}`; `feat/{NNNN}-{short-desc}` under Task run), plan **Ship** intent (`ship_after` / stacked `base`), and on-demand load of `s-coder`, `s-tester`, `s-security`, `s-review`, `s-refactor`, `s-ux`, or **s-ci** on **ship** / **pr-validate**. It also keeps the run ledger, measures what each task hands to its executors, and checks a UI by using it. **Durable** under `docs/rr/tasks/` or feature/adhoc `artifact_root` (`.ai/tasks/{feature_id|adhoc_id}/` when non-rr); reports about a whole slice are in `docs/rr/slices/{slice_id}/`. **Scratch:** `.ai/review/<runId>/`, `.ai/refactor/<runId>/`, `.ai/ux/`.

**Out of scope:** cutting or planning tasks and settling design decisions (`rr-planner`); squash/worktree/prune (those stay **s-git**); inventing forge CLI (those stay **s-ci**); README tone rewrites. Mis-invocation redirects live under **Avoid when** only.

## Actions

| id | outcome | pick when |
|----|---------|-----------|
| `feature` | One planned task: `rr-planner` plans it, then it is built up to task-validate (no slice-validate) | `--feature` / planned “implement feature X” |
| `adhoc` | The same for urgent work, with the same gates | `--adhoc` / urgent / unplanned / ship-now |
| `auto` | Orchestrate with `drive=auto` (default `scope=step`) | `--auto` / “full auto” / “chain without asking” |
| `manual` | Orchestrate with confirm before each execute | `--manual` / “confirm each stage” |
| `next` | Only cursor-next stage | `--next` / “next stage only” |
| `step` | Current task-step through step-validate PASS + forge landing + pr-validate when tip pushed; final step ≡ `--task` (both validate reports land on tip) — boundary SoT: `refs/slice-pipeline.md` Scope stop boundaries | `--step` / “one step” / “continue step” |
| `task` | Active task through task-validate PASS + forge landing + pr-validate when tip pushed | `--task` / “finish this task” |
| `slice` | Remaining stages until **delivered** | `--slice` / “finish the slice” (replaces retired `--full`) |
| `to` (flag) | The tasks of a slice up to one horizon, then stop. When that finishes the slice, it is also validated | `--to H1` / “build up to the dogfood” |
| `show` | Runs the app and the stories, takes screenshots, reads the events the demo sent, and asks for feedback. Writes `show-{n}.md`, builds nothing | `--show` / “show me what we have” |
| `merge` (flag) | After pr-validate PASS: **s-ci** `--merge-pull` or `--smerge-pull` (wait base CI + pull target) | `--merge` / `--smerge` / NL “merge when green” |
| `coder` | Production implement/refactor via s-coder | `--coder` / implement-only NL |
| `tester` | Test excellence via s-tester | `--tester` / test-primary flags |
| `security` | OWASP audit via s-security | `--security` without `--review` |
| `review` | Code, test and security assess, and UX when the diff changes the UI → report/fix/endless/ci via s-review | `--review` (+ nested review flags) |
| `refactor` | Fixed-point behavior-invariant coder-rule refactor via s-refactor | `--refactor` (+ optional `--scope`, `--max-epochs`, paths; `--epoch-cap` aliases `--max-epochs`) |
| `ux` | Journeys, UI structure, usability check or UI inventory via s-ux | `--ux` without `--review` (+ one of its modes, e.g. `--evaluate`) |
| `add_endless_test` | Coverage-first multi-epoch test loop via s-test-endless | `--add-endless-test` |

Defaults: orchestrate without drive/scope → `auto` × `step`. `--feature`/`--adhoc` → `auto` × forced `task` (allow `--manual`). Lone `--manual` → `scope=step`. Lone `--next` → `drive=manual`. Lone `--step`/`--task`/`--slice` → `drive=auto`. Explicit lane flags ignore drive/scope. `--feature` and `--adhoc` exclude each other, lane flags, `--show` and `--slice`/`--to`/`--next`/`--step`; `--task <id>` with them names a task that exists.

`--prepare` and `--intake` are now flags of `rr-planner`. Here they only print the new command and stop. So does `--full`, which is now `--slice`.

## When

### Use when

- Build, or resume building, a slice that has its tasks
- Take one planned or urgent change from request to validated code (`--feature`, `--adhoc`)
- Get a slice to a first horizon and look at it before the rest is built (`--to`, then `--show`)
- Unattended chain (`--auto`) or single cursor stage (`--next`)
- Implement, test, security-audit, or review a scoped change without full-slice orchestrate
- Need task/slice Goal·Verify / AC validation before ship
- Mid-slice or task-scoped PR via plan **Ship** → forge-miss on validate → **ship** → **s-ci** → re-validate

### Avoid when

- Cascade planning (exec-summary → PRD), or a new idea → **rr-requirements**
- The slice has no tasks, or they no longer match it → **rr-planner**
- You want a task planned but not built → **rr-planner** `--feature`
- Forge POST / pipeline debug without a builder ship or review-ci handoff → **s-ci** directly
- Local git only (rebase, worktree, squash) → **s-git** (plan-stage / `--feature`/`--adhoc` branch ensure is **not** this case)
- Docs humanization → **humanizer:humanizer**

## Philosophy

- **Orchestrate by default; feature / adhoc / handoff on explicit flag** — an explicit lane never silently re-enters orchestrate; drive/scope do not mutate handoff lanes
- **Build only what was planned** — every run that builds a slice first checks that its tasks are complete and were cut from the slice as it is now. If not, it stops before it changes anything and names the `rr-planner` command. You cannot confirm past this check, because code built on an outdated plan often has to be written again
- **An open decision stops the task that needs it** — if a decision is due by the horizon of the next task and nobody has made it, the run names the decision and who decides, and stops. The builder does not pick an answer
- **A run picks itself up only after three kinds of stop** — the forge cannot be reached, checks are still running after half an hour, or a refactor needs one more clean pass. It tries again at most three times per task, and writes the count into `ledger.md` first, so a new session does not start at zero. For anything else you decide: continue after you fixed it, abort, or skip the task as long as it is not finished. When nobody can answer, the run stops. The next task starts from where the skipped one began. When the skipped task is taken up again, the run first merges what was finished meanwhile into its branch; a conflict in code stops it
- **Small packs** — each executor gets the slice brief, its task and only the sections that task cites. A script counts the tokens. If the pack is still too large after trimming, the run stops and asks for a smaller task or a shorter brief
- **UI is checked by using it** — a `ui` task passes only after its Experience criteria were walked in the running app, and the whole slice is walked once more at the end. Without a browser the report says `not checked`. Tasks go on, but the slice is not delivered until you make it checkable, check it yourself, or accept the gap by name. It asks once per reason, not once per row. A task is not blamed for a state that a later task delivers
- **You see it early** — an automatic run on a slice with a UI (not `--next`) shows you the first screen when it is built, and the slice before it closes. It does not wait for your answer. `--no-ux-checkpoint` turns this off
- **Task run (`auto` × `task`\|`slice`, default)** — one sequential phase Task at a time (plan, build per unit, refactor, review, validate, pr-validate; same working tree, never parallel); parent owns plan gate / dirty-tree gate / ship / slice-validate; cursor and stop boundary are SoT in `refs/task-run.md`
- **Isolated step run (`auto` × `task`\|`slice`, step-granularity tasks)** — one sequential `generalPurpose` Task per remaining task-step (same working tree; no worktree; never parallel); parent owns plan gate / dirty-tree gate / ship / **pr-validate** / task-validate / slice-validate; executor owns plan→build→refactor→review→step-validate (`ok` ≠ CI green); dirty porcelain after a Task → hard-stop (no silent-commit; carry-to-next does not waive this cell)
- **`--feature` / `--adhoc` build in the main session** — only the planning of the task runs in a `Task`; the build is not in the isolation cell yet
- **Default auto × step** — no drive/scope flags chain the current task-step to step-validate PASS + forge landing + pr-validate when tip pushed (parent-inline); stop boundaries incl. the final-step `--step` ≡ `--task` equivalence are SoT-owned by `refs/slice-pipeline.md` **Scope stop boundaries** — do not park on `task_validate` and exit
- **Validate reports land on forge** — shippable step/task-validate PASS is incomplete until the sidecars (+ Verify/cursor) are on the tip or carried to the next ship; mechanics SoT: `refs/task-validate.md` **Forge landing**
- **PR validation after tip push** — do not advance past a landed open tip until CI is clean (or skip when never/carry-to-next); wait/fix via **s-ci**; SoT: `refs/pr-validate.md`
- **`--feature` / `--adhoc` stop at task-validate** — never slice-validate / delivered. The task goes to `docs/rr/tasks/`, or to `.ai/tasks/` in a project without `docs/rr/`. If its requirement is not in the docs, nothing is built. Urgency does not skip a gate
- **`--next` unchanged** — lone `--next` is still `manual` × `next`; `--auto --next` runs one stage without confirm
- **Manual never executes without confirm** — AskQuestion (or text fallback) before each stage; under `--slice` the ready list marks cursor stage **`(next)`**; silent chain only with `--auto`
- **Refactor before review** — clean build-touched scope first; orchestrate review is `--fix --all --endless`
- **One nested skill (or stage knowledge set) per stage turn** — never preload all lane skills
- **Plan ≠ build** — plan stage loads knowledge only; no application source edits; plan lands in `{NNNN}-{step}.plan.md` with **Verify hooks** as `- [ ]` checkboxes so build loads one step’s plan, not a bloated task body
- **`--auto` owns ship** — the planned push and draft-PR upsert run without a confirm, and pr-validate fix-pushes stay on the PR branch; force-push and undraft stay out unless **`--merge`** / **`--smerge`** (post–pr-validate PASS handoff to **s-ci** `*-pull`); merge never runs from **ship** or without merge flags; `--manual` still gates ship and confirms merge when `payload.merge` is set
- **Feature branch at plan start** — on `main`/`master`, create `feat/{NNNN}-{step}-{short-desc}` before writing the plan; under `drive: auto`, when HEAD is already `feat/{NNNN}-*` for the same task, create the next step `TARGET` from that tip **without** AskQuestion and default `Ship.base: prior_open_pr`; otherwise AskQuestion (stay / new from base / rename / abort) — never invent alternate names or defer to post-build; `--feature`/`--adhoc` settle `feat/{NNNN}-{short-desc}` first (origin AskQuestion)
- **The plan has to be on the branch** — a new branch can start from a commit without the task, or without the work it depends on. The run checks this before it commits or builds, and offers to go back or to plan again. The next task of a slice starts from the previous task's branch while that PR is open, and from the updated base once it is merged. In manual mode you are asked first
- **Ship is planned** — each step plan’s **Ship** sets `branch`, `ship_after`, `base`; `never` = non-shippable (no Forge/PR gate); shippable validate requires an open PR; forge open is **s-ci** via **ship** before that validate can PASS; `prior_open_pr`, the default, stacks onto the open PR whose work is on the branch, and uses the default branch when there is none
- **Refactor lean note** — orchestrate writes `{NNNN}-{step}.refactor.md`; `.ai/refactor/` is scratch only (no required `report.md`)
- **Review under orchestrate is `--fix --all --endless`** — terminal `{NNNN}-{step}.review.md`; scratch under `.ai/review/`; report-only review uses explicit `--review` without `--fix`; handoff `--fix` also forces endless until clear + residual probe
- Orchestrate **review** endless max-epochs without clear → hard stop (`step_review_done` unset)
- Orchestrate **review** success without task `{NNNN}-{step}.review.md` → hard stop (`step_review_done` unset)
- **Validate reports mark checkboxes** — step/task/slice validate persist reports with plan + a verdict per item (`PASS`, `FAIL`, `N/A`, `NOT CHECKED`); item PASS flips `- [x]` on plan/task Verify
- **Delivered → residual s-ci** — mid-slice ships already handed off; delivered only covers unshipped remainder (not used on `--feature`/`--adhoc`)

## UX

### Invoke

`rr-builder` with `--feature` / `--adhoc`, or `--auto|--manual` and/or `--next|--step|--task|--slice|--to <horizon>`, or no flag (defaults `auto` × `step`); or `--show`; or `--coder|--tester|--security|--review|--refactor|--ux|--add-endless-test`. Nested skills are path-loaded only.

### Intake

Normalize via input-resolution into `payload.mode` (`orchestrate` \| `feature` \| `adhoc` \| `handoff` \| `show`) + `drive`/`scope` + optional `feature`/`adhoc` / lane/stage (+ optional review/test payloads).

### Clarify

Ambiguous mode → AskQuestion once (feature \| adhoc \| show \| orchestrate drive×scope \| coder \| tester \| security \| review \| refactor \| ux). Manual → confirm/edit next stage, or ready-vs-blocked pick under `--slice` with cursor stage marked **`(next)`**. Missing kernel/`slice_id`/feature|adhoc intent → AskQuestion or stop. Questions that `rr-planner` has about a task are passed on to you. `--feature`/`--adhoc` off a task-dedicated branch → origin probe (`origin/main` \| `origin/master` \| current). Plan stage off `main`/`master` → feature-branch probe (stay \| new from base \| rename \| abort) **except** under `drive: auto` same-task tip-chain (silent `checkout -b` from prior `feat/{NNNN}-*`). Ship `prior_open_pr` with >1 candidate tip → AskQuestion. Incompatible `--fix` + `--ci` under `--review`, `--endless` + `--ci`, `--feature`/`--adhoc` + lane/scope flags or with each other, `--show` with a scope or lane flag, `--refactor` + another lane flag, dual drive/scope flags, or a removed flag → stop with one-line error.

### Output

Nested skill / stage owns artifacts; the task files come from `rr-planner`, under `docs/rr/tasks/{slice_id}/` or `.ai/tasks/{feature_id|adhoc_id}/`; orchestrate review/refactor/validate write task sidecars under the active root; `.ai/review/`, `.ai/refactor/` and the screenshots in `.ai/ux/` are scratch and not committed; validate reports include plan + a verdict per item; `ledger.md` has stops, retries and answers of every task; **ship** persists `active_ship_branch` / `ship_base_branch` then hands off **s-ci**.

### Close

Stop per drive×scope loop (stage done-when, scope boundary, delivered, plan not ready, hard stop, dirty-tree gate under Isolated step run, or decline). `--feature`/`--adhoc` stop at task-validate. Handoff does not auto-advance the pipeline. Shippable validate forge-miss → **ship** → **s-ci** → re-validate → forge landing push → **pr-validate**. Under Isolated step run, executor `needs_ship` → parent ship + inline re-validate + commit + pr-validate (when tip open) before the next step Task. Slice validate PASS → **delivered** → residual **s-ci** only. Every run ends with what happened per task, the decisions it took, what was not checked, and one next command. Load **s-ci** also after review `--ci`.

## Constraints

- Explicit lane flag wins over cursor; drive/scope ignored on handoff
- A slice is built only with complete tasks that match it; otherwise the run stops and changes nothing
- `rr-planner` does not commit. Before building starts, every run puts the open files under `docs/rr/` into one docs commit on the task branch and tells you which branch has the plan. Files you staged elsewhere stay out of it. Under `--auto`, `--task` and `--slice` stop when other files are open too
- `--feature`/`--adhoc` mutually exclusive; incompatible with lane flags, `--show` and with `--slice` / `--to` / `--next` / `--step`; never create `docs/rr/`; never advance past task-validate; nothing is built when `rr-planner` returns the task as blocked, or when it depends on tasks that are not built yet
- Isolated step run (`auto` × `task`\|`slice`): sequential step Tasks only; dirty-tree gate after each return; no parallel steps; no `git worktree`
- `--show` does not commit; the next run that builds does. Its numbers come from demo events and are no KPI result
- Retries do not widen what a run may do: no force-push, no skipped hooks, no merge without `--merge` / `--smerge`
- Lane skills are loaded by path; you can also call them yourself (`/s-coder`, …)
- `--fix` and `--ci` are mutually exclusive under `--review`
- Manual `--slice` never offers **blocked** stages as runnable
- `--refactor` is mutually exclusive with other lane flags (`one lane flag only`)
- Orchestrate **refactor** stage skips when MR ∩ **build-touched** scope is empty (sets `step_refactor_done: true`)
- Orchestrate **review** endless max-epochs without clear → hard stop (`step_review_done` unset)
- Orchestrate **review** success without task `{NNNN}-{step}.review.md` → hard stop (`step_review_done` unset)
- Requests that are only about planning → **rr-requirements** or **rr-planner**

## Notes

Layout: `refs/` (router, feature, adhoc, pipeline, validate, plan allowlist/schema, ship, run ledger, context pack, UX validate, show, executors/templates). The lane skills are siblings: `skills/s-coder/`, `skills/s-tester/`, `skills/s-security/`, `skills/s-review/`, `skills/s-refactor/`, `skills/s-ux/`, `skills/s-test-endless/`.

After Isolated step run / pr-validate redesign writes: shared write gates (static → reflect → pre-ship → write); recommend post-redesign re-audit on `skills/rr-builder/SKILL.md` and `refs/pr-validate.md` (do not treat prior audit FAILs as mandatory absorb list).
