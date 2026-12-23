# execute-handoff

**Owner:** Slice freeze mint/fail and the compact kernel `docs/rr/slices/{slice_id}/slice.yaml` that the How and Do phases build on.

**Load when:** Freezing a selected slice (`--freeze-slice` / NL “freeze this slice”); reading the handoff after Plan.

**Does not:** Decide stack, mechanism or UX-shape. Does not invent release/version bundling.

## Success metric (north-star)

The kernel says what this slice must achieve and what binds it. The How phase decides how to build it, then **s-prepare** cuts it into ordered tasks under `docs/rr/tasks/`.

**Plan success** (skill north-star) is broader: the Plan raises the odds the builder reaches the frozen Discover objective / OMTM. Freeze is allowed only when further Plan work stops moving that likelihood **and** no open standing red flag / Discover-reopen blocks it.

**Anti-trigger:** Smell-clean ≠ freeze-ready. Clearing the Fail-freeze table alone does not mean offer freeze as Next-Up. Freeze **auto-suggest** requires **standard** challenge clear or risk-accept (`refs/planning/challenge-layers.md`).

## Freeze unit

Primary Plan freeze = **selected story/phase slice**, not the whole PRD. Whole-PRD freeze = optional structure lock only.

## Mint (`docs/rr/slices/{slice_id}/slice.yaml`)

1. Pick the `slice_id`. Slices are global: it is unique across tracks and equals the directory name; `track` names the track. If the path exists with another `track`, pick a new `slice_id`.
2. Settle the three phase pins:
   - `pins.posture`: the track's posture from `postures` in `docs/rr/decisions.yaml`. Not recorded yet → record it first (`refs/planning/decision-horizons.md` § Horizons).
   - `pins.horizon`: the horizon this slice delivers, from that posture's set. Usually the current horizon.
   - `pins.metrics`: the metrics this slice moves, taken from the Measurement rows of `pins.parents` (`refs/planning/measurement.md` § Names and the chain). `[]` only when it moves none; then `why` says why the slice is still worth it.
3. Apply the ask rule again to the track's `assumed` entries, reading *current horizon* as `pins.horizon`; where it now holds, set the entry to `open` (`refs/planning/decision-horizons.md`). Then check the Fail-freeze table. **Done when:** no row applies.
4. Write the kernel per the field table in `refs/planning/output-formats.md` § `slices/{slice_id}/slice.yaml`: five prose fields, version stamps, `slice_id`, `pins`. **Done when:** the kernel is pin-complete as defined there.
5. Run `sh scripts/validate_planning.sh docs/rr/{track}/requirements`. **Done when:** no `EXECUTE_SLICE_*`, `DECISIONS_*` or `METRICS_*` error.
6. Stamp `docs/rr/{track}/requirements/_state/status.yaml` `slice:` (`refs/planning/baselines.md`).
7. Report: the slice path, the assumed defaults it rests on, and the **open How decisions** (backlog entries of other owners due at or before `pins.horizon`, plus the UX-shape of user-facing features when undecided).

Obligation break after freeze → existing classify-the-change / unfreeze.

## Thin selection at freeze

Prefer a **buildable slice** over a wide selected set. Deferred work stays on the full P1–P3 table (`_status_:`) and is named in **Non-goals**.

Thin ≠ hollow. A slice is hollow when its success signal cannot be observed, or its capabilities only restate a goal.

## Fail freeze when

| Condition | Action |
|-----------|--------|
| Smell-fail AC without explicit hold | Refuse |
| Selected feature without an Effort size, or with a size and no assumptions | Refuse — propose both ([system-design.md](system-design.md)) |
| Selected feature with neither a Measurement row nor a reason under “No measurement”, or with a row whose KPI is not in `metrics.yaml` | Refuse — run `--measure` (inside `--prd` or `--change`: its measurement step), then freeze |
| `pins.horizon`, `pins.posture` or `pins.metrics` not settled | Refuse — settle them (Mint step 2) |
| `open` backlog entry with `owner_skill` `rr-requirements` or `rr-discovery`, due at or before `pins.horizon` | Refuse — settle it (`rr-discovery` entries there), or the user postpones it |
| Undecided choice that is structural, or that an Effort assumption rests on, with no `dec-NNN` entry | Refuse — record it first; it may stay undecided |
| Constraints that only restate product goals. Each cites its source: constitution, delta, ADR, PRD NFR, BRD rule or `dec-NNN` | Refuse |
| Slice shrinks/deletes the full requirement table | Refuse — selection is `_status_:` only |
| Hollow slice | Refuse |
| Product AC written as test code | Refuse — AC stays WWAS product pass/fail |
| Market re-debate | Route to `rr-discovery` |
| Standing red flag / Discover-reopen candidate open, no founder accept | Refuse / AskQuestion — do not freeze over open flags ([note-sessions.md](note-sessions.md)) |
| In-scope nature expectation that is neither a requirement, nor a backlog entry, nor a stated non-goal | Refuse — [nature-expectation-packs.md](nature-expectation-packs.md) |
| Standard challenge not clear and no risk-accept | **Quality veto** — do not auto-suggest freeze; AskQuestion for standard challenge or risk-accept (`dirty-accepted`) |
| User demands freeze over open quality debt | Refuse unless risk-accept AskQuestion completes |

## Undecided is fine, unrecorded is not

Stack, mechanism and UX-shape may be undecided at freeze, as long as the backlog has the choice. `delta_paths: []` is normal when no feature-level decision exists yet.

`constitution_rev` / `architecture_rev` may be `draft`. What the constitution already says still binds. Quiet unfreeze while refining the standing layer is forbidden — use conscious unfreeze / lock-target paths.

## Solid-subset advance

Plan body may proceed citing a **solid subset** of draft Discover when the skill judges that subset load-bearing-stable. **Mint** slice / structure lock still requires frozen BRD + handoff (entry gate / `PARENT_UNFROZEN`). On upstream Discover change, skill auto-marks Plan impact — `refs/planning/challenge-layers.md`.

## Next Up

`rr-planner` (How): settle the open How decisions, then plan the build. While the installed plugin does not have it, offer `rr-builder --prepare`, which settles what the slice needs and writes the tasks. Close habits: `refs/planning/progress.md`.

## Done-when

- `slice.yaml` is pin-complete and validates without an error
- Constraints cite their source
- `slice:` stamped; deferred requirements still on PRD
- Open How decisions listed in the output
- Fail conditions not violated; freeze-suggest respected standard-clear or risk-accept
