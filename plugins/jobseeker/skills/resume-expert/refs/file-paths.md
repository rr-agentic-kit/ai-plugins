# File paths

All artifacts live under `global.base_dir` from the shared settings file. Settings, layout, and slug rule: plugin-root `refs/shared/settings-schema.md`. Setup: `refs/shared/setup.md`.

## Layout

```
{base_dir}/
├── key-artifacts/
│   ├── master-resume.md                 # master resume (never sent)
│   ├── master-cover-letter.md           # master cover components (never sent)
│   ├── {variant}-resume.md              # role-specific base resume
│   ├── {variant}-cover-letter.md        # role-specific base cover letter
│   └── template/                        # design system + layout sources + README (presentation only)
└── opportunities/
    └── {opp}/                           # {posted}.{company}.{role}.{countries}
        ├── position-details.md          # posting, from job-search-expert
        ├── company-details.md
        ├── resume.md  resume.pdf        # tailored working copy; PDF exported by the user
        ├── cover-letter.md  cover-letter.pdf
        ├── resume.sent-{date}.{md,pdf}  # frozen copies made when sent
        ├── cover-letter.sent-{date}.{md,pdf}
        ├── preps.md
        └── interviews.md
```

## Naming

| Artifact | Path |
|----------|------|
| Master resume | `key-artifacts/master-resume.md` |
| Master cover components | `key-artifacts/master-cover-letter.md` |
| Role resume / cover | `key-artifacts/{variant}-resume.md`, `{variant}-cover-letter.md` (`variant` = a `resume.variants[].slug`, e.g. `ai-engineer`, `ai-product-engineer`) |
| Tailored resume / cover | `opportunities/{opp}/resume.md`, `opportunities/{opp}/cover-letter.md` |
| Sent copies | `opportunities/{opp}/resume.sent-{date}.md` (+ `.pdf`), `…/cover-letter.sent-{date}.md` (+ `.pdf`) |
| PDF | Same stem as the `.md`, `.pdf` extension. **The user exports it**; the skill never renders PDF |

`{opp}` and its parts (`{posted}`, `{company}`, `{role}`, `{countries}`) follow `refs/shared/settings-schema.md` Opportunity folder name. `{date}` is `YYYY-MM-DD`: the send date the user confirms. The opportunity folder is created by `job-search-expert`; for a posting that was not searched, create it with `{posted}` = today's date (or the posting date if the user gives it; frontmatter `posted` stays `unknown` unless given) and write `position-details.md` from the pasted JD.

`global.name` appears inside documents only, never in file names.

## Preflight

1. Read the settings file. Missing, or no `global.base_dir` → run `--setup` (scope `global` + `resume`), then continue.
2. Confirm `key-artifacts/`, `opportunities/` exist (create when missing).
3. Tailor paths: the master or the chosen `{variant}-resume.md` exists (or the user provides it inline).
4. Tailor cover: tailored resume and master cover components exist.
5. Never write outside `base_dir` without explicit user consent.

## confirm-before-write

1. Show target path and artifact type.
2. Summarize what will be written (sections; word count for covers).
3. User confirms or requests edits.
4. Write only after confirmation.

## Send flow

Tailor workflows write the working `resume.md` / `cover-letter.md` into the opportunity folder and set `status: prepared` once the user marks them ready. When the user says the application was sent: confirm the date (default: today) and follow `refs/shared/lifecycle.md` Send flow (frozen `*.sent-{date}.*` copies, `status: applied`). Skills never send anything.

## PDF handoff

After writing a tailored `.md`, tell the user the expected PDF path in the opportunity folder. When the user says the PDF is exported, check that the file exists there with the matching stem. A mismatch is reported, not renamed.

## Version management

- Master and role documents: update in place; optional copy to `key-artifacts/archive/` with a date suffix before major rewrites.
- Tailored documents: working copies may be edited; frozen `*.sent-{date}.*` copies are never changed. A re-tailor for the same posting asks before replacing the working copy.
- Quarterly master review: user-initiated; the skill does not schedule.
