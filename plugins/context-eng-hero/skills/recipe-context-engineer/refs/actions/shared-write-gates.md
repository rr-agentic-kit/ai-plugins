# Shared write gates (internal)

Used by **create**, **fix**, **redesign**, **design**, **extract** (file write), and **improve** (once, after improve-5). Gates verify the live target paths the hosting action already wrote (SKILL **Write-direct, no git ship**).

Improve may still persist lean diagnosis files under `.ai/learning/ce-improve/<run-id>/` (reports, apply-plan, optional `reflection.json`)—diagnosis scratch, never an artifact copy.

## Ref index (Read at gate)

| Ref | When |
|-----|------|
| `ui-brand.md` | Static gate (liveness) |
| `reflection.md` | Reflection gate |
| Type rubric in `rubrics/<type>.rubric.md` | Reflection gate only |
| `pre-ship-checklist.md` | Pre-ship gate |
| `helper-cli.md` | Improve: render reflection / touch-list inventory |
| `executors/compliance.md`, `executors/opportunity.md` + `templates/improve-*-task.template.md` | Independent verify gate (`auto` only) |

## Gate order

Run on the written paths, in order. A gate FAIL → Edit those paths in place and re-run from **Static gate** — **cap 2** revision cycles across all gates. Still FAIL → emit the named failure (`STATIC FAILED`, `REFLECTION FAILED`, `PRE-SHIP FAILED`, `VERIFY FAILED`) with ids + the written paths in the close packet; **do not claim done**; leave the files for git review.

1. **Static gate**
2. **Reflection gate**
3. **Pre-ship gate**
4. **Independent verify gate** (`auto` only)

## Static gate

- **Outcome:** Mechanical checks PASS on the written paths.
- **Liveness:** Emit `◆ Running static audit (~5–10s)…` per `ui-brand.md` before the shell call.
- **Done when:** `audit_static.py` (run line: SKILL **Scripts**) run against each written target; all static rows PASS. When written paths include `scripts/` code or tests, run that code's tests + lint in the same gate — FAIL counts as a static FAIL; the packet records `TESTS PASS` or `TESTS SKIPPED: <reason>`. Script missing or erroring after bootstrap → **STATIC SKIPPED** with reason; do not claim done.
- **Improve:** Audit every path in `touch-list.txt` plus the companions static expects (`ACRONYMS.md` + `GLOSSARY.md`, sibling skill packs referenced by links).

## Reflection gate

- **Outcome:** Judgment + harness + **opportunity-clean** self-audit PASS on the written content.
- **Done when:** `reflection.md` executed; block per `templates/reflection.template.md` shows **PASSED**. Under **improve**, prefer lean JSON (`templates/reports/reflection.schema.json`) + `render_ce_report.py reflection` (exit 2 → fix JSON, re-run). Same craft bar for every hosting action, including **fix** and improve's combined apply.

## Pre-ship gate

- **Outcome:** Binary pre-ship checklist PASS.
- **Done when:** `pre-ship-checklist.md` run on the written paths. Judgment depth is owned by reflection—not re-scored here.

## Independent verify gate (`auto` only)

- **Outcome:** Written paths graded by executors that did not write them — in `auto` no human reads the result before Next Up. Manual mode skips this gate: the user reviews the close packet and the git diff.
- **Done when:** Spawn `executors/compliance.md` + `executors/opportunity.md` in one turn as `generalPurpose` Tasks (prompts from `templates/improve-compliance-task.template.md` + `templates/improve-opportunity-task.template.md`; `lean_out` under `.ai/learning/ce-verify/<run-id>/`; `scope` = the written `file:line` ranges, or whole files on create). Then run `seed_apply_plan.py .ai/learning/ce-verify/<run-id>` (add `--force` on re-verify cycles): PASS = both lanes empty and no confirmed defect in `clarifications` or `findings_narrative`.

## Close packet

Emitted after the last gate (PASS or capped FAIL), then the hosting action's post-*-routing (or **Next Up** under `auto`): written paths, git preflight result (SKILL **Write-direct, no git ship**), lean patch summary, one line per gate result, and links to diagnosis/apply-plan files when they exist (improve: Reports + `apply-plan.md`). **Improve:** `touch-list.txt` lists every repo-relative path actually written.

## Stop (all hosting actions)

- Never revert or restore target paths on FAIL — report and leave them; rollback is the consumer's git.
- Do **not** treat “run `--improve` / `audit-redesign` next” as opportunity-clean or gate satisfaction (SKILL **Anti-cheat**).
