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
   - `prior_open_pr` → the head of the open PR/MR that this branch is stacked on. Every other open PR is a candidate, except the one of a skipped task and those whose chain of bases has this branch. It counts when HEAD has a commit of it that neither its own base nor the default branch has. After `git fetch` this exits with 0:

     ```bash
     test "$(git rev-list --count "origin/{head}" "^origin/{its base}" "^origin/{default}")" -gt "$(git rev-list --count "origin/{head}" "^origin/{its base}" "^origin/{default}" ^HEAD)"
     ```

     Commits that somebody pushed to it meanwhile do not matter. Several count → the one on top, whose chain of bases has the others; two that are not in one chain → AskQuestion (Delivery channels: text fallback OK). None counts → fall back to `default`.
3. **Persist** on `task-summary.md` frontmatter: `active_ship_branch`, `ship_base_branch` (resolved values).
4. **Handoff** — `Read` `skills/s-ci/SKILL.md` and `refs/ci/pr-mr-templates.md` in one parallel turn (both paths are relative to the plugin root; the template is **not** under `skills/s-ci/refs/`); after `detect-remote`, `Read` the forge skill (`skills/s-gh/SKILL.md` or `skills/s-glab/SKILL.md`) and its `refs/cli.md` in one parallel turn (with `mr-add-preflight`); pass branch = `active_ship_branch`, base = `ship_base_branch`. For the PR text (`refs/ci/pr-mr-templates.md` § UX and Metrics) give it the task file, `{NNNN}.ux-validate.md` when it exists, and the `not checked:` line of the validate report when there is one. Include dirty task sidecars under `artifact_root` / `docs/rr/tasks/` that belong to this step **or** prior orphaned validate/cursor docs marked carry-to-next ([task-validate.md](task-validate.md) Forge landing). Stop at s-ci PR/MR done-when. **Do not** invent gh/glab flags here.
   **Forge cannot be reached** → recoverable `forge_down` ([run-ledger.md](run-ledger.md)). On the repeat first ask the forge whether branch and PR are already there; never open a second one.
5. Set `step_ship_done: true` on `{NNNN}.md` (for `ship_after: step_validate`) or clear pending task-level ship marker after task ship.
6. **Return** — re-enter the matching validate stage (`step_validate` or `task_validate`); do not advance past validate on ship alone.

### Post-PASS landing (shippable)

When re-validate reaches overall **PASS** and an open PR still exists for the tip, hand off **s-ci** again to push the validate report(s) + Verify checkbox flips + cursor frontmatter **before** advancing or stopping, and to write the description again with what the reports say now. Full tip resolution, final-step "both sidecars" rule, and carry-to-next SoT: [task-validate.md](task-validate.md) **Forge landing** — do not restate it here. That push is itself a new commit and can start a new CI run — **always** enter **pr-validate** ([pr-validate.md](pr-validate.md)) after it and wait for that run's own PASS before advancing or stopping; skip pr-validate only when carry-to-next / `never`, never because an earlier poll already looked clean.

### Isolation-cell exception (`auto` × `task` \| `slice`)

Under **Isolated step run** ([slice-pipeline.md](slice-pipeline.md)): **ship stays in parent**. When a step executor returns `needs_ship`, parent runs this stage → **s-ci**, re-runs step-validate **inline** (assessment only), **commits** cursor/validate sidecars, then runs the dirty-tree gate before spawning the next step Task. Dirty-porcelain rules SoT: [task-validate.md](task-validate.md) Isolation-cell exception (carry-to-next does not waive the gate in this cell).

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
