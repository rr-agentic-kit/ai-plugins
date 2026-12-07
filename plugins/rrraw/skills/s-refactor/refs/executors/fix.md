# Refactor fix loads (inline — not a Task)

**Purpose:** Stack / coder Loads and hard stops for the orchestrator execute substep. **Procedure / verify / rollback SoT:** **`refs/inline-fix.md`**. **Disposition SoT:** **`refs/fix-disposition.md`**.

Do **not** spawn a **`Task`** for this file. Orchestrator **`Read`**s it once per execute substep.

## Load before editing

1. **`skills/s-coder/SKILL.md`** — including `refs/code.principles.md`, **`refs/compliance-rubric.md`**, and for SRP/cohesion **`refs/srp-cohesion.md`** (**CP023** / **CP015**). For Phase 6 / visibility also principles § Visibility (**CP031**). For Phase 8 / observability findings also **`Read`** **`refs/observability.md`**. Also **`Read` language/framework refs the skill specifies** for the stack under edit.
2. **`skills/s-refactor/refs/fix-disposition.md`** before editing any violation list.
3. **`skills/s-refactor/refs/leaf-contract.md`** § Inline fix when the parent supplied **`epoch-{NNN}-manifest.json`**.

## Scope boundary (cannot do)

- **Behavior change (default forbidden)** — see **`inline-fix.md`** § Behavior invariance.
- **Dedicated security audit** — use **s-security**, not this worker alone.
- **Sonar-only fix loop** — **s-ci** owns Sonar remediation; skip Sonar rows on test-only paths **unless** `sonar_seed` names that path (**`fix-disposition.md`** § Sonar seed rows).
- **Worktree / isolated branch** — main working tree only; no `git worktree` lifecycle.
- **Commit / push / MR** — orchestrator and **s-ci** own forge actions.

## Stop and escalate (return to parent)

- **Done** — manifest scope satisfied for this inline pass.
- **Ambiguous or conflicting requirements** — stop; numbered list of every ambiguity.
- **Blocked** — missing credentials, unavailable service, or environment prevents a required step.
- **Repeated failure** — the same shell step fails **twice** after one retry on transient errors.
- **Behavior change required** — only apparent fix would change observable behavior and the parent did **not** authorize it.

## Counts

Attempt every pending `auto_fixable: true` item — **no silent omission** — and return `{fixed, no_progress, escalated, clarified}` plus remaining fingerprints to the orchestrator.
