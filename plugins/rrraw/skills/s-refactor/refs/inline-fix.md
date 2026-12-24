# Inline fix procedure (orchestrator session)

**Purpose:** Orchestrator-owned execute step between manifest triage and verify. **Audience:** **s-refactor** epoch loop — **not** a `Task`.

## Preconditions

- **`epochs/epoch-{NNN}-manifest.json`** exists with triage complete
- At least one item has `auto_fixable: true` and `status: pending` — otherwise skip execute substep
- **`refs/fix-disposition.md`** loaded or already in session

## Behavior invariance

Refactoring and mechanical remediation only. Code changes **must not** alter observable behavior—same outputs and side effects for the same inputs and call paths, same public contracts, same error-handling semantics **unless** the parent prompt **explicitly** authorizes a behavior change. If a finding can only be "fixed" by changing semantics, mark **`no_progress`** / escalate — do **not** apply that change.

**Tests:** **Minimal** edits to tests **directly impacted** by the refactor (imports, moved types, behavior-preserving splits) are allowed so the tree stays verifiable. If test scope **explodes**, hand off to **s-tester**.

## Procedure

1. **`Read`** **`skills/s-refactor/refs/executors/fix.md`** once per execute substep (stack Loads + stop cases) — or keep warm from epoch start.
2. **`Read`** **`refs/fix-disposition.md`** if not already loaded.
3. **Snapshot** before edits: copy each pending `auto_fixable` path into **`REFACTOR_DIR/epochs/epoch-{NNN}-snap/`** (preserve relative paths). This snapshot is the only rollback source when `commit: false`.
4. Group pending `auto_fixable: true` items by **`phase`** ascending (**1→8**). Within a phase, process high-priority structural types first (same order as collector).
5. For each phase group:
   - **Call sites first:** before a rename, run `change_context.py rename-preview --symbol <path::old> --new-name <new>` and apply **every** returned edit (definition, calls, imports, re-exports) with Edit. Before changing a signature, moving, or splitting a symbol, run `change_context.py callers --symbol <path::name>` and update each listed caller in the same step. `ambiguous` → pass `path::name`; `not_found` / dynamic dispatch → fall back to Grep and say so in the manifest `reason`.
   - Apply fixes per **`fix-disposition.md`** and fix worker scope rules.
   - Honor **`disposition`** on every item — never auto-apply `escalate_human`.
   - Update manifest item `status` → `executed` or `no_progress` / `clarified` / `escalated` with `reason`.
   - **Compile/build** after each coherent step when project policy requires it.
6. Collect counts: `{fixed, no_progress, escalated, clarified}` and remaining fingerprints.
7. **Persist** updated manifest via **`Write`** before verify.

## Verify + rollback

1. **Impacted tests:** `change_context.py tests --target worktree` → run only `result.impacted_tests` with the project test command (detect from manifests / prior build stage). Run the **full** suite instead when `selection_complete` is `false`, `impacted_tests` is empty while production files changed, or the edit touched build/config files. The full suite also runs once at close (**`SKILL.md`** step 5).
2. Run lint/static on **touched files** (Checkstyle/Biome/Spotless when configured; prefer **`scripts/tool_seed.py`** for re-seed).
3. On failure: **rollback** by restoring touched paths from **`epochs/epoch-{NNN}-snap/`** only (copy back). **Forbidden:** bare `git checkout -- <paths>` / `git restore` of those paths when they may carry uncommitted build-stage edits (`commit: false` default). Mark affected manifest items `no_progress` with verify failure reason.
4. On success: mark executed items `verified`; discard or keep the snap for debug.

## Forbidden

- **`Task`** for fix worker — inline only in orchestrator session
- Skipping pending `auto_fixable: true` items without `no_progress` reason
- Applying fixes out of phase order **1→8**
- Claiming epoch complete before manifest + verify artifacts updated
- Rolling back with `git checkout`/`git restore` of dirty shared paths

## Handoff back to epoch loop

Return fix counts to orchestrator session; continue to **expand-scope** when verify passed, else **AskQuestion** or **`stopped`** per **`SKILL.md`**.
