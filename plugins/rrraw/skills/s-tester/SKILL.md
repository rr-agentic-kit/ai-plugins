---
name: s-tester
description: s-tester — flag-driven test excellence via refs/executors/*; also via rr-builder --tester or review test lane.
allowed-tools: Read, Write, Edit, Grep, Glob, Bash(python3 skills/s-tester/scripts/*), Task, AskUserQuestion, AskQuestion, TodoWrite
---

# s-tester (runtime)

**Human overview:** [README.md](README.md)

**Scripts:** deterministic helpers — [scripts/README.md](scripts/README.md).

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

**Delivery channels:** Prefer AskQuestion for `AMBIGUOUS_ACTION` and `--init` exclusivity clarifications. Text-mode: same options as short prose; do not stall waiting for a widget.

**Missing-ref fallback:** If a required Load path in **Shared refs**, `refs/executors/<phase>.md`, or a script invoke below is missing/unreadable → **stop:** `missing ref: <path>`. Do not invent procedure from memory.

1. **resolve** — From plugin root run `python3 skills/s-tester/scripts/resolve_input.py -- <flags>` (or `--nl '…'`). Parse stdout `NormalizedPayload` JSON; exit **2** → stop with PhaseError (do not invent a second primary). Contract: [refs/input-resolution.md](refs/input-resolution.md). Done: payload with exactly one primary action (or `--init` exclusivity satisfied).
2. **load** — Read refs from **Shared refs** table below as each phase requires; do not preload all refs. Done: phase-required refs Read.
3. **route** — Map action to executor or chain (see **Action routing**); invoke via `Task` with `subagent_type: generalPurpose`, `model` per `refs/agent-model-classes.md` (plugin root) and [refs/agent-index.md](refs/agent-index.md), Caller Load from `skills/s-tester/refs/executors/<phase>.md`, and `PhaseInput` per [refs/contracts.md](refs/contracts.md). Done: Task invoked per agent-index.
4. **determinism** — Before assess/identify-missing/plan: run `python3 skills/s-tester/scripts/expand_scope.py --root <REPO> --scope <kind> […]` and use sorted lists (do not invent path walks). After each agent, apply hooks in [refs/determinism.md](refs/determinism.md); for identify-missing run `python3 skills/s-tester/scripts/reconcile_missing.py --assess <assess.json> [--missing <missing.json>]` and hard-stop when `enumeration_complete` is false. Block completion when verify or oracle gates fail. Coverage exclude verify: `python3 skills/s-tester/scripts/coverage_verify.py …` per [refs/coverage-exclusions.md](refs/coverage-exclusions.md).
5. **format** — For `--output md`: emit lean findings JSON per [refs/templates/reports/tester-report.schema.json](refs/templates/reports/tester-report.schema.json) → `python3 skills/s-tester/scripts/render_tester_report.py --in … --out …` (exit **2** → fix JSON, re-run; do not paste table scaffolding). Other modes: [refs/output-formats.md](refs/output-formats.md). Done: status + findings per contract.

Executors under `refs/executors/` are function-style: they receive normalized payload, return typed output, and do not own routing or continuation. Spawn table: [refs/agent-index.md](refs/agent-index.md).

## Exhaustiveness doctrine

Full rules (enumerate all files, maintain→exclude→add ordering, residual gates, epoch budget): [refs/determinism.md](refs/determinism.md) and [refs/shared-heuristics.md](refs/shared-heuristics.md).

## Action routing

Flag→agent mapping and chain expansion: [refs/input-resolution.md](refs/input-resolution.md) §Primary action flags + §chain expansion.

Multi-phase chain exit rules and orchestration gates: [refs/determinism.md](refs/determinism.md).

## Shared refs (load on demand)

| Ref | Owns |
|-----|------|
| [input-resolution.md](refs/input-resolution.md) | Flag/NL contract + NormalizedPayload schema (CLI owns invent) |
| [contracts.md](refs/contracts.md) | Phase input/output/error schemas per agent |
| [determinism.md](refs/determinism.md) | Ordering, retries, epoch exit, merge rules, verify gates |
| [output-formats.md](refs/output-formats.md) | md / text / json adapters; lean→render for md |
| [shared-heuristics.md](refs/shared-heuristics.md) | Cross-phase verdict rules (assess, identify-missing, flaky) |
| [production-fidelity.md](refs/production-fidelity.md) | On-demand fidelity/isolation probes when extract/install/… signals present |
| [guard-predicates.md](refs/guard-predicates.md) | On-demand guard-predicate probes when a changed guard is in scope |
| [emit-tests.md](refs/emit-tests.md) | On-demand: tests of product events, when the diff or the task has some |
| [story-tests.md](refs/story-tests.md) | On-demand: tests on workbench stories, when the diff changes a component or a story and the repo has a workbench, or the task has **Stories** that are not `n/a` |
| [init-mode.md](refs/init-mode.md) | `--init` workflow, question/suggestion protocol, completion criteria |
| [claude-md-schema.md](refs/claude-md-schema.md) | `CLAUDE.md` section contract and idempotent patch rules |
| [report-template.md](refs/report-template.md) | Human layout notes — scaffolding SoT is schema + render script |
| [coverage-exclusions.md](refs/coverage-exclusions.md) | Non-testable taxonomy, stack exclusion patterns, verify helper |
| `skills/s-git/refs/change-context.md` | Impacted-test selection for verify; untested changed symbols as identify-missing leads |
| [agent-index.md](refs/agent-index.md) | Packaged agent path fallback for Task delegation |
| [test-types.md](refs/test-types.md) | Pyramid and test-type evaluation |
| [java-test.md](refs/java-test.md) | Java/JUnit patterns |
| [python-test.md](refs/python-test.md) | pytest patterns |
| [rust-test.md](refs/rust-test.md) | cargo test patterns |
| [react-test.md](refs/react-test.md) | React Testing Library |
| [vue-test.md](refs/vue-test.md) | Vue Test Utils |
| [playwright.md](refs/playwright.md) | E2E Playwright |
| [severity-triage.md](refs/severity-triage.md) | Review lane Challenge binding |

Phase-specific tactics stay in `refs/executors/*` — skill does not duplicate executor steps.
