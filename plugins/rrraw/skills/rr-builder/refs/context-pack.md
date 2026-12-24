# Context pack

**Owner:** What a task hands to the ones who build it, how big that may be, and what happens when it is too big.

**Load when:** Before the first stage of a run on a task: before the first spawn, or before the first inline stage. Again when `brief.md` or the body of `{NNNN}.md` changed; cursor fields and checkboxes do not count. Only pr-validate is left → no pack.

**Does not:** Shorten `brief.md` or cut a task (**rr-planner**).

## What is in it

| Item | Part |
|------|------|
| `docs/rr/slices/{slice_id}/brief.md`, when it exists | Whole |
| `{artifact_root}/{NNNN}.md` | Whole |
| `ux-flow.md` | Only the anchors under **Flow** |
| ADRs and feature deltas that the task cites | Only the cited sections. An ADR id → its heading: `architecture.md#adr-3`; an ADR in a file of its own → that file |

Everything else is the **on-demand list**: paths and symbols under **Read-first**, `structure.md`, deltas cited without a section, and what was trimmed. An executor opens one when it needs it. The list is not measured. Never put a whole `ux-flow.md`, `architecture.md` or PRD into the pack.

Every phase gets the pack, except `pr_validate`.

## Procedure

1. **list** — Read `{NNNN}.md` and collect the items. Do not open the others. Done: a list of `path` and `path#anchor`.
2. **measure** — From the project root, with the script of the plugin:

   ```bash
   sh scripts/context_budget.sh --pack docs/rr/slices/{slice_id}/brief.md {artifact_root}/{NNNN}.md {path}#{anchor} …
   ```

   It takes only files inside the folder it runs in, and counts all items together: `tier` is `soft` from 5000 tokens, `hard` from 8000. Done: exit code and JSON read, and § Verdict applied.
3. **trim** — `soft` or `hard` → move sections to the on-demand list, in this order, until it is `ok`: ADR and delta sections, which the brief sums up; then sections of `ux-flow.md` other than the task's `eac-…`. Never the brief, the task or its `eac-…`. Measure again. Done: `ok`, or nothing left to trim.
4. **hand over** — Pass each item with its `lines`, and the on-demand list, to every executor (`pack` and `on_demand` in the templates). It reads these ranges, not the files around them. An inline stage does the same. Done: both lists are in the prompt.

## Verdict

| Result | Do |
|--------|----|
| Exit 0, and `tier` is `ok` or `soft` | Go on. `soft` after trimming is fine |
| Exit 1, and `tier` is `hard` after trimming | Terminal stop: **split task or trim brief**, with the tokens of each item. `brief.md` above 4000 → `rr-planner --prepare`, to shorten it. Else `rr-planner --replan`, to cut the task differently. A started task cannot be cut: only the brief can shrink |
| Exit 2 because an anchor does not exist, or fits twice | Terminal stop. Name it; `rr-planner --prepare` corrects it |
| Exit 1 without JSON, another exit 2, 127, no output | Terminal stop: **not measured**, with the line from stderr. It says nothing about the size: never take it for small enough |

Terminal stops: [run-ledger.md](run-ledger.md) § Terminal.

The thresholds are the ones of `scripts/context_budget.sh` for a single document, a start value until real runs show better ones.

## Done-when

- The pack was measured, and is `ok` or `soft`
- Each executor got the items with their lines, and the on-demand list
