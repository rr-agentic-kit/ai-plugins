# Review brief — output schema

**Audience:** **s-review** step 3b.

## Path

`REVIEW_DIR/brief.md` — see [artifacts.md](artifacts.md).

**Callback:** `Brief written: <path>` — retain **`BRIEF_PATH`**.

## Required body

```markdown
# Review brief
SOURCE STATUS: pr=<resolved|absent|unavailable> issue=<resolved|not linked|unavailable|not relevant> wiki=<resolved|not linked|unavailable|not relevant>
BASE: <base_ref> source=<source>   # omit when no local base was resolved
GOAL: <one bounded statement or "unresolved">
TASK: <path of the task file>[, step <n>] | not checked (<reason>)   # omit without a task

## Acceptance and regression signals
## Usage / activation / delivery contract
## Architecture and boundaries
## Blast radius
## Related projects, PRs, and contracts
## Open questions
## Out of scope
## Sources
```

## Size cap

**200 lines or 3,500 words**, whichever comes first. Truncation order: GOAL and acceptance first; append `BRIEF TRUNCATED: <N> lower-ranked source detail omitted`.

## Rules

- No CP/AR/test findings — context only.
- **Blast radius** (from `CHANGE_CONTEXT_PATH`, `scope: MR` only): `RISK: <risk>`; top impacted out-of-diff files (≤ 15, production first); `removed_symbols`; `test_gaps` names; `truncated: yes` when the view was capped. Leads for lanes to verify, not findings. `scope: all` → `n/a (scope all)`; `ux` as the only lane → `n/a (ux only)`.
- Cite URLs or repo paths in **Sources**.
- Conflicting PR vs issue acceptance → note both.
