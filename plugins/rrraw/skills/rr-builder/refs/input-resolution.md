# rr-builder input resolution

**Audience:** Every `rr-builder` invocation. Normalize before orchestrate, feature, adhoc, show, or handoff.

Shared flag meanings: `refs/shared/params.md` · Autonomy: `refs/shared/auto-policy.md`. Commits: **Read** `skills/s-git/refs/commit.md` whenever **effective `commit`** for executors or parent-owned commits.

## Removed flags

Check this before anything else. One of these flags stops the run, whatever other flags are there: nothing is read or written, and no other skill is started. Print the line and repeat what the new command accepts, nothing else: the slice with either, `--task <id>` with `--prepare`, the idea with `--intake`. Other flags, such as `--coder`, are left out.

| Flag | Line |
|------|------|
| `--prepare` | `--prepare moved: run rr-planner --prepare` |
| `--intake` | `--intake moved: run rr-planner --intake` |
| `--full` | `use --slice` |

Example: `rr-builder --prepare --task 23` → `--prepare moved: run rr-planner --prepare --task 23`. No alias. For `--prepare` and `--intake`, a request in words gets the same line (§ Natural language).

## Declared defaults (orchestrate / feature / adhoc)

```yaml
defaults:
  auto: true        # orchestrate ≡ drive: auto; --manual overrides
  commit: true      # executors + parent docs commits
  push: true        # ship + pr-validate under effective auto (via s-ci)
  fix: true         # review stage forces fix; nested handoffs respect child defaults
  skip_hooks: false
  dry_run: false
  max_epochs: 5
  merge: null        # pr-validate: hand off s-ci *-pull after CI PASS (--merge|--smerge)
```

**`payload.drive`:** `auto` \| `manual` is the orchestrate autonomy axis (not a separate `--commit` flag). Map `drive: auto` → **effective `auto: true`** for `refs/shared/auto-policy.md`.

## Safe defaults (effective `auto`)

| Situation | Resolve to |
|-----------|------------|
| Auto review stage | `outcome: fix`, `lanes: all`, `endless: true`, `max_epochs: 5` |
| Planned ship when validate forge-miss | Hand off **s-ci** per [ship.md](ship.md) (no AskQuestion) |
| Orchestrate default drive×scope | `auto` × `step` |
| Feature/adhoc after **rr-planner** returned `ready` | `auto` × forced `task` |

## Manual ask posture

AskQuestion before each stage when `drive: manual`; lane/mode ambiguity once; feature/adhoc intent missing.

## Modes

| Mode | Trigger | Behavior |
|------|---------|----------|
| **Feature** | `--feature` (or NL planned implement) | **rr-planner** plans the task, then run `drive` × `scope=task` until task-validate ([feature.md](feature.md)); hard stop — no slice-validate/delivered. The planner refuses when rr stages 2–4 FAIL |
| **Adhoc** | `--adhoc` (or NL urgent/unplanned implement) | The same via [adhoc.md](adhoc.md); same gates |
| **Orchestrate** | `--auto` / `--manual` / `--next` / `--step` / `--task` / `--slice` / `--to`, or **no** explicit lane/`--feature`/`--adhoc`/`--show` flag | Resolve slice/task cursor → run drive×scope loop ([slice-pipeline.md](slice-pipeline.md)) |
| **Handoff** | `--coder` \| `--tester` \| `--security` \| `--review` \| `--refactor` \| `--ux` \| `--add-endless-test` | Classify → load **one** nested skill → stop at its done-when (no pipeline advance beyond that skill) |
| **Show** | `--show` | Run what is built, write `show-{n}.md`, ask for feedback ([show.md](show.md)). Builds nothing |

**Explicit lane flag wins** over drive/scope flags and over `builder_stage` / cursor. When handoff wins, ignore `drive` / `scope` / `to` (omit from payload or one-line note: drive/scope ignored for handoff). **`--feature` / `--adhoc` win** over bare orchestrate defaults; mutually exclusive with each other; incompatible with lane flags, `--show` and with `--slice` / `--to` / `--next` / `--step`. `--task <id>` is allowed with them and names an existing task. NL: planned feature/PRD id → `--feature`; urgent/unplanned/interrupt → `--adhoc`.

## Top-level flags

| Signal | Mode | `payload.mode` | `payload.lane` / stage |
|--------|------|----------------|------------------------|
| `--feature` | feature | `feature` | one planned task: plan through **rr-planner**, then run; see Feature mode below |
| `--adhoc` | adhoc | `adhoc` | one urgent task, the same way; see Adhoc mode below |
| `--show` | show | `show` | none; the slice as in orchestrate |
| Drive/scope flags and/or no lane/`--feature`/`--adhoc`/`--show` flag | orchestrate | `orchestrate` | resolve `builder_stage` via cursor |
| `--coder` | handoff | `handoff` | `coder` |
| `--tester` | handoff | `handoff` | `tester` |
| `--security` (without `--review`) | handoff | `handoff` | `security` |
| `--review` | handoff | `handoff` | `review` (+ nested review flags) |
| `--refactor` | handoff | `handoff` | `refactor` |
| `--ux` (without `--review`) | handoff | `handoff` | `ux` (+ the flags of **s-ux**) |
| `--add-endless-test` | handoff | `handoff` | `add_endless_test` |

### Process flags (orchestrate / feature / adhoc)

Builder-local — **not** in shared `refs/shared/params.md`.

| Flag | Field | Values |
|------|-------|--------|
| `--merge` | `payload.merge` | `{ method: default, pull: true, wait_base_ci: true }` — after **pr-validate** PASS, hand off **s-ci** with **`--merge-pull`** ([pr-validate.md](pr-validate.md) **Merge (opt-in)**). Default `null`. No `--no-merge` (opt-in only). |
| `--smerge` | `payload.merge` | `{ method: squash, pull: true, wait_base_ci: true }` — hand off **`--smerge-pull`**. Mutually exclusive with `--merge`. |
| `--no-ux-checkpoint` | `payload.ux_checkpoint` | `false`; default `true`. No preview checkpoints ([show.md](show.md) § Preview checkpoints). Checks nothing less: ux-validate still runs. Without effect where there are none |

**Conversion (hard):** builder never passes bare `--merge` / `--smerge` to **s-ci** — always emit `--merge-pull` / `--smerge-pull`. Ignored when pr-validate is skipped (`ship_after: never`, carry-to-next, no open PR). Ignored on lane **handoff**.

### Feature mode (`--feature`)

Top-level path (not a lane handoff). Procedure SoT: [feature.md](feature.md).

| Rule | Detail |
|------|--------|
| Drive | Default `auto`; allow `--manual` only among drive/scope flags |
| Scope | Forced `task` — reject `--slice` / `--to` / `--next` / `--step` with one-line stop |
| Lanes | Incompatible with any lane flag → stop: `feature incompatible with lane flags` |
| Intent | Missing title/desc and no `--task <id>` → one AskQuestion or stop |
| Planning | **rr-planner** checks stages 2–4, mints and details. It returns `blocked`, or a task that waits for others → ask or stop, build nothing |
| Payload | `payload.feature`, filled from the return block of **rr-planner**; `branch` and `base` after branch ensure |

```yaml
feature:
  title: string              # or desc from NL
  task_id: null | string     # from --task, else from the planner; zero-padded NNNN
  project_kind: rr | non_rr  # docs/rr/ present → rr
  artifact_root: string      # docs/rr/tasks/{slice_id}/ | .ai/tasks/{feature_id}/
  slice_id: null | string    # rr + open slice only
  inputs_sum: null | string  # rr only; compared again after branch ensure
  feature_id: null | string  # non_rr dir stem
  branch: string             # feat/{NNNN}-{short-desc} when created/settled
  base: string               # origin/main | origin/master | current branch name
  state: not_started | started | closed
  waits_for: []              # tasks to build first
  more_tasks: []             # planned with it, not built in this run
  assumed: []                # for the close
  slice_findings: []         # for the close
  # status, blocked_by, questions, next_up: read once, feature.md step 2
```

### Adhoc mode (`--adhoc`)

Same runner as feature: [adhoc.md](adhoc.md) → [feature.md](feature.md).

| Rule | Detail |
|------|--------|
| Drive / scope / lanes / intent / planning | Same matrix as Feature mode (`adhoc incompatible with lane flags`) |
| Payload | `payload.adhoc` (same shape as `feature`, with `adhoc_id` instead of `feature_id`) |

### Drive × scope (orchestrate only)


| Flag | Field | Values |
|------|-------|--------|
| `--auto` \| `--manual` | `payload.drive` | `auto` \| `manual` |
| `--next` \| `--step` \| `--task` \| `--slice` | `payload.scope` | `next` \| `step` \| `task` \| `slice` |

**Defaults:**

| Invocation | `drive` | `scope` |
|------------|---------|---------|
| Orchestrate with neither drive nor scope | `auto` | `step` |
| `--to <horizon>` | `auto`, or `manual` with `--manual` | `slice` |
| Lone `--manual` | `manual` | `step` |
| Lone `--auto` | `auto` | `step` |
| Lone `--next` | `manual` | `next` |
| Lone `--step` / `--task` / `--slice` | `auto` | as stated |
| `--auto --next` | `auto` | `next` |
| Both axes otherwise | as stated | as stated |

Conflicting pairs (`--auto` + `--manual`, or any two of `--next` \| `--step` \| `--task` \| `--slice`) → stop: `one drive flag` / `one scope flag`.

**Horizon (`--to <horizon>`):** a limit on `scope: slice`, `payload.to: H1`. Alone it means `--slice`; together with `--slice` it is fine. With `--next`, `--step` or `--task` → stop: `one scope flag`. Without a value, or with one that is not a horizon of the slice's posture → stop and list them; no posture on record → stop and name `--slice`. What it does: [slice-pipeline.md](slice-pipeline.md) § Horizon limit.

**`--show`** runs alone: with a scope flag, `--to`, `--feature`, `--adhoc` or a lane flag → stop: `--show builds nothing; run it alone`. Drive flags, `--merge`, `--smerge` and `--no-ux-checkpoint` have no effect on it.

**Task target (`--task <id>`):** a number or zero-padded id right after `--task` (`--task 23`, `--task 0023`) is a **cursor target**, not a second scope flag: set `payload.task_id` (zero-padded, 4 digits) and resolve it to `{artifact_root}/{NNNN}.md`. Unknown id → one-line stop. `--task` with no id keeps the cursor's active task. With `--feature` / `--adhoc` it names the existing task that **rr-planner** checks or completes. Under a handoff lane the id is a **target selector** for that lane — pass it through; drive/scope are still ignored.

**Drive × scope behavior** (execution SoT: [slice-pipeline.md](slice-pipeline.md)):

| | `--next` | `--step` | `--task` | `--slice` |
|---|----------|----------|----------|-----------|
| **`--auto`** | Run cursor-next stage; stop when its done-when met | Chain until step boundary: non-final → step-validate PASS; **final** step (or cursor on `task_validate`) → task-validate PASS ≡ `--task` for that run | **Task run** ([task-run.md](task-run.md)), or **Isolated step run** for step-granularity tasks ([slice-pipeline.md](slice-pipeline.md)), until task-validate PASS | Same loop per task, then parent validate until **delivered** or hard stop |
| **`--manual`** | Present next stage; wait for confirm/edit; execute that one | Same step boundary (incl. last-step ≡ task); AskQuestion before each stage | Same task boundary; AskQuestion before each stage | Ready vs **blocked**; mark cursor **`(next)`**; AskQuestion among ready; re-list until boundary / decline / hard stop |

**Breaking:** no compat aliases for retired top-level review-only entry flags (`--code` / `--test` / `--all` / `--fix` / `--ci` as sole top-level router). Those nested flags apply **under `--review`** only (or via auto review stage). Multiple explicit lane flags → stop: `one lane flag only`. `--review --security` is one, and so is `--review --ux`: a review flag.

## Review flags (under `--review` or auto review stage)

Parse into `payload.review` when `lane: review` **or** when orchestrate stage is **review** (builder forces `--fix --all --endless`):

```yaml
lanes: [code, test, security]   # default --all (also when --fix / report-only with no lane flags); s-review adds ux for a UI diff, --ux asks for it
outcome: report | fix | ci        # --fix | --ci; auto review stage forces fix
endless: false | true             # forced true when outcome: fix (--fix or auto); --endless alone still forces fix
max_epochs: 5                     # --max-epochs; default 5 when endless
scope: MR | all                   # --scope MR|PR|all|full
base: null                        # --base <branch>; overrides base detection
paths: []                         # optional positional narrowers
```

Rules mirror `skills/s-review/refs/params.md`. Incompatible `--fix` + `--ci` → stop with one-line error. `--endless` + `--ci` → stop. `--endless` without `--fix` under handoff → stop or force `outcome: fix`. **Handoff `--fix` forces `endless: true`** (same as auto) — do not run single-shot fix-then-exit.

**Auto review stage:** ignore report-only omission — set `outcome: fix`, the lanes of `--all`, `endless: true`, `max_epochs: 5` (or parsed `--max-epochs`).

## Tester flags (under `--tester` handoff)

When `lane: tester`, pass through normalized flags per `skills/s-tester/refs/input-resolution.md`. Parent does not re-parse the test conflict matrix.

## Endless test flags (under `--add-endless-test` handoff)

When `lane: add_endless_test`, normalize per `skills/s-test-endless/refs/input-resolution.md` into `payload.endless_test`. Parent does not run the orchestration loop — hand off to **s-test-endless** only. Drive/scope ignored.

## Refactor flags (under `--refactor` handoff)

When `lane: refactor`, normalize per `skills/s-refactor/refs/input-resolution.md` into `payload.refactor`. Parent does not run the epoch loop — hand off to **s-refactor** only. Drive/scope ignored.

## UX flags (under `--ux` handoff)

When `lane: ux`, pass everything else through to `skills/s-ux/SKILL.md` § Modes: `--slice <slice_id>` and `--scope` are its flags there, not ours. What to do with its report: [routing.md](routing.md) § Handoff load table.

### Lane from words

| NL pattern | Lane |
|------------|------|
| "check the usability of this screen", "is this accessible" | `ux` handoff with `--evaluate` |
| "refactor my MR", "behavior-invariant refactor", "clean up god methods on this branch" | `refactor` handoff when clearly refactor-only |

## Plan / slice path

| Input | Payload |
|-------|---------|
| Explicit `slice.yaml` / kernel path | `payload.slice.kernel_path` |
| `docs/plans/*.md` with implement intent | `payload.plan_path` (orchestrate still prefers task tree under `docs/rr/tasks/`) |
| Area dir (`docs/rr/{track}/business` or `…/requirements`) only, no implement intent | `OUT_OF_SCOPE` → **rr-requirements** |

## Natural language (no lane flag → orchestrate, feature, or adhoc)

Decide by the words alone. Read nothing for it.

| Pattern | Effect |
|---------|--------|
| "intake", "idea for X, plan it" | § Removed flags, `--intake` line |
| "add this requirement", "coverage check", "idea for X" without a word about planning or building | Stop → `rr-requirements --intake` |
| "build X", "implement feature X", "implement planned feature", PRD/requirement id | `mode: feature`. Its planner refuses when the docs are missing |
| "urgent", "unplanned", "interrupt", "ship this now", "implement this adhoc", "ad-hoc task" | `mode: adhoc`; the same gates |
| "ad-hoc feature" (legacy phrasing) | Urgency words → `adhoc`, else `feature` |
| "build up to H1", "up to the dogfood", "until the canary" (a horizon of `refs/planning/decision-horizons.md`) | `mode: orchestrate`; `scope: slice`, `payload.to`. Another word, such as "alpha" → ask once which horizon |
| "show me what we have", "demo the slice", "I want to give feedback on what is built" | `mode: show` |
| "continue build", "build the slice", "pick a stage" | `mode: orchestrate`; default `drive: auto`, `scope: step` unless user says otherwise |
| "next stage only", "just the next step" | `mode: orchestrate`, `drive: manual`, `scope: next` |
| "auto next", "auto one stage" | `mode: orchestrate`, `drive: auto`, `scope: next` |
| "one step", "continue step", "finish this step" | `mode: orchestrate`, `drive: auto`, `scope: step` (final step ≡ `--task` through task-validate) |
| "finish this task", "complete the task" | `mode: orchestrate`, `drive: auto`, `scope: task` |
| "full auto", "finish the slice", "chain until delivered", "run through without asking" | `mode: orchestrate`, `drive: auto`, `scope: slice` |
| "merge when green", "auto-merge after CI", "merge the PR after checks pass" (with orchestrate / feature / adhoc intent) | `merge: { method: default, pull: true, wait_base_ci: true }` |
| "squash merge when green", "squash and pull base" | `merge: { method: squash, pull: true, wait_base_ci: true }` |
| "manual", "step by step", "confirm each stage" | `mode: orchestrate` or `feature`/`adhoc` if already that intent; `drive: manual` (orchestrate scope stays default `step` unless “next only” / “finish task” / “finish slice”) |
| "prepare slice", "decompose execute-slice", "tech plan for slice" | § Removed flags, `--prepare` line |
| "implement", "write tests only", "OWASP audit", "review my PR", "endless test", "perfect tests loop" **with** clear single-lane intent | AskQuestion once if ambiguous between handoff vs orchestrate vs feature/adhoc; else map to matching handoff lane |
| "refactor my MR", "behavior-invariant refactor", "phased refactor on this branch" | handoff `refactor` when clearly refactor-only (not full-slice orchestrate) |
| Ambiguous | AskQuestion once: feature \| adhoc \| show \| orchestrate (auto/manual × next/step/task/slice) \| coder \| tester \| security \| review \| refactor \| ux |

## Slice kernel

Orchestrate resolves `docs/rr/slices/{slice_id}/slice.yaml` into `payload.slice`. Only an old `docs/rr/{track}/plan/execute-slice.yaml` exists → the project is not migrated: stop and point at `refs/planning/setup.md` § Migrate an older layout. Task files written before the migration may cite old paths; resolve them with the table in `refs/planning/output-formats.md` § Tasks; do not edit them. The tasks have to be there already: [slice-pipeline.md](slice-pipeline.md) § Plan gate.

## Output payload (skill session)

```yaml
mode: orchestrate | feature | adhoc | handoff | show
drive: auto | manual          # orchestrate + feature + adhoc; default auto; omit or ignore on handoff
scope: next | step | task | slice   # orchestrate: default step; feature/adhoc: forced task; omit or ignore on handoff
to: null | string            # --to <horizon>, only with scope: slice
ux_checkpoint: true | false  # default true; --no-ux-checkpoint
lane: null | coder | tester | security | review | refactor | ux | add_endless_test
feature: null | { the fields of § Feature mode }
adhoc: null | { the same, with adhoc_id instead of feature_id }
builder_stage: null | prepare | plan | build | refactor | review | step_validate | task_validate | slice_validate | delivered   # prepare: the task is not started
task_id: null | string       # --task <id> target (zero-padded NNNN)
step_index: null | integer
plan_path: null | string
slice: null | { kernel_path, slice_id }
review: null | { lanes, outcome, endless, max_epochs, scope, paths }
test: null | object   # s-tester normalized payload
endless_test: null | { max_epochs, max_parallel, start, scope }   # s-test-endless
refactor: null | { scope, paths, max_epochs }   # s-refactor
ux: null | { mode, slice_id, scope }   # s-ux
security_scope: null | { scope, paths }
code_scope: null | { scope, paths, plan_excerpt }
merge: null | { method: default | squash, pull: true, wait_base_ci: true }
```

## Stop conditions

- Two+ explicit lane flags
- `--feature` or `--adhoc` + any lane flag
- `--feature` or `--adhoc` + `--slice` / `--to` / `--next` / `--step`
- `--show` + a scope flag, `--to`, `--feature`, `--adhoc` or a lane flag
- `--to` + `--next` / `--step` / `--task`, without a value, or with a horizon the posture does not have
- `--feature` and `--adhoc` together
- `--auto` and `--manual` together, or any two of `--next` / `--step` / `--task` / `--slice`
- A removed flag (§ Removed flags)
- `--fix` and `--ci` together (under `--review`)
- `--endless` and `--ci` together (under `--review`)
- `--feature` / `--adhoc` with missing intent/desc and user declines AskQuestion
- `--feature` / `--adhoc` when **rr-planner** returns `blocked` and nobody can answer its questions, or the task is closed or waits for others ([feature.md](feature.md))
- No lane/mode and user declines AskQuestion
- Manual gate declined / user declines continue
- `--merge` and `--smerge` together → stop: `one merge method flag`
- Request is clearly **rr-requirements** or **s-ci**-only → redirect per [anti-overlap.md](anti-overlap.md)
- Orchestrate with no pin-complete kernel (`refs/planning/output-formats.md`) / no `slice_id` → stop or AskQuestion
- Orchestrate when the plan is not ready or out of date ([slice-pipeline.md](slice-pipeline.md) § Plan gate)
- Orchestrate, feature or adhoc when a task needs a decision that is still open ([slice-pipeline.md](slice-pipeline.md) § Decision gate)
- Hard stop from stage failure / validate FAIL / endless review max-epochs without clear exit (do not chain further under `step` / `task` / `slice`)
- Feature / adhoc mode after task-validate done-when — do not chain to slice-validate / delivered