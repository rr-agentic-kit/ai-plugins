# Pack: local structure LLM (phases 1–3, 5)

**Band:** `tool_seed` residual · **Phases:** 1, 2, 3, 5 · **Mandatory LLM after tools:** no tool finds all of these rules

## Load (only if not already in session)

- `skills/s-coder/refs/code.principles.md` (Prefer/Avoid: magic, early returns, functions <20 lines, DRY at 3+)

Limits and `type` per rule: `skills/s-refactor/refs/finding-bar.md` § Rule list.

## Phase checklists

### Phase 1 — local clarity

| Focus | Types |
|-------|--------|
| Magic numbers/strings → named constants; early returns; nesting >2; one binding per repeated call; distinct names | `magic_number`, `nesting`, `repeated_expression`, `shadowed_name` |

- [ ] Unnamed domain literals → constant/enum (**CP003**); the same literal repeated → one definition (**CP025**)
- [ ] Nested if/else >2 → early return / extract (**CP002**); one-line `if (…) return` → braced block where the language has braces and its formatter allows it (**CP011**)
- [ ] Same call or expression evaluated twice in one scope → one local (**CP031**)
- [ ] Inner name that hides an outer one still in use → distinct names (**CP033**)
- One collect covers magic + nesting (former separate bands)

### Phase 2 — god methods

| Focus | Types |
|-------|--------|
| Methods >20 lines / mixed abstraction; more than 3 parameters | `god_method`, `long_params` |

- [ ] Single abstraction level; extract long functions (**CP004**)
- [ ] More than 3 parameters → parameter object, all callers updated (**CP021**)

### Phase 3 — red size

| Focus | Types |
|-------|--------|
| >300 LOC, high fan-out / coupling (**CP022**) | `god_class` |

- [ ] Empty array valid only after a real LLM pass over phases 1, 2, 3 and 5
- [ ] Emit size/fan-out **only** here — never as Phase 4 cohesion
- [ ] Tools: ClassFanOut / ClassDataAbstractionCoupling → seed; LLM LOC when tools missing

### Phase 5 — DRY and mutation

| Focus | Types |
|-------|--------|
| Identical duplication at **3+** uses; mutated arguments | `dry`, `mutation` |

- [ ] Do **not** extract at 2 uses (**CP005**), also not as a judged gain
- [ ] Function changes its argument → return a new value (**CP006**); read the callers first

## Output shape

`{file, line, phase: 1|2|3|5, type, rule, description}` — high-priority first.
