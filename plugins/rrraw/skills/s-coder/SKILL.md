---
name: s-coder
description: Production code standards (SOLID, errors, architecture, language rules). Use when writing, refactoring or reviewing application code. Not for test strategy.
---

# s-coder

**Human overview:** [README.md](README.md)

## Purpose

Apply production code standards (SOLID, CPNNN rubric, architecture, observability, language refs) to **application source** only. Tests and test strategy live under **s-tester**; s-tester loads this skill so test **code** matches implementation rules.

## When to use

- Implement or refactor production/application source via **rr-builder** `--coder` (full-skill handoff) or **s-review** code lane
- Also loaded under **rr-builder** orchestration: **plan** stage = knowledge refs only (no source edits); **build** stage = full skill for the step
- Code lane review with CP finding table and mandatory **`## Architecture`** section

## When not to use

| Need | Use instead |
|------|-------------|
| Test gaps, MISSING verdicts | **s-tester** |
| OWASP / exploitability | **s-security** |
| MR inline POST | **s-ci** after **s-review** `--ci` |

## Procedure

Single-shot implement with known stack: TodoWrite N/A. Delivery channels: N/A — no AskQuestion gates here (parent **rr-builder** owns confirms). Task agents: N/A — path-loaded `Read` only.

1. **load** — Read refs from **Required Knowledge** in order; load language ref when stack is identified. Done: principles loaded before edits or findings.
2. **apply** — For implement/refactor: apply loaded principles and language refs; load [testability.md](refs/testability.md) when tests will follow. When co-editing tests or when **s-tester** loads this skill, apply the assertion rules of the language ref at write time, not after Sonar reports them. For TypeScript `process`/`Buffer` name errors, first run `python3 skills/s-coder/scripts/node_types_probe.py --cwd <pkg-root> --file <file.ts>` (path from the plugin root) and follow **Node types probe** in [typescript.md](refs/typescript.md). For review: full LOAD list; exclude dedicated test paths from production findings. Done: principles applied to scoped source, or review scope enumerated with dedicated test paths excluded.
3. **emit** — When reviewing: map findings via [compliance-rubric.md](refs/compliance-rubric.md); triage via [severity-triage.md](refs/severity-triage.md); emit the CP table, then the Architecture section per [architecture.md](refs/architecture.md). When brief path is set, **Read** it once — do not re-fetch linked tickets. Done: findings or applied changes match loaded refs.

Fix path: inline apply in the parent session. When **s-review** `--fix` routes code findings, follow the review plan steps.

## Required Knowledge

Load via explicit `Read`, in order. Matrix below is intentional — stack detection requires a lookup table, not prose.

1. **Universal (always)** — [code.principles.md](refs/code.principles.md). If no language ref matches, apply principles only.
2. **Review / classification (when reviewing)** — `skills/s-review/refs/maintenance-hunk-exclusion.md` (path from the plugin root; its drop rules run before any rule is mapped), then [compliance-rubric.md](refs/compliance-rubric.md). For SRP/cohesion (**CP022** / **CP015**), also [srp-cohesion.md](refs/srp-cohesion.md). For test seams (**CP015** / **CP004** / **CP024** / **CP022**), [testability.md](refs/testability.md). For architecture (**AR001**–**AR004**), [architecture.md](refs/architecture.md).
3. **Emit / Challenge gate (when reviewing)** — [severity-triage.md](refs/severity-triage.md) after the rubric.
4. **Observability (review or refactor)** — [observability.md](refs/observability.md) (**CP027**–**CP029**). Not required for net-new implement-only paths.
5. **Language / framework (additive)** — When stack is identified. **The project wins:** versions and libraries that it already uses take precedence over a ref; version and library tables are for new choices only. When the project is on a newer major version than the ref, keep the principles and check version-specific APIs in the current docs. For Java, load the highest version ref that is not newer than the project's JDK.

| Stack | Ref |
|-------|-----|
| Java (`.java`) | [java.md](refs/java.md) + version: [java-17](refs/java-17.md) / [java-21](refs/java-21.md) / [java-25](refs/java-25.md) |
| Java or Kotlin + Spring | [java.spring.md](refs/java.spring.md) |
| JPA / Hibernate | [orm-principles.md](refs/orm-principles.md) |
| Kotlin | [kotlin.md](refs/kotlin.md) |
| TypeScript | [typescript.md](refs/typescript.md) |
| React | [react-18.md](refs/react-18.md) |
| React + REST | [react-query.md](refs/react-query.md) |
| React + GraphQL | [react-apollo.md](refs/react-apollo.md) |
| Tauri v2 | [tauri-v2.md](refs/tauri-v2.md) |
| Vue 3 | [vue-3.md](refs/vue-3.md) |
| CSS, Tailwind (`.css`) | [css.md](refs/css.md) |
| Python | [python.md](refs/python.md) |
| Rust | [rust.md](refs/rust.md) |
| Go 1.26+ | [go-1.26.md](refs/go-1.26.md) |
| Any LLM call | [ai-engineer.md](refs/ai-engineer.md) |
| LangChain is a dependency | + [langchain.md](refs/langchain.md) |
| LangGraph is a dependency | + [langgraph.md](refs/langgraph.md) |

6. **By what the change does (additive)** — Only the rows that hold; none for most changes:

| The change | Ref |
|------------|-----|
| Adds or changes a component and the repo has a workbench, or the task has **Stories** that are not `n/a` | [workbench.md](refs/workbench.md) |
| Sends or changes product events, or the task has **Emits** that are not `n/a` | [instrumentation.md](refs/instrumentation.md) |
| Is behind a flag, needs a kill switch, or changes a contract, schema or event that old and new versions share | [feature-flags.md](refs/feature-flags.md) |
