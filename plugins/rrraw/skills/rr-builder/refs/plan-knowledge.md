# Plan-stage knowledge allowlist

**Audience:** `rr-builder` orchestrate **plan** stage only. Fixed Read set, after the context pack ([context-pack.md](context-pack.md)) — do **not** dump s-coder/s-tester full Required Knowledge or language matrices.

## Always Read

1. [feature-branch.md](feature-branch.md) — ensure `feat/{NNNN}-{step}-{short-desc}` **before** writing the plan (**first**, alone if branch may change).
2. Then **one parallel** tool turn for the rest of the allowlist (do not serial-chain these):
   - [../../s-coder/refs/code.principles.md](../../s-coder/refs/code.principles.md)
   - [../../s-tester/refs/shared-heuristics.md](../../s-tester/refs/shared-heuristics.md)
   - [../../s-tester/refs/contracts.md](../../s-tester/refs/contracts.md)
   - [plan-schema.md](plan-schema.md) — output shape before writing the step plan
   - Plus any **Conditional** rows whose predicate holds (same turn)

## Conditional (one hop, only when predicate holds)

| When | Read |
|------|------|
| Task cites architecture / ADR / layered seams (AR-relevant) | [../../s-coder/refs/architecture.md](../../s-coder/refs/architecture.md) |
| Task sends events | `refs/planning/measurement.md` § Names and the chain; `skills/s-coder/refs/instrumentation.md` |
| Step verify needs deterministic fixtures / seed rules | [../../s-tester/refs/determinism.md](../../s-tester/refs/determinism.md) |

## Do not load on plan

- s-coder / s-tester full `SKILL.md` Procedures (implement / test excellence runs)
- Language / framework matrix under `skills/s-coder/refs/` (java, typescript, react-*, …)
- Review-only packs: `compliance-rubric.md`, `severity-triage.md`, `observability.md` (unless this turn is review — it is not)
- `testability.md` (build/implement seam — load under **build**)

## Stop

If the step cannot be planned from this allowlist, record the gap under plan **Open risks** / **Non-goals** and stop — do **not** expand the allowlist ad hoc in the same turn.
