# Region discovery (setup enrichment for `search`)

Runs after the `search` section is collected and before the write (`refs/shared/setup.md` step 4). Goal: add boards the baseline misses for the user's countries and roles, and confirm the baseline boards are alive.

## Procedure

1. **Seed.** Start from `job-boards.md`: the top 20 plus the country tier for each selected country. Boards already in `search.sites.added` are kept unless step 3 fails them.
2. **Research** per country × role family (cap: 3 searches per pair). Query templates:
   - `best job boards for {role family} in {country}`
   - `{country} tech job board {role family} relocation OR visa`
   - `{role family} jobs {country} site list`
   Role family = the role's `title` reduced to its core noun phrase (for example "AI Engineer"). Use the current year only when it appears in the results you are judging.
3. **Verify** each candidate before proposing it:
   - Fetch the homepage or a listing page; it must return readable content.
   - A search for the role keyword must show at least one listing in or near the country.
   - It must be named by ≥ 2 independent sources, or be an official or employer-run site.
   - Reject: pay-to-apply or pay-to-view boards, scraper sites that copy other boards, pages with no dates, and sites that fail the fetch.
4. **Propose** at most 5 new boards per country. For each: id (kebab-case), URL, region, `why` (one line citing the evidence), the sources that named it, observed access class.
5. **Approve.** Gate `site-approve`, one board at a time. Approved → `search.sites.added[]` + `enabled`, with `verified_at` = today. Declined → `disabled`.
6. **Baseline check.** For each baseline board that failed verification, say so and ask whether to disable it. Never silently remove a board.
7. **Companies.** For each named company in `search.companies.include`, find its careers page or ATS once and note the domain in the diff; the search uses it later. Criteria-only companies are not researched here.
8. **Browser opt-in.** For each enabled board expected to be `login-wall` or `fetch-blocked`, ask `browser-optin`. Yes → add to `search.sites.browser`. Default is no.

## Output into the diff

Sections touched: `search.sites.added`, `enabled`, `disabled`, `browser`. Show before → after like any settings change (`refs/shared/settings-write.md`).

## Limits

- Do not enable a board that was not verified this session.
- Do not store scraped listings during setup; research only.
- If WebSearch is unavailable, skip steps 2–4, enable the baseline for the chosen countries unverified, and say `verified_at` stays empty.
