---
name: job-search-expert
description: Finds job openings for senior+ tech roles and saves each fit as an md file. Use when setting up job criteria or searching for jobs, roles, or openings.
allowed-tools: Read, Write, Edit, Glob, WebSearch, WebFetch, AskQuestion, TodoWrite
---

# Job search expert

## Purpose

Turn saved criteria (countries, roles, companies, filters) into **result files**: one markdown file per matching posting, with the detail needed to tailor a resume and cover letter later. Long searches are resumable through a status file.

## When to use

- `--setup`: create or update the shared settings (criteria, base directory, job boards)
- `--search`: find openings that fit the saved criteria
- Continue, refresh, or restart an earlier search

## When not to use

- Tailoring a resume or letter → `resume-expert`, `cover-letter-expert`
- Applying, logging in, or filling forms for the user
- Entry-level or non-tech searches
- Inventing posting details that were not readable

## Actions

| Action | Outcome | Run |
|--------|---------|-----|
| `--setup` | Settings written; base directory created | `refs/shared/setup.md` + `refs/reference/region-discovery.md` |
| `--search` | Result files + status file + ranked table | `refs/actions/search.md` |

No flag: settings missing → `--setup`; else `--search`. Routing: `refs/disambiguation.md`.

## Shared refs

> `refs/shared/…` is the **plugin-root** pack shared by all skills here; every other `refs/…` path is this skill's own.

| Ref | Use |
|-----|-----|
| `refs/shared/settings-schema.md` | Settings fields, ownership, base-dir layout, slug rule |
| `refs/shared/settings-write.md` | Every settings write |
| `refs/shared/setup.md` | Setup steps and scope |
| `refs/shared/lifecycle.md` | Pipeline stages, folders, status values |
| `refs/disambiguation.md` | Action routing at intake |
| `refs/questioning.md` | Required fields, Delivery channels |
| `refs/actions/search.md` | Search procedure |
| `refs/search-status.md` | `search.status.json` format and the `search-resume` gate |
| `refs/gates.md` | Integrity gates for result files |
| `refs/reference/job-boards.md` | Baseline 20 EU boards, country tier, access classes |
| `refs/reference/region-discovery.md` | Setup research for extra boards |
| `refs/templates/position-details.template.md` | Result-file skeleton |

## Procedure

```
1. Intake [`js-intake`]   — refs/disambiguation.md; read settings. Done: action chosen.
2. Act    [`js-act`]      — setup: refs/shared/setup.md then refs/reference/region-discovery.md
                            search: refs/actions/search.md. Done: action steps complete.
3. Gate   [`js-gate`]     — refs/gates.md on every file written. Done: all gates PASS.
4. Close  [`js-close`]    — summary + Next up. Done: user has table or diff.
```

TodoWrite: one todo per step id from the action ref; mark done before advancing. Compress steps the user message already satisfies.

## Progressive disclosure

| Subtask | Load |
|---------|------|
| Intake | `refs/disambiguation.md`, `refs/questioning.md`, settings file |
| Setup | `refs/shared/settings-schema.md`, `refs/shared/settings-write.md`, `refs/shared/setup.md`, `refs/reference/job-boards.md`, `refs/reference/region-discovery.md` |
| Search | `refs/actions/search.md`, `refs/search-status.md`, `refs/gates.md`, `refs/reference/job-boards.md`, `refs/templates/position-details.template.md`, `refs/shared/settings-schema.md` |

No row for a subtask → stop and name the gap; do not invent procedure.

## Orchestration

- **Delivery channels:** prefer AskQuestion for enumerable choices (`search-resume`, board approvals, diff confirm). When the tool is missing or rejected, ask the same options as numbered prose and wait. Do not stall.
- **Task agents:** N/A. Single agent, TodoWrite plus action refs.
- Dates are `YYYY-MM-DD`. Never fabricate times.

## Stop rules

- **No settings after setup** (user declined the diff) → stop; search needs criteria.
- **Settings `version` newer than known** → stop; ask the user to update the plugin.
- **Posting not readable** (login wall, fetch blocked, empty) → no result file; add a manual-check line to the summary.
- **Gate FAIL** → fix the file or drop it; never claim done.
- **Request to apply, log in, or bypass a site's access rules** → refuse; offer the posting link.
- **Fabrication** (invented company, pay, location, requirement) → refuse.

## Close — Next up

- Tailor a resume or letter for a shortlisted result → `resume-expert`, `cover-letter-expert` (they read `opportunities/{opp}/position-details.md` as the JD)
- Refine criteria → `--setup`
- Continue or re-search → `--search`
