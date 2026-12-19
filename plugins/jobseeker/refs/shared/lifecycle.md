# Lifecycle

SoT for the job-hunt pipeline: stages, where each stage's files live, `status` values, and which skill owns each stage. Paths and naming: `settings-schema.md`.

## Pipeline

```
 base documents → find jobs → prepare → send → interviews → outcome
 key-artifacts/   opportunities/{opp}/ (one folder per posting, all later stages)
```

| # | Stage | Files | Owner skill | State |
|---|-------|-------|-------------|-------|
| 1 | Base resume / cover letter | `key-artifacts/` | `resume-expert`, `cover-letter-expert` | covered |
| 2 | Find jobs | `position-details.md`, `company-details.md` | `job-search-expert` | covered |
| 3 | Prepare tailored documents | `resume.md`, `cover-letter.md` (+ user's PDFs) | `resume-expert`, `cover-letter-expert` | covered |
| 4 | Send | `*.sent-{date}.*` frozen copies | user sends; skills record | covered (record + PDF check) |
| 5 | Interview preparation and rounds | `preps.md`, `interviews.md` | no skill yet | **structure only** |
| 6 | Outcome | `status` in `position-details.md` | no skill yet | **structure only** |

Stages 5–6 have file names, shape, and statuses defined here so nothing needs re-filing later. Procedures for them are follow-up work.

## Send flow

1. Working copies: `resume.md`, `cover-letter.md`. The user exports `resume.pdf`, `cover-letter.pdf` beside them.
2. User says it was sent. Confirm the send date (default: today).
3. Copy each to `{name}.sent-{date}.{md,pdf}` (example: `resume.sent-2026-12-12.pdf`). Frozen copies are never edited.
4. Set `status: applied`, `sent: {date}`, `applied_location` in `position-details.md`.
5. A re-send after edits repeats steps 2–4 with a new date; older frozen copies stay.

A skill never sends anything itself.

## Status (in `position-details.md` frontmatter)

```
new → shortlisted → prepared → applied → interviewing → offer → accepted
                                   ↘ rejected / withdrawn / expired (from any stage)
```

| Value | Set when | Set by |
|-------|----------|--------|
| `new` | Folder created | `job-search-expert` |
| `shortlisted` | User picks it from the table | `job-search-expert` |
| `prepared` | Working `resume.md` / `cover-letter.md` exist and the user marks them ready | resume-expert / cover-letter-expert |
| `applied` | Send flow done | resume-expert / cover-letter-expert |
| `interviewing` | First interview invitation recorded | follow-up skill; until then, the user |
| `offer` | Offer received | follow-up skill; until then, the user |
| `accepted` | Offer accepted | user |
| `rejected` | Employer or user declined | any |
| `withdrawn` | User withdrew | any |
| `expired` | Posting closed or past `closes` | any |

Status moves forward by default. Moving backward (for example `applied` → `shortlisted`) needs the user's confirmation. A status change edits only the `status`, `sent`, and `applied_location` lines; everything else stays.

## `preps.md` and `interviews.md` (shape only)

`preps.md`: free sections the follow-up skill fills (company research, likely questions mapped to requirements R1…, stories to use, questions to ask).

`interviews.md`:

```markdown
---
stage: invited        # invited | scheduled | in-progress | done
---

# Rounds

| # | Date | Type | With | Notes | Outcome |
|---|------|------|------|-------|---------|

## Questions asked
## Follow-ups owed
## Offer details
```

## Follow-ups not yet built

- Interview prep from the posting and the tailored resume
- Logging rounds, follow-up reminders, thank-you notes
- Offer comparison and negotiation notes
- A pipeline view across all `position-details.md` files by `status`
- Archiving old opportunities
