---
# Triage: change by hand or through the skill
status: new              # new | shortlisted | prepared | applied | interviewing | offer | accepted | rejected | withdrawn | expired (refs/shared/lifecycle.md)
applied_location: unknown  # CC|city, set when status becomes applied
sent: unknown            # YYYY-MM-DD of the latest send

# Identity (never inferred)
company: {Company}
role: {Role title exactly as posted}
level: unknown           # as stated, e.g. Senior, Staff
posted: unknown          # YYYY-MM-DD; matches the file-name prefix; when `unknown`, the prefix is the `found` date
closes: unknown          # application deadline if stated
found: YYYY-MM-DD
language: unknown        # posting language
source: {site id}
url: {primary posting URL}
variant_slug: {matching resume variant, or unknown}

# Fit (per location below; this is the best of them)
fit: strong              # strong | partial
countries: [PT]          # derived from locations

# One entry per place the posting is open and matches settings
locations:
  - country: PT          # ISO 3166-1 alpha-2
    city: Lisbon         # city, `remote`, or `unknown`
    work_mode: hybrid    # remote | hybrid | onsite | unknown
    url: {location-specific apply URL, or the posting URL}
    sponsorship: unknown # yes | no | unknown, from the posting's words for this location
    fit: strong
    comp:                # this location's own range, or `unknown`
      min: 70000
      max: 90000
      currency: EUR
      period: year       # year | month | day | hour
      note: ""           # bonus, equity, "negotiable", as written
---

# {Company} — {Role}

> {One line: what the team builds, what the role owns, and the single strongest reason it fits.}

## Locations

| Country | City | Work mode | Pay | Sponsorship | Fit |
|---------|------|-----------|-----|-------------|-----|
| {…} | {…} | {…} | {min–max currency/period, or unknown} | {yes / no / unknown} | {…} |

Not matching your settings (omitted above): {other places the posting names, or none}

## Why it fits

- {Match to a settings value: role, seniority, keyword, country, work mode}
- {Soft misses, if any}

## Requirements

Numbered so resume-expert's requirement mapping can cite them.

| ID | Type | Requirement (posting wording) |
|----|------|--------------------------------|
| R1 | must | {…} |
| R2 | nice | {…} |

## Responsibilities

- {As stated}

## Description

{Full posting text, verbatim, or a faithful summary marked `summary`. Keep requirement wording intact for ATS matching.}

## ATS keywords

{Terms the posting repeats or stresses, as written}

## Unknowns to check

- [ ] {Field left `unknown` that matters for the decision: pay for a location, visa support (`sponsorship: unknown` where `visa_needed`), language requirement, remote rules}

## Apply

- Link: {apply URL}
- Process / contact: {as stated, else unknown}

## Next

- Tailor resume: `resume-expert` with this file as the JD
- Cover letter: `cover-letter-expert` with this file as the JD
- Tailored files go in this folder: `resume.*`, `cover-letter.*`; sending creates frozen `*.sent-{date}.*` copies
