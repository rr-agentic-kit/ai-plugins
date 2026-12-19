# Glossary

| Term | Meaning (this plugin) | Not confused with | Notes |
|------|----------------------|-------------------|-------|
| tailor | Rewrite master content toward a specific JD (resume or cover) | Generic “customize tone” | Integrity gates still apply |
| master | Canonical resume / cover components before JD-specific rewrite | Team lead / master’s degree | Prerequisite for tailor flows |
| roast | Critical T14-style pass that flags weak or undefended claims | Comedy insult session | Prompt T14 |
| integrity gate | One of the six exit checks that must PASS before any write | CI quality gate | Never fabricate; interview-defensible metrics |
| bullet formula | Structured achievement line shape (XYZ family default) | Free-form prose bullets | See reference formulas |
| claim | Asserted accomplishment or skill that needs evidence | Legal claim / insurance claim | Flag when JD gap has no evidence |
| delivery channel | FULL letter, SHORT note, or SKIP for a posting | Marketing / slack channel | cover-letter-expert intake |
| short note | 2–3 sentence cover alternative when brevity wins | SMS | 40–100 word static band |
| cover-eval | Static + judgment pass on a letter before send | Resume roast (T14) | specialist `evaluate` action |
| complement-not-rehash | Letter adds proof/narrative resume bullets do not repeat | Duplicate keyword stuffing | evidence policy |
| prose gate | humanizer generate/rewrite required for letter body | Inline de-AI only | `humanizer.md` |
| base dir | `global.base_dir` in settings; root of key-artifacts, opportunities | Repo or install directory | Chosen in `--setup` |
| unit | One site × country × role slice of a search; the grain of `search.status.json` | Unit test | Finished units are not searched again |
| result file | `opportunities/{opp}/position-details.md`, one saved posting | Search results page on a board | Source for tailoring |
| manual-check link | Posting or board link the skill could not read, handed to the user | Failed search | Login-wall or fetch-blocked sites |
| settings section | One top-level key (`global`, `search`, `resume`, `cover_letter`) of the shared settings file | Skill setting | Any skill may update any section under the write protocol |
| ATS-direct | Posting read from the employer's own applicant tracking page | ATS keyword parsing of resumes | Preferred source in job-search-expert |
