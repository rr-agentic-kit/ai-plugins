# Inline fix procedure (orchestrator session)

**Purpose:** Orchestrator-owned execute step between manifest triage and verify. **Audience:** **s-refactor** epoch loop — **not** a `Task`.

## Preconditions

- **`epochs/epoch-{NNN}-manifest.json`** exists with triage complete
- At least one item has `status: pending` — otherwise skip execute substep
- **`refs/fix-rules.md`** loaded or already in session

## Behavior invariance

The output stays the same for every input (**`finding-bar.md`** § Behavior test). Code that turns out to be fixable only by changing behavior stays as it is: undo that edit, mark the item **`dropped`** with the reason, and continue with the next one. No parent flag or prompt lifts this.

**Tests:** **Minimal** edits to tests **directly impacted** by the refactor (imports, moved types, behavior-preserving splits) are allowed so the tree stays verifiable. If test scope **explodes**, hand off to **s-tester**.

## Procedure

1. **`Read`** **`skills/s-refactor/refs/executors/fix.md`** once per execute substep (stack Loads + stop cases) — or keep warm from epoch start.
2. **`Read`** **`refs/fix-rules.md`** if not already loaded.
3. **Snapshot** before edits: copy the path of each pending item into **`REFACTOR_DIR/epochs/epoch-{NNN}-snap/`** (preserve relative paths). This snapshot is the only rollback source when `commit: false`.
4. Group pending items by **`phase`** ascending (**1→8**). Within a phase, process high-priority structural types first (same order as collector).
5. For each phase group:
   - **Call sites first:** before a rename, run `change_context.py rename-preview --symbol <path::old> --new-name <new>` and apply **every** returned edit (definition, calls, imports, re-exports) with Edit. Before changing a signature, moving, or splitting a symbol, run `change_context.py callers --symbol <path::name>` and update each listed caller in the same step. `ambiguous` → pass `path::name`; `not_found` / dynamic dispatch → fall back to Grep and say so in the manifest `reason`.
   - Apply fixes per **`fix-rules.md`** and fix worker scope rules.
   - Update manifest item `status` → `executed`, or `no_progress` / `dropped` with `reason`.
   - **Compile/build** after each coherent step when project policy requires it.
6. Collect counts: `{fixed, no_progress, dropped}` and remaining fingerprints.
7. **Persist** updated manifest via **`Write`** before verify.

## Verify + rollback

1. **Impacted tests:** `change_context.py tests --target worktree` → run only `result.impacted_tests` with the project test command (detect from manifests / prior build stage). Run the **full** suite instead when `selection_complete` is `false`, `impacted_tests` is empty while production files changed, or the edit touched build/config files. The full suite also runs once at close (**`SKILL.md`** step 5).
2. Run lint/static on **touched files** (every linter that the project configures; for Checkstyle/Biome/Spotless prefer **`scripts/tool_seed.py`** for re-seed).
3. On failure: **rollback** by restoring touched paths from **`epochs/epoch-{NNN}-snap/`** only (copy back). **Forbidden:** bare `git checkout -- <paths>` / `git restore` of those paths when they may carry uncommitted build-stage edits (`commit: false` default). Mark affected manifest items `no_progress` with verify failure reason.
4. On success: mark executed items `verified`; discard or keep the snap for debug.

## Forbidden

- **`Task`** for fix worker — inline only in orchestrator session
- Skipping pending items without a `no_progress` or `dropped` reason
- Applying fixes out of phase order **1→8**
- Claiming epoch complete before manifest + verify artifacts updated
- Rolling back with `git checkout`/`git restore` of dirty shared paths

## Handoff back to epoch loop

Return fix counts to orchestrator session; continue to **expand-scope** when verify passed, else **AskQuestion** or **`stopped`** per **`SKILL.md`**.
