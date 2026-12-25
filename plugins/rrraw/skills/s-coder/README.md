# s-coder

The production code lane of **rr-builder**: SOLID, the CPNNN rules, architecture, observability and refs per language.

## Why

Writing code and reviewing it need the same principles, in one place, so that every finding points to a stable **CPNNN** id and every review has an architecture section. It is done when the code in scope follows the loaded refs, or when the report with CP findings and Architecture is written.

## What

Applies principles to **application source** only (implement, refactor, or code-lane assess). Language tutorial refs load on demand from extensions and build files. Three more load by what the change does: component stories, product events, and flags, kill switches and changes in steps.

## When

### Use when

- Implement or refactor via **rr-builder** `--coder` or **s-review** code lane
- The **plan** stage of the builder (knowledge only) or its **build** stage (full skill, with tests through s-tester)
- Code-lane review needing CP findings and mandatory `## Architecture`

### Avoid when

- Test gaps / MISSING verdicts → **s-tester**
- OWASP / exploitability → **s-security**
- MR inline POST alone → **s-ci** after **s-review** `--ci`

## Philosophy

- **Findings have an id.** Every finding maps to a stable **CPNNN** id, so that fixes and reviews can be traced.
- **Triage, then Challenge.** Every finding is classified with the rubric and then challenged on its severity before it is reported.
- **Application source only.** Test strategy stays with **s-tester**.
- **Architecture is mandatory.** A code report without `## Architecture` is incomplete.
- **Fixes are inline.** They are made in the parent session, never in a separate Task.

## Constraints

- Dedicated test paths are left out of production findings
- Model-invocable: the agent may load it itself, a parent **reads** it, or you call it

## Notes

What is loaded when is listed in [SKILL.md](SKILL.md) under Required Knowledge. The rubric is `refs/compliance-rubric.md`, the severity check `refs/severity-triage.md`. The refs for stories, events and flags are `refs/workbench.md`, `refs/instrumentation.md` and `refs/feature-flags.md`. **s-tester** may load this skill so test code matches implementation rules.
