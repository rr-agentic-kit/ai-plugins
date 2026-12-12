# slice-brief

**Owner:** Slice freeze mint/fail and the compact **product slice brief** — five fields + selected items + WWAS AC + Effort sources — that PM hands to engineering. Obligation-citing, not PRD section coverage.

**Load when:** Freezing a selected slice (`--freeze-slice` / NL “freeze this slice”); reading the brief after Plan.

**Does not:** Plan how the slice is built, break it into tasks, or pick tools — Engineering handoff (out of PM scope). Does not invent release/version bundling this pass. Does not treat a draft constitution rev as “no standing law.”

## Success metric (north-star)

After freeze, engineering receives a brief it can size, design, and build from **without asking PM to re-explain the why, the scope, or the UX-shape**. A complete brief + engineering-sourced Effort are **necessary** pass conditions for the mint itself.

**Plan success** (skill north-star) is broader: the Plan raises the odds the slice reaches the frozen Discover objective / OMTM. Freeze is allowed only when further Plan work stops moving that likelihood **and** no open standing red flag / Discover-reopen blocks it.

**Anti-trigger:** Smell-clean ≠ freeze-ready. Clearing the Fail-freeze table alone does not mean offer freeze as Next-Up. Freeze **auto-suggest** requires **standard** challenge clear or risk-accept (`refs/planning/challenge-layers.md`).

## Freeze unit

Primary Plan freeze = **selected story/phase slice**, not the whole PRD. Whole-PRD freeze = optional structure lock only.

## Mint

Skill writes two files under `docs/pm/{track}/plan/`:

- **Human:** `slice-brief.md` — the five fields in plain language, selected items with their WWAS AC, Effort per item with source, open engineering questions linked from `docs/pm/eng-handoff.md`. Persist only after `skills/pm-discovery/refs/compose-prose.md` → `humanizer:humanizer`.
- **Machine:** `slice-brief.yaml` — checked by `sh scripts/validate_planning.sh`.

| Brief field | Meaning |
|-------------|---------|
| **Why** | Outcome justification for this slice (cites `goal_ref` / OMTM) |
| **Capabilities** | What this slice delivers to users |
| **Constraints** | Hard limits that **cite** constitution INDEX rows, feature-brief Decisions, and UX-shape when UI-facing — not only product goals restated |
| **Non-goals** | Explicit exclusions for this slice (deferred requirements named here) |
| **Success signal** | Observable pass/fail |

Plus **selected items** (requirement ids, each with WWAS AC) and **Effort sources** per selected item.

### `slice-brief.yaml` keys (all required)

| Key | Content |
|-----|---------|
| `track` | Plan track at freeze |
| `docs` | Docs patch at freeze |
| `slice_id` | Stable slice id |
| `why` / `capabilities` / `constraints` / `non_goals` / `success_signal` | The five brief fields (non-empty) |
| `selected_items` | Requirement / feature ids with `_status_: selected` (exist in `items.json`) |
| `effort_sources` | Mapping item id → `eng:<who>/<YYYY-MM-DD>` for **every** selected item ([effort-request.md](effort-request.md)) |
| `pins` | Mapping: parents, `constitution_rev` (may be `draft`), feature brief paths (`features/<feature-id>.md`), AC refs |

Stamp `plan/status.yaml` `slice:` (`refs/planning/baselines.md`). Obligation break after freeze → existing classify-the-change / unfreeze.

## Thin selection at freeze

Prefer a **coherent slice** over a wide selected set that only looks complete on paper. Shorter Plan cycles are fine when:

- Selected leaves have a feature-brief Decision (+ UX-shape when UI-facing) and engineering-sourced Effort
- Deferred work stays on the full P1–P3 table (`_status_:`) and is named in **Non-goals**
- Brief stays complete — refuse **doc-only** slices that lack Decision / UX-shape / Effort source

Thin ≠ hollow. Narrow selection + honest defer beats breadth without decisions.

## Fail freeze when

| Condition | `SLICE_REFUSED` reason | Action |
|-----------|------------------------|--------|
| Selected item without engineering-sourced Effort (validator `EFFORT_UNSOURCED`) | `effort_unsourced` | Refuse — send / chase the [Effort request](effort-request.md) |
| Smell-fail AC without explicit hold | `smell_fail` | Refuse |
| UI-facing selected feature without **UX-shape** (no user-facing surface must say `n/a` + reason) | `ux_shape_missing` | Refuse |
| Selected capability with no feature-brief / constitution **Decision** — **draft rev ≠ missing** | `hollow_brief` | Refuse |
| Constraints that only restate product goals (no constitution / feature-brief obligations) | `hollow_brief` | Refuse |
| Slice shrinks/deletes the full requirement table | `shrink_full_set` | Refuse — selection is `_status_:` only |
| Doc-only / hollow thin slice (selected without Decision / UX-shape / Effort source) | `hollow_brief` | Refuse — thin brief must still be complete |
| Product AC written as test code | `smell_fail` | Refuse — AC stays WWAS product pass/fail |
| Market re-debate | — | Route to `pm-discovery` |
| Standing red flag / Discover-reopen candidate open, no founder accept | — | Refuse / AskQuestion — do not freeze over open flags ([note-sessions.md](note-sessions.md)) |
| In-scope nature-expectation Done-when unmet, no explicit per-axis HOLD | — | Refuse — [nature-expectation-packs.md](nature-expectation-packs.md) |
| Standard challenge not clear and no risk-accept | — | **Quality veto** — do not auto-suggest freeze; AskQuestion for standard challenge or risk-accept (`dirty-accepted`) |
| User demands freeze over open quality debt | — | Refuse unless risk-accept AskQuestion completes |

## Draft ≠ missing

Standing constitution may be `constitution_rev: draft`. That does **not** mean “no standing law.” Block when selected capabilities lack a Decision (and UX-shape when UI-facing). Quiet unfreeze while refining the standing layer is forbidden — use conscious unfreeze / lock-target paths.

## Solid-subset advance

Plan body may proceed citing a **solid subset** of draft Discover when the skill judges that subset load-bearing-stable. **Mint** slice / structure lock still requires frozen BRD + handoff (entry gate / `PARENT_UNFROZEN`). On upstream Discover change, skill auto-marks Plan impact — `refs/planning/challenge-layers.md`.

## Next Up

Hand the slice brief (`slice-brief.md` + `slice-brief.yaml`) and `docs/pm/eng-handoff.md` to engineering — whatever toolchain they use. Future **release/version** grouping may reference frozen slices — not designed here. Close habits: `refs/planning/progress.md`.

## Done-when

- Five brief fields + selected items + WWAS AC + `effort_sources` + version stamps (`track` / `docs`) + `pins` present; feature brief pins resolve to files
- Every selected item has `eng:<who>/<YYYY-MM-DD>` Effort provenance
- Constraints cite constitution / feature-brief obligations (UX-shape when UI-facing)
- `slice:` stamped; deferred requirements still on PRD
- Fail conditions not violated; freeze-suggest respected standard-clear or risk-accept
