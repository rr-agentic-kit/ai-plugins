# s-coder

Production code standards lane for **rr-builder** — SOLID, CPNNN, architecture, observability, language refs.

## Why

Implementation and code-lane review need one place for production principles so findings map to stable **CPNNN** IDs and a mandatory architecture section. Done when scoped source matches loaded refs or the CP + Architecture report is emitted.

## What

Applies principles to **application source** only (implement, refactor, or code-lane assess). Language tutorial refs load on demand from extensions and build files. Three more load by what the change does: component stories (`refs/workbench.md`), product events (`refs/instrumentation.md`), and flags, kill switches and changes in steps (`refs/feature-flags.md`).

**Out of scope:** test strategy/gaps (**s-tester**); OWASP depth (**s-security**); MR inline POST (**s-ci**).

## When

### Use when

- Implement or refactor via **rr-builder** `--coder` or **s-review** code lane
- Builder orchestrate **plan** (knowledge load, no execute) or **build** (full skill + tests via s-tester; drive/scope per parent)
- Code-lane review needing CP findings and mandatory `## Architecture`

### Avoid when

- Test gaps / MISSING verdicts → **s-tester**
- OWASP / exploitability → **s-security**
- MR inline POST alone → **s-ci** after **s-review** `--ci`

## Philosophy

- **CPNNN findings over ad-hoc prose** — every finding maps to a stable **CPNNN** id so fixes and reviews stay traceable
- **Rubric + severity triage, then Challenge** — findings pass `refs/compliance-rubric.md` mapping and `refs/severity-triage.md` triage before they are reported
- **Application source only** — production code rules; test strategy stays **s-tester**
- **Architecture is mandatory** — a code report without `## Architecture` is incomplete
- **Inline fix path** — fixes apply in the parent session; no Task fan-out for code fixes

## Constraints

- Dedicated test paths excluded from production findings
- Review maps via `refs/compliance-rubric.md` + `refs/severity-triage.md`
- Fix path is inline in the parent session
- Loaded with `disable-model-invocation: true` — parent **Read** only

## Notes

Load matrix and Required Knowledge live in [SKILL.md](SKILL.md). **s-tester** may load this skill so test code matches implementation rules.
