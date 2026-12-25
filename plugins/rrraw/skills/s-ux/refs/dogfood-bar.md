# dogfood-bar

**Owner:** The usability bar that blocks dogfood, the severities, the verdict and the report format of `--evaluate`.

**Load when:** `--evaluate`.

**Does not:** Judge taste, brand or token values. Does not fix findings.

## The bar

Applies to the screens of the primary tasks, and to the components they use. Outside them, a miss is Major unless it stops a task or loses data.

| # | Check | How to check it |
|---|-------|-----------------|
| 1 | Each screen has one clear primary action | Look at the screen for five seconds. Name the action. Two candidates, or none = miss |
| 2 | The state matrix is rendered | Force every state that applies ([structure-template.md](structure-template.md) § State matrix) in the workbench or the app. A blank area, an endless spinner or a raw error = miss |
| 3 | Forms validate inline | Submit empty and wrong input. Each error is at its field, says how to fix it, and keeps the input |
| 4 | The primary task can be completed without help | Walk the Experience AC. Without one, walk the journey as its **Who**; no journey either = `not run`. Needing the code, the docs or a guess = miss |
| 5 | No unstyled raw elements | Every control, table, dialog and message comes from the component kit. Browser defaults and `alert()` = miss |
| 6 | Two breakpoints are not broken | One narrow and one wide viewport. Overlap, cut-off content, sideways scrolling or an unreachable action = miss |
| 7 | Accessibility minimums hold | The **critical** rows of [wcag-floor.md](wcag-floor.md) |

Narrow scope (one component, one story): run the checks that make sense for it and mark the others `n/a` with the reason. A neutral look, missing illustrations and codename copy are not findings.

## Severity

| Severity | When | What the caller does |
|----------|------|----------------------|
| **Critical** | A check of the bar is missed on a primary task, a task cannot be completed, or work is lost | Fix before dogfood |
| **Major** | The task works, but with errors, detours or for some people only | Log it against the next horizon |
| **Minor** | Friction that costs seconds | Fix when the file is open anyway |

Nobody lowers a Critical because the fix is expensive. A person who decides to dogfood anyway accepts a risk; the finding stays Critical.

## Evidence

- Prefer the running app, then the workbench, then the code.
- Reading code can prove a miss. It cannot prove a pass for a check that needs a rendered UI: mark that check `not run`.
- No app, no browser or no workbench: say which checks that cost. Never report them as passed, and never leave them out.
- A tool that reports zero problems proves only the rules it has.
- Save screenshots only to a directory the caller names.

## Verdict

| Verdict | When |
|---------|------|
| `blocked` | At least one Critical is open |
| `incomplete` | No open Critical, but a check of the bar was not run |
| `pass` | No open Critical, and every check of the bar was run or is `n/a`. Open Majors do not block; list them next to the verdict |

## Report

```markdown
# UX evaluation: <scope>

**Verdict:** blocked | incomplete | pass
**Checked with:** app at <address>, workbench, axe, keyboard | code only

| # | Check | Result | Evidence |
|---|-------|--------|----------|
| 1 | One primary action | pass / miss / not run / n/a | <screen, story or path; the reason for not run and n/a> |

## Findings

| Severity | Where | What happens | Rule | Suggested fix |
|----------|-------|--------------|------|---------------|
| Critical | `checkout`, error state | Card refused: form is cleared | bar 3 | Keep the input, move focus to the card field |

## Not run

- <check>: <reason>, <what is needed to run it>
```

**Rule** names the source: `bar 3`, `SC 2.4.7`, `heuristic 5`, or the topic of an interaction pattern. One finding per cause: list all places in **Where** instead of repeating the row.

## Done when

- All seven checks are in the table with a result
- Every finding has a place, an observable effect and a rule
- The verdict follows from the table
