# rr-builder anti-overlap

**Audience:** Router and nested skills. Prevents loading wrong plugin skills.

## rr-requirements

**Owns:** exec-summary → MRD → BRD → PRD cascade, research, challenge, `docs/rr/{track}/` areas and their `_state/`, `docs/rr/slices/`.

**rr-builder does not:** compose planning docs, run `agents/planning/*`, or validate cascade format.

**`--feature` / `--adhoc` ≠ product Plan authoring:** the shared stages live in `refs/planning/intake.md`. Stages 1–4 belong to **rr-requirements**; when they are open, **rr-planner** refuses and this skill stops. Neither flag replaces `rr-requirements --change`. **Retired:** docs edits as task-body obligations so that code can start first.

**Stop phrase:** "This is planning-only — use **rr-requirements**."

## rr-planner

**Owns:** everything between a frozen slice and the first step plan: solution brief, foundation, `brief.md`, minting and detailing tasks, `task-summary.md` and its `inputs_sum`, open How decisions, guardrail tasks, re-planning after feedback.

**rr-builder does not:** mint or detail a task, add or reorder rows, load **s-prepare**, settle a How decision, or build on a plan that is not ready ([slice-pipeline.md](slice-pipeline.md) § Plan gate). It writes only cursor fields, Verify checkboxes, step plans and their pointers into task files; never a `status`, never `solution/`. An open decision that a task needs stops it ([slice-pipeline.md](slice-pipeline.md) § Decision gate). `show-{n}.md` is written here and turned into tasks there.

**`--feature` / `--adhoc`:** one task. **rr-planner** plans it (invoked by its `SKILL.md`), the builder builds it and stops at task-validate; never slice-validate / delivered ([feature.md](feature.md)). For a plan without code, call **rr-planner** with the same flag.

**Stop phrase:** "The plan is not ready — use **rr-planner**."

## s-ux

**Owns:** `journeys.md`, `structure.md`, `ux-flow.md` and `inventory.md`; the rules, severities and verdict of `--evaluate`.

**When builder calls it:** `--evaluate` inside [ux-validate.md](ux-validate.md), on what a task or slice changed. **s-ux** returns the report and writes no file; the builder saves it. `--ux` hands off to one of its modes and stops. The `ux` lane of **s-review** runs `--evaluate` too, on the diff and before validate; it does not replace ux-validate, which walks the `eac-…`.

**rr-builder does not:** fix a finding in the UX files, soften a severity, or read `incomplete` as a pass. A Critical finding in the code is a validate FAIL: the run stops. In a task it goes on when the code is fixed; after slice-validate the fix is a new task, through `rr-planner --replan`. One in the flow → `rr-planner --replan`.

**Stop phrase:** "The flow itself is wrong — use **rr-planner --replan**."

## s-ci

**Owns:** Forge detect, PR/MR title/description, pipeline debug, publish, deploy, inline POST scripts. Disk sidecars under **`.ai/ci/`**.

**When builder hands off:** (1) orchestrate **ship** after planned validate ([ship.md](ship.md) — mid-slice or task-scoped); (2) **pr-validate** wait/fix probes (`pre-merge-status`, `debug-pipeline`, `--fix --sonar`) after forge landing push ([pr-validate.md](pr-validate.md)); when `payload.merge`, post-PASS **`/s-ci --merge-pull` or `--smerge-pull`** (forge `refs/merge.md` — not builder CLI); (3) **slice delivered** residual; (4) **s-review** `--ci`.

**rr-builder owns:** Slice build **orchestration** (drive×scope: `--auto`/`--manual` × `--next`/`--step`/`--task`/`--slice`), **`--feature`** / **`--adhoc`** (one task, planned by **rr-planner**, `scope=task`), and **`--show`**, and explicit lane **handoffs**. Resolves `Ship.branch` / stacked `base` then **Reads** **s-ci** — does **not** invent forge CLI. **pr-validate:** builder waits/orchestrates; s-ci owns wait probes + Sonar fix.
**rr-builder does not:** open MR/PR except by handing off to **s-ci** (ship stage, delivered residual, or review `--ci`); invent forge wait CLI or list Sonar issues itself.

**Stop phrase:** "Ship/CI forge mechanics — use **s-ci**." Builder may **enter** ship and load s-ci when shippable validate hits the Forge/PR gate (or plan declares `ship_after`); it must not skip a planned ship, require PASS-before-ship for that gate, or open the PR itself. After tip push, builder enters **pr-validate** and load s-ci for status/fix — it must not invent wait flags or treat Sonar as ad-hoc outside `--fix --sonar`.

**Forge-open invariant SoT:** the two s-ci bullets above ("When builder hands off" + "does not open MR/PR except by handing off"). Other refs (ship.md, task-validate.md, slice-pipeline.md, routing.md, SKILL.md) carry pointers only.

## Shared parameters

**Owns:** Flag meanings + autonomy model — `refs/shared/params.md`, `refs/shared/auto-policy.md`. Each skill declares **Declared defaults** in its own `refs/params.md` or `refs/input-resolution.md`.

## s-git

**Owns:** Local git safety, worktrees, **merge-from-target** (parent/`--target`), **`--fix-conflicts`** (no merge), squash, conflict resolution, merged branch cleanup (`--clean`), **commit/push/hook-fix** — `skills/s-git/refs/commit.md`, `skills/s-git/refs/merge-from-target.md`.

**rr-builder owns (narrow):** (1) **`--feature` / `--adhoc`** task-branch ensure per [feature.md](feature.md) (`feat/{NNNN}-{short-desc}` + origin AskQuestion). (2) At orchestrate **plan** start, **ensure** the task-step feature branch per [feature-branch.md](feature-branch.md) (`feat/{NNNN}-{step}-{short-desc}`). Both are create/checkout (+ optional rename/origin after AskQuestion) only — not squash/worktree/prune. (3) Merging a branch of the same slice into the task branch ([slice-pipeline.md](slice-pipeline.md) § Branch and plan step 0); a conflict in code stops the run.
**rr-builder may Read** `skills/s-git/refs/safety.md` when the feature-branch probe chooses rename/`-D`, or worktree refs during review `--fix`. It does **not** replace **s-git** for squash, worktrees, prune, or standalone git tasks.

**Stop phrase (standalone git):** "Local git only — use **s-git**." (Does not apply to the plan-stage feature-branch ensure.)

## humanizer:humanizer

**Owns:** Docs register and AI-prose cleanup.

**rr-builder does not:** rewrite marketing or README tone.

## Nested skills

| Skill | Not a substitute for |
|-------|----------------------|
| s-prepare | A lane of **rr-planner**, not of this skill. Not a substitute for rr-requirements (product scope, AC, constitution) or s-coder (implement) |
| s-coder | s-tester (test strategy), s-security (OWASP depth), s-prepare (task decomposition); plan stage = knowledge only |
| s-tester | s-coder (production design), s-review orchestration, s-test-endless (multi-epoch loop) |
| s-test-endless | s-tester (one-off flags), s-review `--test --fix` (MR review) |
| s-security | s-coder CPNNN, full test coverage |
| s-ux | s-coder (UI code), s-tester (component and E2E tests), s-review; ux-validate decides whether a task passes |
| s-review | s-ci POST mechanics, host-specific forge/MR scripts; orchestrate review forces `--fix --all --endless` |

**s-test-endless stop phrase:** "Multi-epoch test perfection loop — use **`rr-builder --add-endless-test`**; one-off test work stays **s-tester**; MR test-review stays **s-review**."

## Host-agnostic contract

- Parent session + nested skill Read for review path.
- Artifacts under `.ai/review/<runId>/`.
- No company Jira site assumptions — generic linked ticket/wiki URLs only (`skills/s-review/refs/brief-sources.md`).
