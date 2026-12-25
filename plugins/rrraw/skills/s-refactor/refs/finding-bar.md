# Finding bar and rule list

**Purpose:** What counts as a finding in a refactor run, and which phase looks for each rule. **Audience:** collector (inline or `Task`), triage and execute. This list is complete: the rubric of `s-coder` is for reviews and is not loaded here.

## Behavior test

A refactor reorganizes the code. For every input the output stays the same: nothing is added, removed or changed.

- **Output** = return values, errors thrown, side effects and their order, and published contracts (API, schema, CLI, configuration, exports used outside the repository).
- **Not output:** log lines, names and structure that only the repository uses, comments, format, speed.
- **One outcome:** a finding is something to fix. The code and its callers do not prove that the output stays the same → **no row, no note, no question**.
- A bug, a doubtful decision or a missing feature (validation, error handling, guard, metric, trace, new log) gives no row. The code keeps it, or keeps not having it. **s-review** judges behavior and merit.
- Old code counts like new code. Callers outside the repository are the limit, not age.

## What counts

| Source | `rule` value | Bar |
|--------|--------------|-----|
| Rule of § Rule list | its id | *Look for* and *Row only when* both hold |
| Prefer/Avoid of the principles or of a loaded language ref | `<ref> §<heading>` | The code is on the Avoid side |
| Tool or linter hit | the rule name of the tool | Reported in a scoped file, also as warning or info |
| Unused code, format | `dead-code`, `format` | `pack-dead-docs.md` |
| Judged gain | `judged` | No rule names it, and `description` states a concrete gain: fewer branches, less code, less state, a name that says more. Taste without a gain is not a finding |

- The behavior test applies to every source.
- **Severity plays no part.** Style is fixed like anything else.
- **One row per defect.** A tool and the LLM pass find the same defect → keep one row, with the id of § Rule list when one matches, and take its phase and `type` from there. Two listed rules match → the more specific one.
- **`line`** = the first line of the code that the fix changes; for a whole function or class, its declaration line, as tools report it. So the fingerprint is the same in every epoch.
- A rule that § Rule list lacks is not looked for, also when the rubric has it.

## Judged gains

- `type: judged_gain`; `phase` = the phase of the pack that found it.
- Look for them only in `JUDGED_FILES`: all scoped files in epoch 1, then only the files with verified edits in the previous epoch. Rules are checked in every file in every epoch.

## No reversal

The orchestrator applies this **before it writes the assess artifact**, against the manifests of all earlier epochs. Compare the code, not the line number, because lines move. Drop the row when:

- its fix would undo a `verified` item; or
- the same item already ended as `dropped`; or
- it is a judged gain that already ended as `no_progress`.

## Rule list

Every rule has one owner phase. **CP022** has two: size in 3, cohesion in 4.

| Rule | Phase | `type` | Look for | Row only when |
|------|-------|--------|----------|---------------|
| CP002 | 1 | `nesting` | Control flow nested more than 2 levels | — |
| CP003 | 1 | `magic_number` | Unnamed literal with a business or protocol meaning; not `0`/`1` as index | — |
| CP011 | 1 | `nesting` | One-line `if (…) return` | The language has braces and its formatter allows the block |
| CP025 | 1 | `magic_number` | Same literal 2+ times in a file or 3+ times across modules | Domain literal; a driver or vendor id is CP024 |
| CP031 | 1 | `repeated_expression` | Same call or expression evaluated 2+ times in one scope | The call is idempotent and no branch needs a fresh value |
| CP033 | 1 | `shadowed_name` | Inner name that hides an outer one still in use | — |
| CP004 | 2 | `god_method` | Function over 20 lines, or orchestration mixed with I/O or parsing | Over about 15 lines or more than one purpose; not a keep-alive of the process |
| CP021 | 2 | `long_params` | More than 3 parameters | All callers are in the repository |
| CP022 | 3 | `god_class` | Over 300 lines, high fan-out or coupling | — |
| CP022 | 4 | `mixed_responsibility` | Type with several domains, or two paths for the same job | All callers of the path that goes away are in the repository |
| CP015 | 4 | `mixed_responsibility` | Method with 2+ of: input check, domain rule, persistence, event | The order of the side effects stays the same |
| CP001 | 4 | `boundary` | Inheritance used to share behavior | Not required by a framework; no subclass outside the repository |
| CP010 | 4 | `over_engineering` | Layer, option or flag that nobody uses | No caller or configuration uses it, and it is not published |
| CP012 | 4 | `boundary` | Domain type only in a technical-layer folder | The import path is not published |
| CP014 | 4 | `boundary` | Shared module with domain logic, or with fewer than 3 users | The import path is not published |
| CP024 | 4 | `boundary` | Caller branches on a driver, vendor or dialect id | The branch can move into the owning adapter with the same result |
| AR001 | 4 | `boundary` | Code crosses a documented or established layer | The move changes no published contract |
| CP005 | 5 | `dry` | Same 3+ lines in 3+ places | The copies do the same; never at 2 uses |
| CP006 | 5 | `mutation` | Function changes its argument | No caller reads the changed argument afterwards |
| CP030 | 6 | `visibility` | Wider visibility than the callers need | `pack-visibility.md` |
| CP009 | 7 | `naming` | Vague name that needs a comment | Not a published name |
| CP013 | 7 | `naming` | Name against the convention of the language or project | Not a published name |
| CP016 | 7 | `stale_comment` | Comment that says what the next line does | — |
| CP018 | 7 | `stale_comment` | Obvious, redundant or stale comment | — |
| CP008 | 8 | `error_handling` | Exception used for an expected branch | It never leaves the code that the fix changes |
| CP019 | 8 | `language_ref` | Repeated null or optional guard on an internal path | The guard is proven to be unreachable |
| CP020 | 8 | `language_ref` | Same value validated again | The second check is proven never to fail |
| CP027 | 8 | `observability` | Existing log line: concatenated text, wrong level, missing fields, noise, other logger than its peers | The log line exists |
| CWE-532 | 8 | `observability` | Secret or personal data in an existing log line | Omit the field, or use the redactor that peers use |
