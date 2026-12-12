# Search status file

SoT for `{base_dir}/search.status.json`. It records which units finished, and when, so a long search can stop and resume.

## Shape

```json
{
  "version": 1,
  "criteria": {
    "countries": [], "roles": [], "companies": {}, "filters": {}
  },
  "run": { "id": "2026-12-12-1", "started": "2026-12-12", "updated": "2026-12-12", "state": "running" },
  "units": {
    "linkedin|PT|ai-engineer": {
      "state": "done",
      "completed": "2026-12-12",
      "cursor": "",
      "found": 12, "written": 4, "updated": 1, "dupes": 5, "dropped": 3,
      "note": ""
    }
  },
  "seen_urls": { "https://example.com/jobs/123": { "slug": "2026-12-01.stripe.ai-engineer", "location": "PT|Lisbon", "first_seen": "2026-12-12" } }
}
```

| Field | Rule |
|-------|------|
| `criteria` | Verbatim copy of `search.countries`, `roles`, `companies`, `filters` at run start. Compared by value; no hash |
| `run.state` | `running` · `interrupted` · `complete`. A `running` file found at start means the previous run was cut off: treat as `interrupted` |
| `units[].state` | `pending` · `done` · `partial` · `failed` · `skipped` |
| `units[].cursor` | Where a `partial` unit stopped: result page, or the last candidate URL handled |
| `units[].note` | Reason for `failed`, `skipped`, or a manual-check link |
| `seen_urls` | One entry per location URL; `slug` is the opportunity folder name, `location` is `CC|city`. Cross-run dedupe index. Survives re-search. Result files stay the content SoT |

Dates are `YYYY-MM-DD`; run id = date + `-` + run count that day.

## Write rules

- Create at `js-s1`; update **after every unit**, not at the end. A cut-off loses at most one unit.
- First write at `js-s1` is one Write with the complete JSON; it must parse. After that, update with **Edit**: replace only the finished unit's entry and add its new `seen_urls` lines. Never re-Write the whole file mid-run.
- Unit order and staleness are defined once here (see Staleness) and in `refs/actions/search.md` `js-s2`.
- Never write a unit `done` before its result files are written.

## Staleness

A `done` unit is **stale** when `completed` is older than `search.filters.freshness_days`. Stale units run again like `pending`.

## Gate `search-resume`

Run when the file exists. Compare `criteria` to current settings by value.

| Situation | Default | Say |
|-----------|---------|-----|
| `run.state ≠ complete`, criteria equal | Continue | "Previous run stopped at N of M units." |
| `run.state = complete`, criteria equal | Re-search | "Last run finished on {date}." |
| Criteria differ | Re-search stale units | Name which criteria changed |

Options (AskQuestion; same options as text):

| Choice | Effect |
|--------|--------|
| **Continue** | Run `pending`, `partial` (from `cursor`), `failed`, and stale units only |
| **Re-search** | Set the chosen units (all, or a site / country / role subset) to `pending`. Keep `seen_urls`, so only new postings are written |
| **Start over** | Rename the file to `search.status.{run.id}.json`; new file; carry `seen_urls` over |

Under `--auto`: take the default.
