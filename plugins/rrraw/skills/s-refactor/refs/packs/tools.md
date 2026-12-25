# Refactor Collector: Tool → Phase Mapping

When Checkstyle, Biome, or Spotless are configured, run them and map output to phases. Use for what they report; the LLM packs always run too (see below). Other linters of the project run in phase 8 (`pack-stack-obs.md`).

**Orchestrator:** Prefer one tool pass at setup (seed buckets). Re-run on touched files after structural phases **1–5** before **6–8**. Band pack: `pack-tool-map.md`.

## Checkstyle (Java)

| Checkstyle Rule / Category                          | Phase | Notes |
| --------------------------------------------------- | ----- | ----- |
| MagicNumber, AvoidLiteralsInIfCondition             | **1** | Local clarity — magic numbers/strings |
| SimplifyBooleanExpression, SimplifyBooleanReturn    | **1** | Local clarity — early returns, nesting |
| MethodLength (>20)                                  | **2** | God methods |
| ClassDataAbstractionCoupling, ClassFanOutComplexity | **3** | God classes (size/fan-out) — **not** 4 |
| HiddenField, ParameterAssignment                    | **5** | DRY / duplication hints |
| UnusedImports, UnusedLocalVariable (or similar)     | **7** | `dead_code` — unused imports/locals |
| ConstantName, LocalVariableName, MethodName         | **7** | Naming |

**Run**: `mvn checkstyle:check` or `mvn verify -Dcheckstyle` (if plugin configured)  
**Output**: XML; parse `file`/`line`/`source` (rule key) / `message`

## Biome (JS/TS)

| Biome Rule                                | Phase | Notes |
| ----------------------------------------- | ----- | ----- |
| noMagicNumbers                            | **1** | Local clarity — magic numbers |
| useSimplifiedLogicExpression              | **1** | Local clarity — early returns |
| complexity/noExcessiveCognitiveComplexity | **2** | God methods |
| —                                         | **3** | No direct class-size; LLM via `pack-local-struct.md` |
| —                                         | **4** | No tool substitute — `pack-cohesion.md` |
| noDuplicateParameters                     | **5** | DRY |
| —                                         | **6** | No tool substitute — `pack-visibility.md` |
| noUnusedImports, noUnusedVariables        | **7** | `dead_code` — unused imports/locals/params |
| useNamingConvention                       | **7** | Naming |
| —                                         | **8** | No tool substitute — `pack-stack-obs.md` |

**Run**: `npx biome check .` or `npm run lint` (if biome script)  
**Output**: JSON; parse `diagnostics` with file, line, rule_id, message

## Spotless (Format)

| Spotless          | Phase | Notes |
| ----------------- | ----- | ----- |
| Format violations | **7** | Style/naming polish; low priority |

**Run**: `mvn spotless:check` or `./gradlew spotlessCheck`  
**Output**: Format-only; map to phase 7 as polish. Not primary for SRP/DRY.

## Code graph (any language the graph parses)

Run via **s-git** `change_context.py` (`skills/s-git/refs/change-context.md`; install-confirm gate applies), same target as `scope.json`, then `tool_seed.py crg`:

| View | Phase | Notes |
| ---- | ----- | ----- |
| `hotspots --min-lines 40` (Function) | **2** | `god_method` |
| `hotspots --min-lines 300 --kind Class` | **3** | `god_class` (size only — not cohesion) |
| `dead-code` | **7** | `dead_code`, `_private` symbols only — graph misses reflection / DI / entry points |

**Run**: `python3 skills/s-git/scripts/change_context.py hotspots --target <scope> --min-lines 40 --out REFACTOR_DIR/seed-hotspots.json` (likewise `dead-code`, Class hotspots)
**Output**: change-context result JSON; parse with `tool_seed.py crg`

## Phase 3 vs 4 (tool boundary)

- **3 (red size):** Coupling / fan-out / >300 LOC — tools above + LLM via `pack-local-struct.md`. Emit `god_class` only here.
- **4 (cohesion):** No tool substitute — `pack-cohesion.md`. Do **not** re-emit LOC/fan-out as cohesion.

## LLM packs (not duplicated here)

| Gap | Pack |
|-----|------|
| Phases 1–3, 5 after tools | `pack-local-struct.md` |
| Phase 4 cohesion | `pack-cohesion.md` |
| Phase 6 visibility / CP030 | `pack-visibility.md` |
| Phase 7 residual after unused tools | `pack-dead-docs.md` |
| Phase 8 language + observability | `pack-stack-obs.md` |

**Tool emptiness ≠ skip:** the LLM pass is mandatory for all phases 1–8.
