# Pack: visibility (phase 6)

**Band:** `visibility` · **Phase:** 6 · **Mandatory LLM + call-site Grep** (no tool substitute)

## Load (only if not already in session)

1. `skills/s-coder/refs/code.principles.md` § Visibility / encapsulation
2. Stack language refs when known (modifier vocabulary)

## Procedure

1. For each type / method / field / nested type / export in scoped production files: note current visibility
2. **Grep** consumers outside the candidate tighter boundary
3. Emit when a tighter level is safe; cite **CP030**
4. Phase 6 **only narrows** — it deletes nothing. An export without any consumer gives no row in any phase: a caller outside the repository cannot be ruled out

## Row only when

- All proven callers are inside the tighter boundary: same type → private; same package/module → package-private / no-export / `internal` / unexported / `pub(crate)`
- The change is compile-time only and deletes no symbol

Published API, SPI, reflection/serialization, framework DI, another artifact outside scope, or an uncertain external use gives no row.

## Checklist

- [ ] Call-site evidence for every row
- [ ] Empty array valid only after a real LLM + Grep pass

## Output shape

`{file, line, phase: 6, type: "visibility", rule, description}`
