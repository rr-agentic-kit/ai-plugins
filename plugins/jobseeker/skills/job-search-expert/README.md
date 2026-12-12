# job-search-expert

Find job openings that match your criteria and save each one as a markdown file you can review, then apply to with the resume and cover-letter skills.

## Why

Job hunting across boards repeats the same work: re-typing criteria, re-opening the same postings, losing track of what was checked. Agents make it worse by inventing details or redoing finished searches. This skill keeps your criteria in one shared settings file, searches EU boards and company pages, and records progress so a long search can stop and resume.

**Done when:** every posting that fits your criteria exists once as a result file with enough detail to tailor a resume and cover letter, and the search status file shows which site × country × role units are finished and when.

## What

- Collects countries, roles, companies (named or by criteria), work modes, and filters into the plugin's shared settings file, seeded from your resume when one exists.
- Investigates extra job boards for your countries and roles on top of a built-in list of 20 EU boards.
- Searches, filters, de-duplicates, and writes one result file per matching posting under your base directory.
- Tracks search progress per site × country × role, so a re-run continues, re-searches, or starts over at your choice.
- Out of scope: applying to jobs, logging into sites for you, writing resumes or letters, exporting PDFs.

### Verification

Result files carry a source URL and mark every unreadable field `unknown`. Behavior probes cover interrupted runs, changed criteria, login-walled boards, and duplicate postings.

## Actions

| Action | Outcome | Pick when |
|--------|---------|-----------|
| `--setup` | Settings file created or updated; base directory created | First run, new target country or role, or board list needs a refresh |
| `--search` | Result files written; status file updated; ranked table shown | You want new openings that fit the saved criteria |

## When

### Use when

- Setting up where, what, and for whom to search
- Searching for openings, roles, or jobs against saved criteria
- Continuing or refreshing an earlier search

### Avoid when

- Tailoring a resume or cover letter to a posting (use `resume-expert` or `cover-letter-expert`)
- Applying, filling forms, or logging in for you
- Entry-level or non-tech searches (the board list and ranking target senior+ tech)

## Philosophy

- Criteria live once, in the shared settings file; no skill keeps its own copy.
- Unknown stays `unknown`; no field is inferred to make a result look complete.
- Progress is saved after every unit, so an interruption costs at most one unit.
- Login-walled and fetch-blocked boards produce a manual-check link, never a guess.
- The board ranking is a judgment, not measured hire data, and says so.

## UX

### Invoke

Ambient on job-search verbs, or `--setup` / `--search`.

### Intake

A plain request routes to setup when settings are missing, otherwise to search.

### Clarify

One question at a time. AskQuestion for enumerable choices (resume / continue / start over, board approvals); the same options as numbered text when the tool is missing.

### Output

Search ends with a ranked table: fit, company, role, location, source, file. Setup ends with a settings diff.

### Close

Next up: tailor a resume or cover letter for a shortlisted result, or refine criteria.

## Design notes

- The settings schema and setup flow live at plugin level because three skills read and write the same file.
- The status file stores a snapshot of the criteria, not a hash, so a changed criterion is detected by comparison and no checksum is computed by the model.
- The board list is ordered by EU tech reach and candidate-side quality. No public data compares hire outcomes per board.

## Constraints

- Auto-invoke; `description` ≤160 characters.
- Tools: read and write files, WebSearch, WebFetch; browser only for sites listed in `search.sites.browser`.
- Settings path, schema, and write protocol come from the plugin's shared folder; the skill never defines its own.
- Result files: `opportunities/{opp}/position-details.md`; status: `search.status.json` in the base directory.
- Stops: no settings after setup, no readable posting content, user declines the diff.
- Delivery channels: AskQuestion preferred; same options as text when unavailable.

## Notes

Entry: `SKILL.md`. Shared contract: `refs/shared/`. Procedures: `refs/actions/`. Board list and region research: `refs/reference/`. Status format: `refs/search-status.md`. Result template: `refs/templates/position-details.template.md`. Integrity gates: `refs/gates.md`.
