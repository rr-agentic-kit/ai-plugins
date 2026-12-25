# Pack: dead code, comments, names (phase 7)

**Band:** `polish` (with stack-obs) · **Phase:** 7 residual · **Mandatory LLM after tools**

## Load (only if not already in session)

- Tool seeds for unused/naming already from `pack-tool-map.md` / `tools.md`

## Procedure

1. Start from tool `dead_code` / `naming` seeds (do not re-run full tool suite unless orchestrator asks)
2. LLM residual: unused imports, locals and private helpers that tools missed → `dead_code`
3. Stale or redundant comment (**CP018**), comment that says what the code does (**CP016**) → `stale_comment`; vague name that needs the comment → `naming` (**CP009**)
4. Names against the conventions of the language or project → `naming` (**CP013**); format → `format`

## Row only when

- `dead_code`: import, local or clearly private helper without any use. A public, exported, reflective, framework-wired or config-driven symbol gives no row
- `stale_comment`: the code shows that the comment is wrong or adds nothing
- `naming`: the name is not published

A README or module doc that contradicts the code, or a missing explanation, gives no row.

## Checklist

- [ ] Tool emptiness ≠ skip residual
- [ ] Empty array valid only after a real LLM residual pass

## Output shape

`{file, line, phase: 7, type, rule, description}`
