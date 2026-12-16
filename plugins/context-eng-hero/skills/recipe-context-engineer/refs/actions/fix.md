# Action: fix (internal)

Apply edits so the artifact matches **existing** intent **and** leaves no ranked-eligible opportunity on the whole target. Prefer audit- or test-led FAIL lists; expand plan to whole-artifact opportunity-clean (same-outcome Improve) or route redesign.

## Ref index (Read at step)

| Ref | When |
|-----|------|
| `disambiguation.md` | `fix-1-read` |
| `questioning.md` | `fix-1-read` |
| `fix-intake.md` | `fix-1-read`, `fix-2-plan` |
| `advisory.md` | `fix-2-plan` (scope check only) |
| `ui-brand.md` | `fix-1-read` (banner) |
| `frontmatter-schemas.md` | `fix-3-apply` |
| `design/design-core.md` | `fix-2-plan` |
| `design/skill-design.md` | `fix-3-apply` (skills) |
| `design/command.md` | `fix-3-apply` (commands) |
| `design/agent.md` | `fix-3-apply` (agents) |
| `design/inline-executor.md` | `fix-2-plan`, `fix-3-apply` (`refs/executors/*.md`, `skill.orchestration.agent-inject` FAIL, or Task spawn touch) |
| `templates/executor.template.md` | `fix-3-apply` (inline executor) |
| `templates/task-prompt.template.md` | `fix-3-apply` (orchestrator parent spawning Tasks) |
| `readme-spec.md` | `fix-3-apply` (skill folders) |
| `lexicon-spec.md` | `fix-2-plan`, `fix-3-apply` (`acronyms.*` / `glossary.*` FAILs) |
| `templates/acronyms.template.md` | `fix-3-apply` (missing/wrong ACRONYMS.md) |
| `templates/glossary.template.md` | `fix-3-apply` (missing/wrong GLOSSARY.md) |
| `helper-cli.md` | `fix-3-apply` (when `scripts/` exists **or** deterministic fetch/filter/id-keyed write; SCRIPTABLE report waste → lean-emit recipe) |
| `improvement-patterns.md` | `fix-2-plan`, `fix-3-apply` (whole-artifact opportunity-clean) |
| `template-required-map.md` | `fix-3-apply` |
| `templates/<type>.template.md` (per `classify.md`) | `fix-3-apply` |
| Prior audit or test report | `fix-1-read` if supplied |
| Prior learn handover (`LEARN-HANDOVER.md` or chat) | `fix-1-read` if supplied |
| `shared-write-gates.md` | `fix-4-gates` |
| `gate-prompts.md`, `close-contract.md` | `fix-5-close` |

## Steps

### Step 1: `fix-1-read`

- **Outcome:** Target file and failure list are known; scope is fix-only (same outcome).
- **Done when:** Path and failure source resolved via `questioning.md` (intake proceeds with assumptions); `fix-intake.md` done-when captured before `fix-2-plan`; file read; every FAIL id or symptom→edit mapping captured; outcome-preservation confirmed or **fix-vs-redesign** gate → redesign if outcome change.
- **Banner:** `CE ► FIX` per `ui-brand.md`.

### Step 2: `fix-2-plan`

- **Outcome:** Diff plan addresses **every** listed FAIL **and** any ranked-eligible opportunities already visible on the whole target (same-outcome Improve).
- **Done when:** Each failed check id maps to a concrete edit; `fix-intake.md` done-when satisfied; FAIL ids ∪ ranked-eligible opportunities (`impact` high|medium + improve confidence filter; Absorb `fix`) enter the plan—Restructure / Absorb `redesign` → redesign gate; no unrelated capability invention; `acronyms.*` / `glossary.*` / `static.acronyms.*` / `static.glossary.*` FAILs map to create/update of the failing companion file(s) per `lexicon-spec.md`. Consult `improvement-patterns.md` while planning.

### Step 3: `fix-3-apply`

- **Outcome:** Edits applied to draft; draft would leave **0** ranked-eligible opportunities.
- **Done when:** Every line deleted as waste has a proof and a surviving-copy check per `improvement-patterns.md` **Token waste**; every **own** choice of a reduced code example is in the draft as a rule line or kept code line; all planned fixes applied in memory or working copy—including lexicon companion creates/updates when those ids failed. When absorbing **SCRIPTABLE** fetch/filter/id-keyed or report/scaffold waste, apply `helper-cli.md` (add or extend a thin script with filtered stdout, or **Lean emit + schema + render** for reports) rather than expanding prose scaffolding.

### Step 4: `fix-4-gates`

- **Outcome:** Shared write gates passed or write blocked.
- **Done when:** All four gates in `refs/actions/shared-write-gates.md` completed in order.

### Step 5: `fix-5-close`

- **Outcome:** User routed to next action or done.
- **Done when:** **post-fix-routing** AskQuestion per `gate-prompts.md`; on selection, skill continues; else **Next Up** per `close-contract.md`. In **`auto` mode** (`--auto` flag or `--learn --auto` / `--auto-learn` chain): skip **post-fix-routing** → **Next Up** only.

## Nested under improve

When parent `improve` injects path + failure source from the merge plan (compliance FAIL ids ∪ Ranked Absorb `fix`):

1. Treat `fix-1-read` done-when as satisfied — no AskQuestion for Missing failure source; skip FIX banner and `fix-5-close`.
2. **Load only:** this file’s Steps 2–3 (`fix-2-plan`, `fix-3-apply`) plus `fix-intake.md` Mapping rule, and `improvement-patterns.md` **Token waste** when a planned edit deletes waste; type design/frontmatter/readme/lexicon refs only if a planned edit touches that surface.
3. **Do not** TodoWrite `fix-*` step ids — parent owns `improve-1…6` only.
4. **Gates:** If redesign lane is empty, parent runs `shared-write-gates.md` once on this draft; else return draft to parent for combine — do not run `fix-4-gates` yourself.

Standalone fix (user-invoked, no improve parent) uses the full Ref index and Steps 1–5 above.

## Stop

No outcome/audience/capability expansion (that is redesign). When audit-led, fix **every** FAIL (critical, major, minor)—no "critical only" shortcut. Same for every Ranked Absorb `fix` id when that is the failure source. Standalone fix also clears remaining ranked-eligible opportunities on the whole target while preserving outcome. **Anti-cheat:** do not spawn `improve` / `audit-redesign` as a write substitute—opportunity-clean is owned by pre-write reflection.
