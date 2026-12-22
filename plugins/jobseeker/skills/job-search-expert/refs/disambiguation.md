# Disambiguation

Load at intake. Pick the action and resolve what exists before loading action refs.

## Action routing

| Signals | Action |
|---------|--------|
| `--setup`, "set up", "change countries/roles/companies", "add a job board", "update my criteria" | `--setup` |
| `--search`, "find jobs", "search openings", "any new roles", "continue the search" | `--search` |
| No flag, settings file missing or `search` section empty | `--setup`, then offer `--search` |
| No flag, settings complete | `--search` |
| "apply", "tailor", "cover letter", "resume" | Out of scope → name `resume-expert` / `cover-letter-expert` |

Conflicting verbs ("set up and search"): run setup first, then search. State that order once.

## Settings state

| State | Detection | Route |
|-------|-----------|-------|
| **Missing** | No file at the settings path | Setup, scope per `refs/shared/setup.md` |
| **Partial** | File exists; `search.countries` or `search.roles` empty | Setup for `search` only |
| **Complete** | Countries, roles, and `global.base_dir` set | Search |
| **Newer version** | `version` above 1 | Stop (SKILL Stop rules) |

## Defaults

- Audience: senior+ SWE / AI / ML
- Region: EU boards baseline (`refs/reference/job-boards.md`); other regions only via setup research
- Language: first entry of `global.languages`
