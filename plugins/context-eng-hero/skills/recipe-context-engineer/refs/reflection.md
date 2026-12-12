# Reflection (internal)

Mandatory on paths that use `refs/actions/shared-write-gates.md`, after **Static gate** and before **Pre-ship gate**, on the **written** target content. Produces a compact reflection block per `templates/reflection.template.md`—not a full `templates/audit-output.template.md` report.

## Ref index (Read at step)

| Ref | When |
|-----|------|
| `failure-patterns.md` | Step 6 (on FAIL) |
| `templates/reflection.template.md` | Step 5 |
| `template-required-map.md` | Step 3 (evidence quotes) |
| Type rubric in `rubrics/<type>.rubric.md` | Step 1 (if not loaded this action) |
| `rubrics/audit-redesign.rubric.md` | Step 2 opportunity scan (dimension ids + rank filter) |
| `improvement-patterns.md` | Step 2 opportunity scan (pattern labels) |

## Harness guidance (evaluate in step 4)

**Reliable:** Observable done conditions; explicit fail signals (`PRE-SHIP FAILED`, `REFLECTION FAILED`); bounded missing-input behavior.

**Consistent:** No contradictory MUST/MUST NOT; same terms across sections; co-loaded refs add unique constraints only.

**Deterministic:** Enumerable choices → AskQuestion; output shape pinned; branches use observable predicates.

## Harness checks (ids)

| id | Severity | PASS when |
|----|----------|-----------|
| `harness.reliable.done-stop` | critical | Every imperative step in Procedure/Progress has done/stop or cites single-shot N/A in one line |
| `harness.reliable.fail-signal` | critical | Failed gates block write with named failure label; no soft-fail language on ship path |
| `harness.consistent.contracts` | major | Inputs/outputs/stop rules align across frontmatter description, contracts, and body |
| `harness.consistent.no-cross-echo` | major | Artifact body does not restate constraints already present in files it loads; co-loaded refs do not duplicate each other |
| `harness.deterministic.inputs` | major | Missing required input behavior is explicit; enumerable forks use AskQuestion or fixed options |
| `harness.deterministic.output` | major | Success/failure outputs are verifiable without rereading the whole repo |
| `harness.deterministic.branches` | major | If/else branches use observable conditions; no unbounded discretion on ship path |

## Procedure

### 1. Type and rubric

- **Outcome:** Artifact type and rubric are loaded.
- **Done when:** Path read; type stated; rubric file read from `rubrics/<type>.rubric.md` (Skill+Ref: also `rubrics/skill-ref.rubric.md`).

### 2. Deep reflect (mandatory narrative, brief)

Before scoring rows, write five bullets (in the reflection output or immediately above tables):

1. **Invoker simulation** — minimal valid input; what the executor does first.
2. **Failure modes blocked** — what bad behavior this artifact must prevent.
3. **Ambiguity scan** — any step or branch two competent agents could interpret differently (cite line or heading if found).
4. **Redundancy scan** — any section that restates a constraint from a ref this artifact loads (cite file + line if found).
5. **Opportunity scan** — any `imp.*` dimension (`rubrics/audit-redesign.rubric.md`) yielding a row that survives improve's rank filter (Impact high|medium; confidence `observed`, or `high` + `hypothesized`; Absorb `fix`|`redesign`), scoped per SKILL **Write-path priority**. Cite evidence anchors; record survivors in `### Opportunity checks`.

If ambiguity scan is non-empty, treat related rubric/harness rows as FAIL until the written paths are revised. If redundancy scan is non-empty, treat `harness.consistent.no-cross-echo` as FAIL. If opportunity scan yields a survivor, treat opportunity-clean as FAIL. This is an author-side scan: in `auto` mode the **Independent verify gate** (`actions/shared-write-gates.md`) re-grades the written paths.

### 3. Judgment evaluation

- **Outcome:** Every **Judgment** row in the type rubric is PASS/FAIL with quoted evidence per `template-required-map.md`.
- **Done when:** Same rules as `audit-3-judgment`; do not manually rescore static ids unless script was SKIPPED.

### 4. Harness evaluation

- **Outcome:** Every harness row above is PASS/FAIL with evidence.
- **Done when:** All `harness.*` ids evaluated.

### 5. Merge and verdict

- **Outcome:** Reflection block emitted; pass/fail known.
- **Done when:** Output matches `templates/reflection.template.md`; **PASSED** only if all judgment + harness + opportunity-clean rows PASS.

### 6. On FAIL

- Map FAIL ids to `failure-patterns.md` labels (compliance/harness) or `improvement-patterns.md` (opportunity survivors).
- Apply **minimal** edits to the written paths (same scope as the hosting action)—or route redesign if clearing an opportunity requires outcome/audience/capability change.
- Re-run from **Static gate** (cap 2 cycles per `shared-write-gates.md`).

## Stop

- Do not skip reflection because pre-ship will run later—reflection owns rubric depth + opportunity-clean; pre-ship owns binary orchestration/safety/discovery.
- Do not claim the hosting action done while result is **FAILED**.
