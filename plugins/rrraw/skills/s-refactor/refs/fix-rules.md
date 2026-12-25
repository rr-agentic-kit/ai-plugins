# Refactor fix rules (inline execute)

**Purpose:** How to fix each `type` when executing a manifest. **Audience:** inline fix per `skills/s-refactor/refs/executors/fix.md`; not the collector.

Every listed item is fixed, whatever its severity. Complete one full pass over all listed items of the **current** type before moving to the next. If validation or toolchain fails **twice** for the same edit attempt, mark **`no_progress`**. If an edit turns out to change behavior (**`finding-bar.md`** § Behavior test), restore the code, mark **`dropped`** with the reason and continue. An item whose defect another fix already removed is `executed`, with that fingerprint as `reason`.

## God methods (`god_method`, Phase 2)

- Target: ≤20–30 lines per method; extract one logical responsibility per new function.
- **Do not** stop after one extraction — continue until the method meets the target.

## God classes / large modules (`god_class`, Phase 3)

- Split by responsibility; use facades and clear module boundaries.
- **Continue** until structural findings are **resolved**, not partially.

## Cohesion (`mixed_responsibility`, Phase 4)

- Collapse duplicate paths into one API; extract only when needed. Keep the order of side effects.

## Boundaries and extra layers (`boundary`, `over_engineering`, Phase 4)

- Move or collapse the code and update every caller in the same step.

## Parameters and mutation (`long_params` Phase 2, `mutation` Phase 5)

- Read all callers first (`inline-fix.md` step 5) and update them in the same step.

## Visibility (`visibility`, Phase 6, CP030)

- One step narrower at a time; re-verify compile/tests; **do not** change signatures, logic, or delete symbols.

## Dead code, comments, names (`dead_code`, `stale_comment`, `naming`, Phase 7)

- Remove the unused import, local or private helper; remove or correct the comment so that it matches the code.
- After a rename or move, update the comments and nearby docs that name the old symbol or path. Leave every other doc claim alone.

## Exceptions (`error_handling`, Phase 8)

- Replace the exception with an explicit result only inside the code that throws and catches it. Callers see the same results and errors.

## Language / framework (`language_ref`, Phase 8)

- Apply Prefer/Avoid and MUST from loaded stack refs, including assertion Prefer/Avoid (e.g. TypeScript S5906 most-specific matchers) when execute edits `expect(...)` / assertions.
- **Stylesheets:** the compiled CSS must be the same before and after (`css.md` § Check that a cleanup changed nothing). It differs → `dropped`.
- **Lint exemptions:** in this lane never add one to clear a finding, also where a language ref allows it as a last resort: mark the item `no_progress`. When the fix removes the last code that an existing exemption covered, copy the lint config into the epoch snapshot, delete the exemption in the same change and run the linter again. Roll back the config together with the code.

## Observability (`observability`, Phase 8, CP027, CWE-532)

- Edit **existing** log statements only: parameterized/structured form, level, fields, established logger, noise. Secrets or personal data → omit the field or use the redactor that peers use.
- Add no log site, meter, span, trace id or redact library, and leave existing metrics as they are.

## Judged gains (`judged_gain`, any phase)

- Apply only when the stated gain is still true after the other fixes of the same code; otherwise `no_progress`.
- Never undo an edit of an earlier epoch or of an earlier phase.

## Other types

Fix per phase/order in the manifest (magic numbers, nesting, repeated expressions, shadowed names, DRY, format). Sonar **remediation** rows on **test-only** paths: skip unless the run has a `sonar_seed` naming that path (then § Sonar seed rows). That skip does **not** waive Phase 8 Prefer/Avoid assertion hygiene when execute already touches assertions.

## Sonar seed rows (`sonar_seed`, from **s-ci**)

- Fix each seed row on its path/line (extract, parameterize, simplify; test files included) and verify with the normal tests + lint step.
- The fix would change behavior (e.g. sync-vs-async throw/return semantics) → `dropped`, and return the row to the caller as skipped with reason `behavior_change`. **s-ci** decides about it.
- Report `sonar_seed: {fixed, skipped[]}` in the lean summary/note. Never call **s-ci** (callee only).
