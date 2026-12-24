# PR / MR title and description

**When:** Creating or updating a GitHub pull request or GitLab merge request. Forge-specific create/edit flags live in the active forge skill.

## Title

Prefer an **outcome** phrase, not a dump of commit subjects.

```
{TICKET}: {main goal}
```

or, when no ticket applies:

```
{main goal}
```

- **`TICKET`:** Use a tracker key **only if** it is already on the branch name, an existing PR/MR, or the user supplied it. Never invent a key.
- If recent titles in the repo use `{KEY}:` prefixes and this branch has none, **ask once**. If the repo uses outcome-only titles, do not ask.
- After the optional colon: one concise outcome, not `fix bug` or `updates`.

### Examples

- `PAY-12: Reject expired webhooks without retrying forever`
- `Add timeout to checkout session create`

## Description (reviewers + release notes)

Use the same two-part structure for GitHub and GitLab so a later release job can parse below the fold.

```markdown
## Summary

<Help reviewers understand what they are reviewing — need, outcome, and why these choices; 3–6 short sentences.>

Closes #N

---

## Added
- <New capability>

## Changed
- <Changed behaviour>

## Fixed
- <Bug fix>

## Removed
- <Removed capability>
```

A PR/MR of a planned task can have `## UX` and `## Metrics` between the Summary and the `---`: § UX and Metrics. Every other one has just the parts above.

### Summary (reviewers) — content contract

**Goal:** a reviewer who has not read the ticket or plan can open the PR and know **what they are reviewing** — the problem, the intended effect, and the approach worth scrutinizing. Not a diff narration or plan paste. Write **3–6 short sentences** in plain English.

**Include:**

1. **Need** — gap or goal from the task/ticket (given–new lead): what problem or request this addresses.
2. **Outcome** — what changes after merge (user/system behaviour) so reviewers know what to validate, not a file inventory.
3. **Why these choices** — reasoning from the plan (tradeoff or rejected alternative when non-obvious) so reviewers know where to push back. One sentence is enough when the choice is obvious.

**Optional last beat:** only when material — risk, migration, or "watch this in review" in one plain sentence. No new heading.

**Exclude:**

- Diff narration ("added X.py, renamed Y, updated tests…")
- Symbol / API / path dumps (those live in the code)
- Pasting plan ADRs or task checklists wholesale
- Stacked walls of problem + solution + edge cases in one paragraph

**Bad vs good:**

- Bad: `Adds ci_url.py and updates github_backend to parse host from run URLs; tests cover GitHub and GitLab.`
- Good: `Reviewers were jumping between forge CLIs to open a failed run. This PR gives one URL helper so debug-pipeline can deep-link from either host. We kept parsing forge-agnostic so s-ci does not fork on URL shape.`

### UX and Metrics

Only for a PR/MR that belongs to a task. That is the one the caller names; else the branch is `feat/{NNNN}-…` and exactly one file `docs/rr/tasks/**/{NNNN}.md` or `.ai/tasks/**/{NNNN}.md` exists. Two such files → ask which one; nobody can answer → leave the sections out and say in the chat that the task is not settled. No task → neither section, no line, no remark about it.

| Section | Only when the task has | Content |
|---------|------------------------|---------|
| **UX** | **Experience** or **Stories** that is not `n/a` | The last line of `{NNNN}.ux-validate.md` beside the task file, word for word: `PASS`, `FAIL` or `NOT CHECKED`. No report yet, or it no longer holds (`skills/rr-builder/refs/ux-validate.md` § Scope, **Same source**: its commands print a file that counts, or the commit is unknown) → `not run yet`. Then the stories by name |
| **Metrics** | **Emits** that is not `n/a` | A table of the events and the KPIs they feed, both from **Emits**. Event `none` → its data source |

```markdown
## UX

ux-validate: NOT CHECKED

- `Pattern/PaymentForm/Error`
- `Pattern/PaymentForm/Offline`

## Metrics

| Event | KPI |
|-------|-----|
| `checkout_completed` | kpi-guest-completion, kpi-repeat-guardrail |
| none: orders table | kpi-repeat-guardrail |

not checked: Experience and Stories (no browser in this session)

---
```

- **Only what this PR/MR contains:** list the stories and events that its diff adds or changes. When it holds one step of the task, that is what the step plan names; the KPIs come from the task, and so does everything when an older step plan has no such sections. The diff has no UI of the task → no UX section. It has none of the rows of **Emits** → no Metrics section; a row `none` counts when this PR/MR builds its data source or relies on it.
- **The verdict covers the whole task.** The PR/MR that carries `{NNNN}.task-validate.md` has the UX section also when its own diff has no UI. One of an earlier step says `ux-validate: not run yet (it runs once, after the last step)`.
- **Links and screenshots** only with an address the reviewer can open, such as a published workbench. Take the address from the docs of the repo or the checks of this PR/MR; none there → names only. Never a path under `.ai/`: those files are not committed. Do not upload or commit a screenshot to get an address: it can show personal data.
- **`not checked:`** — the newest validate report of the task (`{NNNN}.task-validate.md`, else that of the step) has such a line → repeat it unchanged, once, as the last line above the `---`, also when neither section is there. An empty line stays between the two, or Markdown makes a heading of it and the fold is gone. Without a `---` block it is the last line of the description. It has a credential, data of a person or an internal address in it → correct the report first.
- These are facts, not prose: the Summary humanize gate leaves them alone.

Headings below `---` follow [Keep a Changelog](https://keepachangelog.com/): **Added**, **Changed**, **Fixed**, **Removed**, **Deprecated**, **Security**. Omit empty sections.

| Content | Above `---` | Below `---` |
|--------|-------------|-------------|
| Motivation, choice rationale, issue links, `Closes #N` | Yes | |
| UX verdict and stories, events and KPIs, `not checked:` | Yes, with a task | No |
| User-visible API/CLI/behaviour | | Yes |
| Internal refactor, tests, CI-only | Optional | No |

Revisit the below-the-fold section after pushes that change user-visible behaviour. If there are no user-facing notes, omit the `---` block.

### Summary humanize gate (required)

Before forge create/edit, run the Summary through **humanizer:humanizer** — mandatory, not optional when dense.

1. **Draft facts** from task + plan + diff (meaning lock — no invented tickets/metrics).
2. Invoke `humanizer:humanizer` (plugin `humanizer`):
   - first body → **generate**
   - update/edit existing body → **rewrite**
   - always apply its readability rules
   - If `humanizer:humanizer` is not available, stop and tell the user to install the `humanizer` plugin. Do not skip this gate.
3. **CLI budget:** generate ≤1 `scan`; rewrite ≤2 (`scan`, optional `apply-safe`).
4. **Claim check:** every Summary sentence traces to task/plan/diff; changelog bullets stay factual and out of lexicon wipe.
5. If still dense / AI-tell heavy after one pass → AskQuestion before forge create/edit.

Defaults: `active` + `plain` (same as cascade prose).

### Apply

Forge upsert uses the active skill **Default PR ship** or **Default MR ship** row with title + body file from disk or context. Body must pass the **Summary humanize gate** above before ship.

## Author every ship invoke

**SoT** for `s-ci` step **title** and for direct `s-gh` / `s-glab` Default PR/MR ship. Nested forge skills do **not** restate these rules — they only run forge create/edit with the current draft.

On every `--create-*` / `--update-*` / `--add-*` / prose PR/MR upsert:

1. Evidence vs ship base (`result.base_branch` from `mr-add-preflight`, or user/handoff base): `git diff --name-only` and `git diff --stat` for `<base>...HEAD` (fetch base if stale). Batch with preflight when possible. Done: name-only + stat in hand.
2. Always author a **new** title + description from that evidence (Title + Description above; with a task also § UX and Metrics). Overwrite `.ai/ci/pr-mr-title.txt` + `.ai/ci/pr-mr-body.md` when writing disk. Stop: body claims paths outside the name-only list.
3. **Anti-trigger:** Never reuse a prior disk draft on a new ship invoke — existing `.ai/ci/pr-mr-*` is not authority to skip authoring.
4. **Only exception:** continuing after skill `--draft` **I'll edit** in the same gate — re-read user-edited disk files; do not regenerate.

Then run the **Summary humanize gate** before forge create/edit (AskQuestion when still dense after one pass).

### `--draft` disk gate (ship routes)

When the invoke includes `--draft` (or prose asks to draft title/description first):

1. Run **Author every ship invoke** → **Summary humanize gate**; then write **`.ai/ci/pr-mr-title.txt`** (title only, one line) and **`.ai/ci/pr-mr-body.md`** (full description per sections above).
2. Report both paths. AskQuestion (or prose): **Ship** | **Keep draft only** | **I'll edit**.
3. **Keep draft only** → stop; leave files.
4. **I'll edit** → do not rewrite the files; after the user continues, **re-read** both paths and use that content (user edition wins). AskQuestion again.
5. **Ship** → forge upsert uses the current disk title/body. Forge create always includes forge `--draft` (and `--base` / `--target-branch` from preflight); skill `--draft` is only this disk gate.

Without `--draft`, still run **Author every ship invoke** (may write body file for CLI `--body-file`); no AskQuestion gate. The ship step still runs the **Summary humanize gate** before forge create/edit.
