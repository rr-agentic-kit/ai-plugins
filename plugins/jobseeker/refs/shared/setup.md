# Setup (`--setup`)

Shared by every skill in this plugin. Schema: `settings-schema.md`. Write rules: `settings-write.md`.

## Scope per entry point

| Skill | Sections visited |
|-------|------------------|
| `job-search-expert --setup` | `global`, `search`, `resume` (role variants only), `cover_letter` |
| `resume-expert --setup` | `global`, `resume` |
| `cover-letter-expert --setup` | `global`, `cover_letter` |

A skill never asks about sections outside its scope. When a skipped section is empty, close with one line naming the skill that completes it.

## Steps

1. **Preflight.** Resolve the settings path. File exists → read it; setup is an edit, never a reset. Show current values per section before asking to change them.
2. **Seed from resume.** Look for a resume in this order: path or paste the user gave, `{base_dir}/key-artifacts/master-resume.md`, none. When found, extract and *propose*: target roles and seniority, skills for `keywords`, countries from locations, languages. Proposals are defaults the user accepts, edits, or drops. Never write a proposal unconfirmed.
3. **Collect per section** (AskQuestion for enumerable choices, open text for names and lists):

   | Section | Ask |
   |---------|-----|
   | `global` | `base_dir` (default `~/jobseeker`); `name`; `languages` |
   | `search` | Countries (+ cities, work modes, visa need); when any country needs a visa, `visa_unknown` (keep or drop postings silent on sponsorship); remote outside those countries (`remote_anywhere`: enabled + condition); roles (title, seniority, keywords, excludes); companies (specific names and/or general criteria; excludes); filters (comp floor, freshness, max results) |
   | `resume` | Variant slugs and which is default; map each to a `search.roles` entry when one exists |
   | `cover_letter` | Default channel |

4. **Section enrichment.** A section may define extra research in its owner skill (`search` → site investigation in `job-search-expert`). Run it after collect, before write. Skills without the hook skip this step.
5. **Write.** `settings-write.md`. Then, when `base_dir` is new or its folders are missing, create `key-artifacts/` and `opportunities/`.
6. **Close.** List sections set, sections still empty, and the next command.

## Rules

- One question at a time. Prefer proposals the user can accept over blank prompts.
- A blank answer keeps the current value; it never clears one.
- Re-running setup with nothing to change is a valid outcome. Say so and stop.
- Delivery channels: prefer AskQuestion for enumerable choices; when the tool is missing or rejected, ask the same options as numbered prose and wait. Do not stall.
