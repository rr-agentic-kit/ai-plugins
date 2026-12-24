# Gates

Run on every file written by `--search` (result files, status file) and by `--setup` (settings). Any FAIL → fix the file or drop it. Never claim done on a FAIL.

## Result files

| Gate | PASS when |
|------|-----------|
| G-source | `url` is the posting's own URL and was fetched this run; `source` names the site |
| G-facts | Every non-`unknown` field appears in the fetched text. Pay, locations, work mode, level, and requirements are quoted or faithfully summarized, never estimated |
| G-locations | Each `locations[]` entry is named in the posting; its `comp` is that location's own range, with currency and period; no range copied across locations; no currency conversion; `sponsorship` is `yes` or `no` only when the posting states it for that location |
| G-unknown | A field the posting does not state is the literal `unknown`, in frontmatter and body |
| G-reqs | Requirements are numbered `R1…`, typed `must` or `nice`, in the posting's wording; none added that the posting lacks |
| G-unknowns | Every `unknown` field that affects the decision (pay per location, visa, language) appears under "Unknowns to check" |
| G-company | `company-details.md` holds only what the posting or company page states; the rest is `unknown` |
| G-content | The Description section holds readable posting text. Empty or login-wall page → no file |
| G-fit | `fit` follows `refs/actions/search.md` `js-s4`, per location; no location in a written file violates a hard filter, including the visa filter (`sponsorship: no` in a `visa_needed` country, or `unknown` with `visa_unknown: exclude`); `countries` equals the set of location countries |
| G-slug | Folder name is `{posted}.{company}.{role}.{countries}` per `refs/shared/settings-schema.md`; `{countries}` matched the matching locations when the folder was created (later additions live in the file's `countries`); `{posted}` equals frontmatter `posted`; when `posted` is `unknown`, it equals frontmatter `found`; no collision with an existing different URL |
| G-dedupe | URL not already in `seen_urls` for another file |

## Status file

| Gate | PASS when |
|------|-----------|
| G-json | Parses; `version`, `criteria`, `run`, `units`, `seen_urls` present |
| G-done | Every `done` unit has its written files on disk |
| G-dates | Dates are `YYYY-MM-DD` taken from the session date, not invented |

## Settings

Gates from `refs/shared/settings-write.md`. Additionally: every site id in `search.sites.enabled` exists in `refs/reference/job-boards.md` or `search.sites.added`.

## Conduct

- No logins, no stored credentials, no form submission, no CAPTCHA or paywall circumvention.
- A board that blocks fetching gets a manual-check link, not a workaround.
- Personal data of recruiters or employees is not copied into result files beyond the posting's contact line.
