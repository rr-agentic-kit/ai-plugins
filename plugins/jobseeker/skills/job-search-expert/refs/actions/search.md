# Action: search

Todo ids: `js-s1` … `js-s7`. Status format and the `search-resume` gate: `refs/search-status.md`. Result file shape: `refs/templates/position-details.template.md`. Integrity: `refs/gates.md`. Boards: `refs/reference/job-boards.md`.

## Steps

### `js-s1` Preflight

- Read settings. Missing or `search` incomplete → run setup (`refs/shared/setup.md`), then continue.
- Resolve `base_dir`; confirm `opportunities/` exists (create when missing).
- Read `{base_dir}/search.status.json` when present → run the `search-resume` gate. Otherwise build the unit list and write the status file with `run.state: running`.
- **Done when:** unit list is fixed and the status file is on disk.

### `js-s2` Plan units

- Unit = `site|country|role-slug`. Units = enabled sites × `search.countries` × `search.roles`, minus units that are `done` and fresh, minus `skipped`.
- Apply the user's scope override when given.
- Order: sites in the order of `search.sites.enabled`, then countries and roles in settings order.
- `filters.max_results_per_run` is checked in `js-s6` after each unit: when written results reach it, stop; remaining units stay `pending`.
- **Done when:** ordered list of every unit to run this pass.

### `js-s3` Discover and read

Per unit, in order:

1. **Discover** with WebSearch: `site:{domain} {role title} {country or city}` plus role keywords. For named companies also search `{company} careers {role}`. For criteria companies, derive candidates from the search itself; do not invent companies.
2. **Screen, then read.** Drop a candidate before fetching when its search snippet or URL already shows an excluded company, a country outside settings, or a posting date older than `freshness_days`; count in `dropped`. Read at most 15 survivors per unit with WebFetch (rest stay for the next run, noted in `cursor`). Prefer the ATS or company page over an aggregator copy.
3. **Access class** (`refs/reference/job-boards.md`):
   - `open`, `ats-direct` → read normally.
   - `login-wall`, `fetch-blocked` → site in `search.sites.browser`: read through the browser; else record a manual-check link in the unit `note` and move on. When the site is enabled but not opted in, run the `browser-optin` gate once per run.
4. **Locations.** Record every place the posting names (city, country, work mode, pay range, apply URL) exactly as stated. Pay is read per location; never copy one location's range to another or convert currencies. Record `sponsorship` per location in the posting's own words: `yes` (it sponsors), `no` (it says it does not sponsor, or requires work rights the candidate already holds), `unknown` (silent). A statement scoped to other locations does not apply to this one.
5. Respect robots and site terms. No automated form submission, no credentials, no bulk crawling past `max_results_per_run`.
- **Done when:** each candidate has readable posting text or a recorded reason it has none.

### `js-s4` Match

- **Group first.** One posting open in several places is one candidate with several locations. Same company, same role title, and the same posting (one page listing many locations, one ATS id, or identical description text) → group. Different description or level → separate candidates.
- **Hard filters, per location** (a failing location is removed from `locations`, listed under "Not matching", and counted in `dropped`): country or work mode outside settings (a fully remote posting outside `search.countries` passes when `search.remote_anywhere.enabled` and its stated regions or time zones meet `condition`; eligibility not stated → `unknown`, kept); stated pay below `min_comp` in the same currency; **visa**: country has `visa_needed: true` and `sponsorship: no` → drop; `sponsorship: unknown` and `search.visa_unknown` is `exclude` → drop; `include` or unset → keep and list under "Unknowns to check"; `visa_needed: false` never drops. **Hard filters, per posting** (drop the whole candidate): excluded company; excluded keyword in title or body; posting date older than `freshness_days` when shown; seniority outside the role's `seniority`. No location left → drop.
- **Soft score** → `fit` per location; the file `fit` is the best of its locations:
  - `strong`: title matches a role, seniority matches, and ≥ half of the role `keywords` appear.
  - `partial`: passes hard filters, below `strong`.
- Unknown pay, date, or city never drops a posting or location; the field is `unknown`. Pay is compared only within one currency; different currencies are never converted.
- **Done when:** every candidate is `drop`, `partial`, or `strong`.

### `js-s5` Dedupe

- Skip a location whose URL is in `seen_urls`. Count in `dupes`.
- A new location of a posting that already has a folder (same `{company}.{role}` and `url` or description) → add it to that folder's `position-details.md` `locations` and table; do not create a second folder. Count in `updated`. Update `fit` and the `countries` list in the file. The folder name keeps the `{countries}` it was created with; it is never renamed.
- Same company and role, different posting → new folder. `{posted}` and `{countries}` usually separate them; add `-2`, `-3` only when the full folder name collides (`refs/shared/settings-schema.md`).

### `js-s6` Write results

- Create `opportunities/{opp}/` (name per `refs/shared/settings-schema.md` Opportunity folder name; `{posted}` = publication date from the posting, else the found date, today). Write `position-details.md` from `refs/templates/position-details.template.md` and `company-details.md` from `refs/templates/company-details.template.md`. Fill only what the posting or company page states. Run `refs/gates.md` on each file before the next.
- After each unit: Edit that unit's entry and `seen_urls` in the status file (`refs/search-status.md` Write rules). Set `run.state` to `complete` after the last unit.
- **Done when:** all units are `done`, `partial`, `failed`, or `skipped`, and the status file matches disk.

### `js-s7` Present

- Ranked table, one row per file: `strong` before `partial`, then newest `posted` first. Columns: fit, company, role, locations (`City, CC (mode) pay`, one per location; add `visa?` where `sponsorship` is `unknown` in a `visa_needed` country), source, file. Group rows by country when the user searched several countries. Compare pay only within a currency; note "pay differs by location" when ranges differ.
- List manual-check links separately.
- AskQuestion `shortlist` per result the user wants to triage (or one batch in text mode). Update `status` in `position-details.md`: `shortlisted` / `rejected`; leave others `new`. Later statuses belong to the lifecycle (`refs/shared/lifecycle.md`).
- **Done when:** table shown; chosen statuses written.

## Stop

- Zero readable postings across all units → report units and reasons; write nothing but the status file.
- A unit fails twice → mark `failed` with `note`; continue with the next unit.
