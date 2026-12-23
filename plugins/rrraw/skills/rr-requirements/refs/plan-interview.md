# plan-interview

**Owner:** Plan interview flow: objective → capability → story → feature → requirements, in pick-from-options rounds. Coach vs Fast.

**Load when:** Plan compose/change after entry gate and posture; every Q&A cycle for Plan.

**Does not:** Re-run Discover ideation or viability. Does not ask about stack, mechanism, UX-shape or configuration values ([altitude-router.md](altitude-router.md)). Does not use sprint ceremony. Does not “fill PRD §N” as interview chrome.

## Rounds

The agent proposes; the user picks. One round is one address cycle.

1. Collect the candidate questions and route them with [altitude-router.md](altitude-router.md). What remains is **load-bearing**: requirements layer, and the ask rule holds (`refs/planning/decision-horizons.md`).
2. Ask at most **3** load-bearing decisions, the ones that change the most requirements first. Each has 2–3 options, the recommended one first, and what each one implies. Fewer when `questions_per_cycle` is lower; never more than 3.
3. Below the questions, list the defaults this round assumed: id, decision, default. The user can change any of them, now or later.
4. Record the answers in the backlog and the facts, then start the next round. Stop when no load-bearing decision is left.

Blocking clarifications ([goal-anchor.md](goal-anchor.md)) take places in the same round.

**Done when:** every load-bearing decision is `decided` or postponed, and every other one is an `assumed` entry the user has seen.

## Modes (offer once per Plan session start)

| Mode | Behavior |
|------|----------|
| **Coaching** (default) | One round per capability. Explain the implications and invite changes to the assumed defaults after each round |
| **Fast** | One pass over all capabilities. Rounds hold only the load-bearing decisions; the assumed defaults are listed once, at the end |

Persist preference on `session_state.project_posture.interview_mode` when confirmed (`coach` \| `fast`).

Neither mode merges access axes to save a question: `invite` ≠ `register-tenant` ≠ `login` ≠ `IdP` ≠ `mailbox OAuth`. One default per axis.

## Flow

```
objective → capability → story → feature → full requirement set (P1–P3)
         → size (RIC/RICE, Effort S/M/L/XL with assumptions)
         → measurement (KPIs per feature, or the reason for none)
         → select via _status_ → WWAS AC + req-smell → optional challenge → slice freeze
```

The interview may take one sitting or several. No part of it waits for a design session.

1. Anchor on frozen business-case / BRD objectives. Do not reopen market.
2. Name capabilities that deliver objectives, then run [nature-expectation-packs.md](nature-expectation-packs.md): it turns what this kind of product usually owes into proposed defaults. Do not wait for a founder dump; do not dump a universal checklist.
3. Stories: outcome form default — `As [persona], I can… so that…`. Optional **job story** body for B2B/situation-heavy: `When… I want… so I can…` — not a second backlog.
4. Features: RICE; stories: RIC ([prioritization-lens.md](prioritization-lens.md)). Propose the Effort size and the assumptions it rests on ([system-design.md](system-design.md)); the user corrects them.
5. Measurement: for each feature, propose the KPIs and guardrails, or the reason it has none (`refs/planning/measurement.md` § Procedure steps 1–4). Their values are defaults: list them below the questions with the KPI id.
6. Capture the **full** requirement set; select build-now with `_status_:` — never delete deferred rows. **Before select:** nature-expectation Done-when met.
7. Narrowing talk is about capabilities and scope — never “fill PRD §6.”

## Question discipline

- Notes sidecar before questions for off-level answers ([note-sessions.md](note-sessions.md))
- Anti-triggers: sprint / capacity / velocity → refuse; reframe as slice selection ([input-resolution.md](input-resolution.md))

## Done-when

- Coach/Fast offered once this session
- No round had more than 3 decisions, and every decision came with options
- Assumed defaults listed with their ids
- Every feature has a proposed KPI or a reason for none; on `--change`, every feature it adds or changes
- Derived-in-scope nature expectations covered
- Full requirement set retained; selection is status-only
