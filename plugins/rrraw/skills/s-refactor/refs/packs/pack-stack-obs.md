# Pack: language / framework + existing logs (phase 8)

**Band:** `polish` (with dead-docs) · **Phase:** 8 · **Mandatory LLM** (no tool substitute)

## Load (setup once; pack assumes already in session)

1. Detected language/framework refs from coder SKILL matrix (e.g. `.java` → `java.md` + version; Spring Boot → `java.spring.md` + `orm-principles.md`)
2. `skills/s-coder/refs/observability.md` — log rows of Prefer/Avoid and the level matrix only

## Scan procedure

1. Against loaded Prefer/Avoid + MUST (nullness annotations, stack idioms)
2. Run the linters that the project configures (ESLint, Ruff, Clippy, Stylelint, …) with warnings and infos shown, and each check command that a loaded language ref names for a rule (e.g. `rust.md` §10). Never let them write fixes. Keep only the hits in scoped files. Then read the lint config: for each rule that is turned off, check the scoped files for the code it covers, and report what breaks a loaded ref. Default settings and exemptions hide these findings. A command that needs a tool the project lacks → skip it and scan by reading
3. Existing log statements against observability Prefer/Avoid (established logger/redactor, shape, level, noise)
4. Against the other phase 8 rules in `skills/s-refactor/refs/finding-bar.md` § Rule list: control-flow exceptions, unreachable guards, repeated validation
5. `rule`: the id of § Rule list, else the language ref **§heading**. `type`: per rule in § Rule list; `language_ref` for every other stack Prefer/Avoid

## Row only when

The output stays the same (**`finding-bar.md`** § Behavior test). Typical rows: JSpecify instead of Jakarta-as-nullness; a *duplicate* internal guard that boundary validation already covers; an idiom or ordering rule of a language ref (method path for a closure, test module last, `@import` first); shape, level, fields or noise of an **existing** log statement.

Typical non-rows, also when a loaded ref asks for them: new validation or `@Valid`; flipping `@Validated`; other HTTP status or errors; a swallowed exception; a missing timeout, guard, log, meter, span or trace id; metric names and labels; a switch to a library that the project does not use.

## Checklist

- [ ] Tool emptiness ≠ skip
- [ ] Empty array valid only after a real Phase 8 pass

## Output shape

`{file, line, phase: 8, type: "language_ref"|"observability"|"error_handling", rule, description}`
