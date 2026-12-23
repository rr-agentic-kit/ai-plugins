# execute-handoff

**Owner:** Slice freeze mint/fail and the compact `docs/rr/slices/{slice_id}/slice.yaml` 5-field kernel for future Execute — pin-complete, obligation-citing, not PRD section coverage.

**Load when:** Freezing a selected slice (`--freeze-slice` / NL “freeze this slice”); reading handoff after Plan.

**Does not:** Implement `rr-execute`. Does not invent release/version bundling this pass. Does not treat draft architecture rev as “no architecture yet.”

## Success metric (north-star)

After freeze, **s-prepare** (builder) turns the kernel into ordered tasks under `docs/rr/tasks/`; later **s-coder** implements. Pin-complete kernel + Effort honesty are **necessary** pass conditions for the mint itself — prepare may complete thin tech ADRs when forced, but Plan does not run a separate tech-planning ceremony.

**Plan success** (skill north-star) is broader: the Plan raises the odds the builder reaches the frozen Discover objective / OMTM. Freeze is allowed only when further Plan work stops moving that likelihood **and** no open standing red flag / Discover-reopen blocks it.

**Anti-trigger:** Smell-clean ≠ freeze-ready. Clearing the Fail-freeze table alone does not mean offer freeze as Next-Up. Freeze **auto-suggest** requires **standard** challenge clear or risk-accept (`refs/planning/challenge-layers.md`).

## Freeze unit

Primary Plan freeze = **selected story/phase slice**, not the whole PRD. Whole-PRD freeze = optional structure lock only.

## Mint (`docs/rr/slices/{slice_id}/slice.yaml`)

Slices are global: `slice_id` is unique across tracks and equals the directory name; `track` names the track. If the path exists with another `track`, pick a new `slice_id`.

Skill writes `refs/planning/output-formats.md` kernel:

| Kernel field | Meaning |
|--------------|---------|
| **Why** | Outcome justification for this slice |
| **Capabilities** | What this slice delivers |
| **Constraints** | Hard limits that **cite** constitution/delta/tech-ADR obligations (mechanism + UX-shape when UI-facing) — not only product goals |
| **Non-goals** | Explicit exclusions for this slice |
| **Success signal** | Observable pass/fail |

Plus **version stamps** (`track`, `docs`, `product` from the `requirements/` status at freeze) and **pins:** requirement ids, parents, `delta_paths` (existing files, relative to `docs/rr/{track}/solution/`, e.g. `deltas/PRD-3.md`), `constitution_rev` (prefer) and/or dual-read `architecture_rev` during transition (may be `draft`), AC refs.

Stamp `docs/rr/{track}/requirements/_state/status.yaml` `slice:` (`refs/planning/baselines.md`).

Execute prep = **s-prepare** (ordered tasks + lazy tech ADRs). Plan still has **no** separate tech-planning ceremony — thin tech ADRs may be completed at prepare. Obligation break → existing classify-the-change / unfreeze.

## Thin selection at freeze

Prefer a **buildable kernel** over a wide selected set that only looks complete on paper. Shorter Plan cycles are fine when:

- Selected leaves have Decision + Effort drivers (+ UX-shape when UI-facing)
- Deferred work stays on the full P1–P3 table (`_status_:`) and is named in **Non-goals**
- Kernel stays pin-complete — refuse **doc-only** slices that lack Decision / Effort drivers / UX-shape

Thin ≠ hollow. Narrow selection + honest defer beats breadth without mechanism.

## Fail freeze when

| Condition | Action |
|-----------|--------|
| Smell-fail AC without explicit hold | Refuse |
| Effort without architecture or without **Effort drivers** ([system-design.md](system-design.md)) | Refuse |
| UI-facing selected feature without **UX-shape** (pure backend must say `n/a` + reason) | Refuse |
| Selected capability with no constitution/delta **Decision** + Effort drivers — **draft rev ≠ missing** | Refuse |
| Empty `delta_paths` for a selected capability that needs mechanism | Refuse |
| Constraints that only restate product goals (no delta/constitution obligations) | Refuse |
| Slice shrinks/deletes the full requirement table | Refuse — selection is `_status_:` only |
| Doc-only / hollow thin slice (selected without Decision / Effort drivers / UX-shape) | Refuse — thin kernel must still be pin-complete |
| Product AC written as test code | Refuse — AC stays WWAS product pass/fail |
| Market re-debate | Route to `rr-discovery` |
| Standing red flag / Discover-reopen candidate open, no founder accept | Refuse / AskQuestion — do not freeze over open flags ([note-sessions.md](note-sessions.md)) |
| In-scope nature-expectation Done-when unmet, no explicit per-axis HOLD | Refuse — [nature-expectation-packs.md](nature-expectation-packs.md) |
| Standard challenge not clear and no risk-accept | **Quality veto** — do not auto-suggest freeze; AskQuestion for standard challenge or risk-accept (`dirty-accepted`) |
| User demands freeze over open quality debt | Refuse unless risk-accept AskQuestion completes |

## Draft ≠ missing

Standing constitution may be `constitution_rev: draft` (dual-read `architecture_rev: draft` during transition). That does **not** mean “no standing law.” Block when selected capabilities lack Decision + Effort drivers (and UX-shape when UI-facing). Quiet unfreeze while refining standing layer is forbidden — use conscious unfreeze / lock-target paths.

## Solid-subset advance

Plan body may proceed citing a **solid subset** of draft Discover when the skill judges that subset load-bearing-stable. **Mint** slice / structure lock still requires frozen BRD + handoff (entry gate / `PARENT_UNFROZEN`). On upstream Discover change, skill auto-marks Plan impact — `refs/planning/challenge-layers.md`.

## Next Up

Future **Execute** starts with **s-prepare** then **s-coder** / test / review. Future **release/version** grouping may reference frozen slices — not designed here. Close habits: `refs/planning/progress.md`.

## Done-when

- Kernel five fields + version stamps (`track` / `docs` / `product`) + pins present; `delta_paths` resolve to files
- Constraints cite delta/constitution obligations (mechanism + UX-shape when UI-facing)
- `slice:` stamped; deferred requirements still on PRD
- Fail conditions not violated; freeze-suggest respected standard-clear or risk-accept
