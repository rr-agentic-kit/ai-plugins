# Job boards (EU baseline)

Baseline for `search.sites.enabled`. Setup adds country boards on top (`region-discovery.md`).

## How the ranking was made

No public, comparable data exists on hire outcomes per board, so "best success" cannot be measured. The order is a judgment from:

1. Reach for EU tech roles.
2. Candidate-side quality: salary shown, visa or relocation filters, direct-to-employer apply, matching or recommendation features.
3. Low duplicate and spam rate.

The user may reorder, disable, or add boards in settings. Treat this list as a starting point, not a fact.

## Liveness

Boards merge, rebrand, and close. This list was written without live checks. Setup stamps `verified_at` per board on first use; a board that returns no listings or an error is dropped from `enabled` with the reason in the unit `note`. Example: Otta now lives under Welcome to the Jungle.

## Access classes (expected, not guaranteed)

| Class | Meaning | Search handling |
|-------|---------|-----------------|
| `open` | Listing pages readable without login | WebSearch to discover, WebFetch to read |
| `ats-direct` | Employer's own ATS page | Preferred source for a posting |
| `fetch-blocked` | Pages load in a browser but WebFetch is refused | Manual-check link, or browser when opted in |
| `login-wall` | Content needs an account | Manual-check link, or browser when opted in |

Observed access overrides the expected class. Record it in the unit `note`.

## Top 20

Discover with WebSearch: `site:{domain} {role} {place}`. Do not guess query-string URLs; use a board's own search URL only after seeing it in a fetched page.

| # | id | Board | Domain | EU coverage | Expected access | Why ranked here |
|---|----|-------|--------|-------------|-----------------|-----------------|
| 1 | `linkedin` | LinkedIn Jobs | linkedin.com/jobs | All EU | `login-wall` | Widest EU reach; recruiters active; many roles apply through the employer |
| 2 | `indeed` | Indeed | per-country, e.g. de.indeed.com | All EU, per-country domains | `fetch-blocked` | Highest volume |
| 3 | `glassdoor` | Glassdoor | glassdoor.com | Major EU markets | `login-wall` | Salary ranges and company reviews |
| 4 | `google-jobs` | Google Jobs | google.com (search) | All EU | discovery only | Aggregates boards and ATS pages; use WebSearch, not fetch |
| 5 | `stepstone` | StepStone | stepstone.de and country sites | DE, AT, BE, NL, FR | `open` | Large mid-size and enterprise coverage |
| 6 | `xing` | XING Jobs | xing.com/jobs | DACH | `login-wall` | Professional network for DE, AT, CH |
| 7 | `wttj` | Welcome to the Jungle | welcometothejungle.com | FR and wider EU | `open` | Curated tech and startup roles; company culture pages; matching |
| 8 | `eures` | EURES | eures.europa.eu | All EU | `open` | Official EU portal; cross-border moves and relocation help |
| 9 | `wellfound` | Wellfound | wellfound.com | EU startups | `login-wall` | Startup roles; pay and equity often shown |
| 10 | `landing-jobs` | Landing.jobs | landing.jobs | PT, ES, EU tech | `open` | Tech roles with relocation focus |
| 11 | `arbeitnow` | Arbeitnow | arbeitnow.com | DE | `open` | Visa-sponsorship and relocation filters |
| 12 | `relocate-me` | Relocate.me | relocate.me | EU tech | `open` | Roles that include relocation support |
| 13 | `berlin-startup-jobs` | Berlin Startup Jobs | berlinstartupjobs.com | DE | `open` | Berlin startup scene |
| 14 | `eu-remote-jobs` | EU Remote Jobs | euremotejobs.com | Remote in EU | `open` | EU-remote filter |
| 15 | `join` | Join | join.com | EU | `ats-direct` | Employer-posted roles; free ATS used by many EU SMEs |
| 16 | `hn-hiring` | Hacker News "Who is hiring" | news.ycombinator.com | Global, many EU | `open` | Posted by hirers; monthly thread |
| 17 | `yc-waas` | Work at a Startup | workatastartup.com | Global, some EU | `open` | Founder-direct, YC companies |
| 18 | `himalayas` | Himalayas | himalayas.app | Remote, EU time zones | `open` | Remote roles with region and time-zone filters |
| 19 | `wwr` | We Work Remotely | weworkremotely.com | Remote | `open` | Established remote board |
| 20 | `ats-direct` | ATS-direct search | greenhouse.io, lever.co, ashbyhq.com, workable.com, personio.com, teamtailor.com, recruitee.com, smartrecruiters.com | All EU | `ats-direct` | Freshest postings, no middleman; found through `site:` search |

## Country tier

Added by setup per selected country; not part of the 20. Verify each before enabling.

| Country | Boards |
|---------|--------|
| DE | Bundesagentur für Arbeit Jobbörse |
| FR | France Travail, APEC |
| ES | InfoJobs |
| PT | Net-Empregos |
| PL | Pracuj.pl |
| DK | Jobindex |
| NL | Werkenbij, Nationale Vacaturebank |
| IE | Jobs.ie |
| Non-EU neighbors (only on request) | UK: Reed, Totaljobs · CH: jobs.ch |
