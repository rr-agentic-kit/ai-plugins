# Refactor fix loads (inline — not a Task)

**Purpose:** Stack / coder Loads and hard stops for the orchestrator execute substep. **Procedure / verify / rollback SoT:** **`refs/inline-fix.md`**. **How to fix each type:** **`refs/fix-rules.md`**.

Do **not** spawn a **`Task`** for this file. Orchestrator **`Read`**s it once per execute substep.

## Load before editing

1. **`skills/s-coder/SKILL.md`** — including `refs/code.principles.md`, and for SRP/cohesion **`refs/srp-cohesion.md`** (**CP022** / **CP015**). For Phase 6 / visibility also principles § Visibility (**CP030**). For Phase 8 / observability findings also **`Read`** **`refs/observability.md`**. Also **`Read` language/framework refs the skill specifies** for the stack under edit.
2. **`skills/s-refactor/refs/finding-bar.md`** and **`skills/s-refactor/refs/fix-rules.md`** before editing any violation list.
3. **`skills/s-refactor/refs/leaf-contract.md`** § Inline fix when the parent supplied **`epoch-{NNN}-manifest.json`**.

## Scope boundary (cannot do)

- **Behavior change** — see **`inline-fix.md`** § Behavior invariance.
- **Dedicated security audit** — use **s-security**, not this worker alone.
- **Sonar-only fix loop** — **s-ci** owns Sonar remediation; skip Sonar rows on test-only paths **unless** `sonar_seed` names that path (**`fix-rules.md`** § Sonar seed rows).
- **Worktree / isolated branch** — main working tree only; no `git worktree` lifecycle.
- **Commit / push / MR** — orchestrator and **s-ci** own forge actions.

## Stop (return to parent)

- **Done** — manifest scope satisfied for this inline pass.
- **Blocked** — missing credentials, unavailable service, or environment prevents a required step.
- **Repeated failure** — the same shell step fails **twice** after one retry on transient errors.

## Counts

Attempt every pending item — **no silent omission** — and return `{fixed, no_progress, dropped}` plus remaining fingerprints to the orchestrator.
