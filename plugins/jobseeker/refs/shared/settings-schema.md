# Settings schema

SoT for the jobseeker settings file, shared by every skill in this plugin. Write rules: `settings-write.md`. Setup flow: `setup.md`.

## Location

`${XDG_CONFIG_HOME:-~/.config}/jobseeker/settings.json`. JSON only. Never store credentials, tokens, or cookies in it.

## Shape

```json
{
  "version": 1,
  "global": {
    "base_dir": "~/jobseeker",
    "name": "",
    "languages": ["en"]
  },
  "search": {
    "countries": [{ "code": "PT", "cities": [], "work_modes": ["remote", "hybrid"], "visa_needed": false }],
    "roles": [{ "title": "AI Engineer", "variant_slug": "ai-engineer", "seniority": ["senior", "staff"], "keywords": [], "exclude": [] }],
    "remote_anywhere": { "enabled": false, "condition": "" },
    "visa_unknown": "include",
    "companies": {
      "include": [{ "name": "Stripe" }, { "criteria": { "stage": "series-b+", "industry": ["fintech"] } }],
      "exclude": []
    },
    "sites": {
      "enabled": ["linkedin"],
      "added": [{ "id": "", "url": "", "region": "", "why": "", "verified_at": "YYYY-MM-DD" }],
      "disabled": [],
      "browser": []
    },
    "filters": { "min_comp": null, "currency": null, "freshness_days": 14, "max_results_per_run": 25 }
  },
  "resume": {
    "variants": [{ "slug": "master", "file": "key-artifacts/master-resume.md" }],
    "default_variant": "master"
  },
  "cover_letter": { "default_channel": "full" }
}
```

## Fields

| Path | Type | Rule |
|------|------|------|
| `version` | int | `1` today. Skills refuse to write when the file's value is newer than they know |
| `global.base_dir` | path | Required. `~` expanded at use. Holds the layout below |
| `global.name` | string | Used inside document content only, never in file names |
| `global.languages` | string[] | ISO 639-1 codes; first = default output language |
| `search.countries[].code` | string | ISO 3166-1 alpha-2 |
| `search.countries[].work_modes` | enum[] | `remote` `hybrid` `onsite` |
| `search.countries[].visa_needed` | bool | `true` = the user needs a visa or work permit there. Drives the visa filter in `job-search-expert` `js-s4`; `false` never drops a location |
| `search.visa_unknown` | enum | `include` (default when absent) or `exclude`. Applies to a location in a `visa_needed` country whose posting is silent on sponsorship and work rights. A posting that says it does not sponsor is always dropped |
| `search.remote_anywhere` | object | `enabled` bool; `condition` free text (for example "visa obtainable by me, or timezone allowed"). When enabled, fully remote postings outside `search.countries` are kept if the posting's allowed regions or time zones meet `condition`. Unknown eligibility stays `unknown`, never dropped |
| `search.roles[].variant_slug` | slug | Links a role to `resume.variants[].slug` (kebab-case) |
| `search.roles[].seniority` | enum[] | `mid` `senior` `staff` `principal` `lead` `manager` |
| `search.companies.include[]` | object | Either `{name}` (specific) or `{criteria}` (general: `stage`, `industry`, `size`, `region`) |
| `search.sites.enabled` / `disabled` | id[] | Ids from `job-search-expert` `refs/reference/job-boards.md` or `added[].id` |
| `search.sites.added[]` | object | Boards found during setup. `verified_at` = date the board was last seen live with matching listings |
| `search.sites.browser` | id[] | Sites the user opted into driving through the browser (login-walled boards). Empty = never use the browser |
| `search.filters.freshness_days` | int | Postings older than this are dropped; also the staleness window in `search.status.json` |
| `resume.variants[]` | object | `slug` = file-name stem; `file` is relative to `base_dir`. Free-form slugs (`master`, `ai-product-engineer`, …) |
| `cover_letter.default_channel` | enum | `full` `short` `skip` |

Dates are `YYYY-MM-DD`. Unknown keys must survive every write.

## Ownership

| Section | Primary owner | Read by |
|---------|---------------|---------|
| `global` | all skills (shared) | all |
| `search` | `job-search-expert` | `resume-expert` (role variants) |
| `resume` | `resume-expert` | `job-search-expert`, `cover-letter-expert` |
| `cover_letter` | `cover-letter-expert` | `resume-expert` |

Adding a skill = add one row here. Any skill may update any section under `settings-write.md`.

## Base-dir layout

Pipeline stages, status values, and the send flow: `lifecycle.md`.

```
{base_dir}/
  key-artifacts/{slug}-resume.md                 # master + role base resumes (slug = resume.variants[].slug)
  key-artifacts/{slug}-cover-letter.md           # master + role base cover letters / components
  opportunities/{opp}/                           # one folder per posting; {opp} below
    position-details.md                          # the posting (written by job-search-expert)
    company-details.md                           # company notes and research
    resume.md  resume.pdf                        # tailored working copy; PDF exported by the user
    cover-letter.md  cover-letter.pdf
    resume.sent-{date}.{md,pdf}                  # frozen copies made when sent
    cover-letter.sent-{date}.{md,pdf}
    preps.md                                     # interview preparation
    interviews.md                                # rounds log (shape: lifecycle.md)
  search.status.json                             # search progress (job-search-expert)
```

## One folder per posting

A role open in several cities or countries is one opportunity folder with a `locations` list in `position-details.md`, not one folder per place. Pay is stored per location. City never appears in a name; countries do. Grouping and update rules: `job-search-expert` `refs/actions/search.md`.

## Opportunity folder name

`{opp}` = `{posted}.{company}.{role}.{countries}`. Dates lead the name so folders sort by age and old ones are easy to delete.

- `{posted}`: the posting's publication date, `YYYY-MM-DD`. Not stated by the posting → the found date (today), as a folder-name fallback only; never write the fallback into frontmatter. Frontmatter `posted` in `position-details.md` is the stated date, else `unknown`.
- `{countries}`: lowercase ISO codes of the posting's matching locations, sorted, joined by `-` (`pt-de`). More than 3 → `multi`. Remote with no country → `remote`.
- `{countries}` is fixed when the folder is created. A location found later is added to `position-details.md` (`locations`, `countries`) and the folder name stays; the name is a creation-time label, not a live index.
- Sent dates live in the file names inside the folder (`resume.sent-2026-12-12.pdf`), so a folder shows when each version went out.

## Slug rule

`{company}` and `{role}`: lowercase ASCII, accents folded, non-alphanumerics → `-`, runs collapsed, trimmed, max 40 chars each. Same `{opp}` for a different posting URL → append `-2`, `-3` to the folder name.

## Migration

None yet. A future `version: 2` adds a numbered migration here before any skill writes it.
