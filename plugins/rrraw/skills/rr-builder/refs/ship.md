# Ship stage (planned mid-slice / task ship)

**Audience:** `rr-builder` orchestrate **ship** when the step plan’s **Ship** section is shippable and forge open is still needed. Forge create stays **s-ci** — this stage resolves branch/base and hands off.

## When

| Plan `ship_after` | Trigger |
|-------------------|---------|
| `never` | Skip — do not enter **ship** (non-shippable; validate has no Forge/PR gate) |
| `step_validate` | When step-validate **Forge / PR** FAILs (or Goal/Verify green but no open PR yet) and `step_ship_done` ≠ `true` — **before** step-validate can PASS. After ship done-when → re-enter **step-validate** (do not advance `step_index`). Do **not** wait for step-validate PASS to ship. |
| `task_validate` | When task-validate **Forge / PR** FAILs for this Ship block (or equivalent forge miss) and task-scoped ship not done — **before** task-validate can PASS. After ship → re-enter **task-validate**. |

## Inputs

| Input | Source |
|-------|--------|
| Ship block | Current `{NNNN}-{step}.plan.md` **Ship** section ([plan-schema.md](plan-schema.md)) |
| Branch name | `Ship.branch` (must match settled feature-branch / HEAD — [feature-branch.md](feature-branch.md)) |
| Base policy | `Ship.base`: `default` \| `prior_open_pr` |
| `pr_group` | Active task frontmatter |

## Procedure

1. **Confirm branch** — `git branch --show-current` equals `Ship.branch` (or engineer Stay recorded in plan). Else stop: align branch before ship.
2. **Resolve base**
   - `default` → repo default branch (`main`/`master`).
   - `prior_open_pr` → the head of the open PR/MR that this branch is stacked on. After `git fetch`, pass the open PR candidates (`[{"head":"...","base":"...","skipped":false}]`) to the deterministic helper CLI:

     ```bash
     python3 <PLUGIN_ROOT>/scripts/builder_probe.py stacked-base --default-branch "{default}" --candidates-json '<json>'
     ```

     The helper excludes skipped tasks and candidates whose base chain contains HEAD's branch, checks whether HEAD contains a commit from the candidate beyond its base and default branch, and returns `resolved_base` (topmost head in a single chain, or `default` when none match) or `ambiguous: true` with `competing_chains` → AskQuestion (Delivery channels: text fallback OK).
3. **Persist** on `task-summary.md` frontmatter: `active_ship_branch`, `ship_base_branch` (resolved values).
4. **Handoff** — `Read` `skills/s-ci/SKILL.md` and `refs/ci/pr-mr-templates.md` in one parallel turn (both paths are relative to the plugin root; the template is **not** under `skills/s-ci/refs/`); after `detect-remote`, `Read` the forge skill (`skills/s-gh/SKILL.md` or `skills/s-glab/SKILL.md`) and its `refs/cli.md` in one parallel turn (with `mr-add-preflight`); pass branch = `active_ship_branch`, base = `ship_base_branch`. For the PR text (`refs/ci/pr-mr-templates.md` § UX and Metrics) give it the task file, `{NNNN}.ux-validate.md` when it exists, and the `not checked:` line of the validate report when there is one. Include dirty task sidecars under `artifact_root` / `docs/rr/tasks/` that belong to this step **or** prior orphaned validate/cursor docs marked carry-to-next ([task-validate.md](task-validate.md) Forge landing). Stop at s-ci PR/MR done-when. **Do not** invent gh/glab flags here.
   **Forge cannot be reached** → recoverable `forge_down` ([run-ledger.md](run-ledger.md)). On the repeat first ask the forge whether branch and PR are already there; never open a second one.
5. Set `step_ship_done: true` on `{NNNN}.md` (for `ship_after: step_validate`) or clear pending task-level ship marker after task ship.
6. **Return** — re-enter the matching validate stage (`step_validate` or `task_validate`); do not advance past validate on ship alone.

### Post-PASS landing (shippable)

When re-validate reaches overall **PASS** and an open PR still exists for the tip, hand off **s-ci** again to push the validate report(s) + Verify checkbox flips + cursor frontmatter **before** advancing or stopping, and to write the description again with what the reports say now. Full tip resolution, final-step "both sidecars" rule, and carry-to-next SoT: [task-validate.md](task-validate.md) **Forge landing** — do not restate it here. That push is itself a new commit and can start a new CI run — **always** enter **pr-validate** ([pr-validate.md](pr-validate.md)) after it and wait for that run's own PASS before advancing or stopping; skip pr-validate only when carry-to-next / `never`, never because an earlier poll already looked clean.

### Isolation-cell exception (`auto` × `task` \| `slice`)

Under **Task run** ([task-run.md](task-run.md)): parent handles `needs_ship` by spawning the `ship` phase Task (`model` class `tool`, `refs/agent-model-classes.md`) for this stage → **s-ci**, persists `active_ship_branch` / `ship_base_branch` on `task-summary.md` (and commits that mirror update), then spawns the `validate` phase Task (`model` class `executor`, `refs/agent-model-classes.md`) to re-run task-validate and commit cursor/validate sidecars, and runs the dirty-tree gate. Under **Isolated step run** ([isolated-step-run.md](isolated-step-run.md)): **ship stays in parent** (re-validate + commit + dirty-tree gate). Dirty-porcelain rules SoT: [task-validate.md](task-validate.md) Isolation-cell exception (carry-to-next does not waive the gate in either cell).

## Done-when

- Base resolved (default or prior open tip).
- Cursor ship fields persisted.
- **s-ci** handoff completed or engineer declined (manual) / hard-stopped.
- `step_ship_done: true` when this was a step-scoped ship.
- Validate stage re-entered (or engineer declined continue).

## Stop / anti-trigger

- Do **not** open PR/MR inside builder without **s-ci**.
- Do **not** invent branch names here — naming SoT is [feature-branch.md](feature-branch.md); Ship only records them.
- Do **not** ship when `ship_after: never`.
- Do **not** treat slice **delivered** as the only ship path — mid-slice ship is first-class when planned.
- Do **not** require validate PASS before ship when the forge gate is what blocks PASS.
- **Authorization (`drive: auto`):** the `--auto` invocation is the ask. When `ship_after` ≠ `never` and validate hit a forge miss, push `Ship.branch` and upsert the draft PR/MR via **s-ci** with no AskQuestion, and do not defer to a user-global "never push unless asked". Still forbidden without an explicit ask: force-push, push to the default branch, **merge**, ready↔draft flip, history rewrite. **`--merge`** / **`--smerge`** on the orchestrate invocation are the explicit ask for post–pr-validate **s-ci** `*-pull` handoff ([pr-validate.md](pr-validate.md) **Merge (opt-in)**) — **ship** never merges. `drive: manual` confirms before ship.

## Non-goals

- Pipeline debug, review POST, deploy — **s-ci** after handoff as needed.
- Squash/rebase onto base — **s-git** if required before ship.
