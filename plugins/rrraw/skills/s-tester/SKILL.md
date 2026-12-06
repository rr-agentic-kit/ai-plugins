---
name: s-tester
description: /s-tester — flag-driven test excellence via refs/executors/*; also via rr-builder --tester or review test lane.
disable-model-invocation: true
allowed-tools: Read, Write, Edit, Grep, Glob, Bash, Task, AskUserQuestion, TodoWrite
---

# s-tester (runtime)

**Human overview:** [README.md](README.md)

## Purpose

Normalize test flags into a canonical payload, delegate to one phase executor or deterministic phase chain, and emit structured output. Skill owns routing, epoch loops, and exhaustiveness gates — executors run one phase each.

## When to use

- Test assess, gap identification, write/fix/migrate, flaky triage via **rr-builder** `--tester` (full-skill handoff) or **s-review** test lane
- Also loaded under **rr-builder** orchestration: **plan** stage = knowledge refs for step assessment; **build** stage = full skill (tests for the step)
- `--init` stack discovery and `CLAUDE.md` patch

## When not to use

| Need | Use instead |
|------|-------------|
| Production code standards | **s-coder** |
| OWASP / secrets audit | **s-security** |
| MR inline POST | **s-ci** after **s-review** `--ci` |

## Procedure

TodoWrite `merge: false` with ids `resolve`, `load`, `route`, `determinism`, `format` when chain length > 1; single-shot N/A for `--assess` / `--init`.

1. **resolve** — Read [refs/input-resolution.md](refs/input-resolution.md); normalize flags and prompt into canonical payload. Done: payload with exactly one primary action (or `--init` exclusivity satisfied).
2. **load** — Read refs from **Shared refs** table below as each phase requires; do not preload all refs. Done: phase-required refs Read.
3. **route** — Map action to executor or chain (see **Action routing**); invoke via `Task` with `subagent_type: generalPurpose`, `model` per [refs/agent-model-classes.md](../../refs/agent-model-classes.md) and [refs/agent-index.md](refs/agent-index.md), Caller Load from `skills/s-tester/refs/executors/<phase>.md`, and `PhaseInput` per [refs/contracts.md](refs/contracts.md). Done: Task invoked per agent-index.
4. **determinism** — After each agent, apply hooks in [refs/determinism.md](refs/determinism.md); block completion when verify or oracle gates fail.
5. **format** — Adapt output via [refs/output-formats.md](refs/output-formats.md) for `--output` mode. Done: status + findings per contract.

Executors under `refs/executors/` are function-style: they receive normalized payload, return typed output, and do not own routing or continuation. Spawn table: [refs/agent-index.md](refs/agent-index.md).

## Exhaustiveness doctrine

Full rules (enumerate all files, maintain→exclude→add ordering, residual gates, epoch budget): [refs/determinism.md](refs/determinism.md) and [refs/shared-heuristics.md](refs/shared-heuristics.md).

## Action routing

Flag→agent mapping and chain expansion: [refs/input-resolution.md](refs/input-resolution.md) §Primary action flags + §chain expansion.

Multi-phase chain exit rules and orchestration gates: [refs/determinism.md](refs/determinism.md).

## Shared refs (load on demand)

| Ref | Owns |
|-----|------|
| [input-resolution.md](refs/input-resolution.md) | Flag parsing, NL intent, conflict matrix, precedence, normalized payload schema |
| [contracts.md](refs/contracts.md) | Phase input/output/error schemas per agent |
| [determinism.md](refs/determinism.md) | Ordering, retries, epoch exit, merge rules, verify gates |
| [output-formats.md](refs/output-formats.md) | md / text / json adapters; status merge |
| [shared-heuristics.md](refs/shared-heuristics.md) | Cross-phase verdict rules (assess, identify-missing, flaky) |
| [init-mode.md](refs/init-mode.md) | `--init` workflow, question/suggestion protocol, completion criteria |
| [claude-md-schema.md](refs/claude-md-schema.md) | `CLAUDE.md` section contract and idempotent patch rules |
| [report-template.md](refs/report-template.md) | Markdown table schemas for `md` output |
| [coverage-exclusions.md](refs/coverage-exclusions.md) | Non-testable taxonomy, stack exclusion patterns, verify rules |
| [agent-index.md](refs/agent-index.md) | Packaged agent path fallback for Task delegation |
| [test-types.md](refs/test-types.md) | Pyramid and test-type evaluation |
| [java-test.md](refs/java-test.md) | Java/JUnit patterns |
| [python-test.md](refs/python-test.md) | pytest patterns |
| [react-test.md](refs/react-test.md) | React Testing Library |
| [vue-test.md](refs/vue-test.md) | Vue Test Utils |
| [playwright.md](refs/playwright.md) | E2E Playwright |
| [severity-triage.md](refs/severity-triage.md) | Review lane Challenge binding |

Phase-specific tactics stay in `refs/executors/*` — skill does not duplicate executor steps.
