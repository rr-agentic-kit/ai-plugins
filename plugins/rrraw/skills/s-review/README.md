# s-review

Reviews a change in up to four lanes for **rr-builder**: code, test, security and UX. Where the files go: see **Notes**.

## Why

The code, test, security and UX lanes need one skill that writes the brief, splits large changes, challenges the findings and merges the results. It holds no scripts for posting to the forge. It is done when the review, or its loop, has ended and the report is written: in the task folder when the builder runs it for a task, otherwise as `report.md` in the scratch folder.

## What

1. Reads the lanes from the flags, and creates a `runId`
2. Writes the brief, with a **Blast radius** from a code graph: files outside the diff that depend on it, removed symbols, gaps in tests
3. Splits a large scope with a helper
4. Runs each lane through its own skill, which holds the rules
5. Runs Challenge on the findings
6. Ends in a report, a fix loop, or a handoff to **s-ci**

## When

### Use when

- **rr-builder** `--review` with nested `--code` / `--test` / `--security` / `--ux` / `--all`
- With `--fix`, which applies fixes **and** repeats until clear (`--endless` is optional then), or with `--ci`, which posts to the forge after Challenge
- The **review** stage of the builder (always `--fix --all --endless`)
- “Review my changes”, or a PR review over several lanes

### Avoid when

- You only want to open a PR or debug a pipeline → **s-ci**
- You only want code or only tests written → **s-coder** / **s-tester** through the parent
- Cascade planning → **rr-requirements**
- Unresolved PR/MR review threads (triage/reply) → **s-ci** + nested forge skill

## Philosophy

- **Challenge comes first.** A finding that has to be challenged and was not stops the report.
- **Only `keep` counts.** Report, fix and posting use the rows that Challenge kept. Dropped ones stay dropped.
- **Repeat until clear.** `--fix` always loops. It assesses again until every lane is clean, or only security findings and an unchecked UX lane are left (`warnings`), or `--max-epochs` (default 5) is reached. Before it says clear, it runs one last probe for gaps.
- **Unchecked is not passed.** When the UI could not be opened, the report says `not checked` and the best decision is `warnings`.
- **Scratch is not the result.** For a task of the builder, `step_review_done` is set only when the report is in the task folder.
- **s-ci posts.** `--ci` loads **s-ci** after Challenge. There are no `glab`/`gh` scripts here.
- **In the parent session.** Assess and Challenge run inline.

## UX

### Invoke

Through **rr-builder** `--review` with its nested flags, or as the **review** stage of a builder run. The parent **reads** this skill when `lane: review`.

### Intake

`refs/params.md` turns the flags into lanes, outcome (`report` | `fix` | `ci`), `endless` / `max_epochs`, and scope or paths. **`outcome: fix` forces `endless: true`,** and **`--endless` without `--fix` forces `outcome: fix`.**

### Clarify

Nothing in scope → one question, or a stop. Without a question tool the same options come as text. A linked ticket that cannot be read does not block when the PR/MR or local docs are enough.

### Output

Files with fixed names in one flat scratch folder (`refs/artifacts.md`). In a loop, the assess files have the epoch in their name, and `report.md` is written again each epoch. A builder run also gets the report in its task folder. The chat names the final path.

### Close

`--fix` loops per `refs/endless.md` and fixes inline in each epoch. `--ci` goes to **s-ci** after Challenge, which refuses to post while blocking findings are unchallenged.

## Constraints

- Default lanes: `[code, test, security]`, plus `ux` when the diff changes the UI (`refs/params.md`), including `--fix` / report-only with no lane flags; narrow with `--code`/`--test`/`--security`/`--ux`
- `--fix` and `--ci` exclude each other, and so do `--endless` and `--ci`
- The review stage of the builder needs the report in the task folder and stops hard when it is missing
- With `--fix`, the security lane only reports; the UX lane fixes only Critical findings whose cause is in the code
- When the review belongs to a planned task, the code lane also checks that the task's product events are sent (`refs/emits-check.md`)
- `disable-model-invocation: true`: called by hand (`@s-*` / slash) or read by a parent

## Notes

- Scratch: `.ai/review/<runId>/` (`runId` = `yyyymmdd-NN` local)
- Report of a builder run: `docs/rr/tasks/{slice_id}/{NNNN}-{step}.review.md`
- Report otherwise: `.ai/review/<runId>/report.md`
- Flag surface under **rr-builder** `--review`: `[--code] [--test] [--security] [--ux] [--all] [--fix | --ci] [--endless] [--max-epochs <n>] [--commit] [--auto|--manual] [--scope MR|PR|all|full] [--base <branch>] [paths…]`. For a report only: `--review` without `--fix`. `--base` does not combine with `--ci` or `--scope all`.
- Helpers: `scripts/chunk_scope.py`, `scripts/render_review_report.py` (see `scripts/README.md`); scope and blast radius come from **s-git** `scripts/change_context.py` (needs code-review-graph; installed only after the user confirms)
