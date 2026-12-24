# s-review

Multi-lane review hub for **rr-builder**. Scratch and terminal paths: see **Notes**.

## Why

Code, test, security, and UX assess need one orchestrator that briefs, chunks, Challenges, and merges — without embedding forge POST scripts. Done when endless/report outcome completes and the terminal path is written: task sidecar when orchestrate supplies cursor, else scratch `report.md` for handoff without cursor.

## What

Parses lanes, mints `runId`, builds brief (with a graph-backed **Blast radius**: out-of-diff dependents, removed symbols, test gaps), chunks large scope via helper, assesses via nested skills, runs Challenge, then branches to report / inline fix / endless fix loop / **s-ci** handoff. Lane rubrics stay in nested skills.

## When

### Use when

- **rr-builder** `--review` with nested `--code` / `--test` / `--security` / `--ux` / `--all`
- Optional nested `--fix` (inline apply **and** endless until clear — `--endless` optional), or `--ci` (forge POST after Challenge)
- Builder orchestrate **review** stage (forced `--fix --all --endless`; drive/scope per parent)
- "Review my changes" / PR review intent with multi-lane findings

### Avoid when

- Standalone PR open or pipeline-only debug → **s-ci** without review
- Implement-only or test-only without review flags → route to **s-coder** / **s-tester** via parent
- Cascade planning → **rr-requirements**
- Unresolved PR/MR review threads (triage/reply) → **s-ci** + nested forge skill

## Philosophy

- **Challenge before consumers** — unchallenged challengeable rows stop the report
- **Keep-only** — consumers use Challenge `keep` rows; dropped observations stay dropped
- **Endless until clear** — `--fix` forces endless; residual probe before clear; re-assess until every lane is clean, or only security findings and an unchecked UX lane are left (`warnings`), or `--max-epochs` (default 5)
- **Unchecked is not passed** — when the UI could not be opened, the report says `not checked` and the best decision is `warnings`
- **Scratch vs durable** — in-run scratch vs orchestrate task terminal; no `step_review_done` without sidecar
- **Forge handoff** — `--ci` loads **s-ci** after Challenge; review does not embed glab/gh scripts
- **Parent session** — assess/Challenge runs inline

## UX

### Invoke

Via **rr-builder** `--review` (+ nested flags) or orchestrate **review** stage; parent **Read** when `lane: review`.

### Intake

Parse `refs/params.md` → lanes + outcome (`report` | `fix` | `ci`) + `endless` / `max_epochs` + scope/paths. **`outcome: fix` forces `endless: true`.** **`--endless` without `--fix` forces `outcome: fix`.**

### Clarify

Empty allowlist → AskQuestion once or stop (text-mode: same options; no stall). Optional linked ticket misses must not block when PR/MR or local docs suffice.

### Output

Flat locked filenames under scratch (see `refs/artifacts.md`); endless uses epoch-suffixed assess stems; merged scratch `report.md` each epoch via lean→render; orchestrate also writes task sidecar; chat announces the terminal path.

### Close

`--fix` → endless loop per `refs/endless.md` (fix-routing inline each epoch); `--ci` → **s-ci** after Challenge; refuse POST on unchallenged blocker-tier rows.

## Constraints

- Default lanes: `[code, test, security]`, plus `ux` when the diff changes the UI (`refs/params.md`), including `--fix` / report-only with no lane flags; narrow with `--code`/`--test`/`--security`/`--ux`
- `--fix` and `--ci` are mutually exclusive
- `--fix` forces `endless: true`; `--endless` without `--fix` forces fix+endless; both incompatible with `--ci`
- Orchestrate review always forces `--fix --all --endless`
- Orchestrate done-when requires task review sidecar when cursor present — hard-stop if missing
- Security lane is report-only on `--fix`; the UX lane fixes only Critical findings whose cause is in the code
- When the review belongs to a planned task, the code lane also checks that the task's product events are sent (`refs/emits-check.md`)
- `disable-model-invocation: true` — manual `@s-*` / slash invoke

## Notes

- Scratch: `.ai/review/<runId>/` (`runId` = `yyyymmdd-NN` local)
- Orchestrate terminal: `docs/rr/tasks/{slice_id}/{NNNN}-{step}.review.md`
- Handoff terminal (no cursor): `.ai/review/<runId>/report.md`
- Flag surface under **rr-builder** `--review`: `[--code] [--test] [--security] [--ux] [--all] [--fix | --ci] [--endless] [--max-epochs <n>] [--scope MR|PR|all|full] [--base <branch>] [paths…]`. Auto review **and** handoff `--fix` force endless until clear. Report-only: `--review` without `--fix`.
- Helpers: `scripts/chunk_scope.py`, `scripts/render_review_report.py` (see `scripts/README.md`); scope + blast radius via **s-git** `scripts/change_context.py` (needs code-review-graph; installed only after the user confirms)
