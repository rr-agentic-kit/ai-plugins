# goal-anchor

**Owner:** Disambiguate vague input, clarify-before-assume, nuance capture, goal re-anchoring, and decision/assumption log format. Reason-graph concerns (evidence, `flips_when`, burial, re-decision queue) live in `refs/planning/decision-ledger.md` — this ref does not own them.

**Load when:** Entire Plan pass at every Plan level (always-on). Not a trigger. Standing self-challenge (**auto-reflection** layer — `refs/planning/challenge-layers.md`) at every phase transition. Also on parent/child fact conflict, posture confirm, and off-level owner ambiguity.

A blocking question takes a place in the current interview round and counts toward its cap ([plan-interview.md](plan-interview.md)).

Unclear and ambiguous user statements are **blocking**. Do not record them as facts, and do not treat an unresolved guess as a true assumption, until the protocol below completes or the user explicitly accepts an `assumption` with `blocking` set.

## Unclear vs ambiguous

| Kind | Test | Action |
|------|------|--------|
| **Unclear** | Cannot parse a single meaning | Ask; do not guess. Do not record as fact. |
| **Ambiguous** | Two or more valid meanings | Name the ambiguity, offer 2–4 options, capture nuance. Do not pick silently. |

Both block advancing the level unless the user explicitly accepts the gap.

## Disambiguation protocol

When input is unclear or ambiguous:

1. **Name the ambiguity** — State what is unclear in one sentence.
2. **Offer 2–4 concrete options** (not open-ended unless necessary).
3. **Deliver per effective `question_mode`:**
   - `ask` (default) → `AskQuestion` with options
   - `text` → full context + recommendation + numbered/bulleted options inline in chat; user replies in conversation
   - `auto` → pick `delivery` per question at surface time (heuristic below); record `delivery` on turn + `pending_clarifications[]`
4. **Capture nuance** — If user picks "other" or adds qualifiers, record full text, not just the label.
5. **Re-anchor** — After resolution, restate the decision tied to the user's stated goal.
6. **Append history** — After every Q&A turn, append to `raw-history/{UTC}.yaml` (`refs/planning/output-formats.md`).

Do not proceed to compose (and do not freeze the level) until blocking clarifications are resolved or explicitly accepted.

Static vs judgment: `refs/planning/success-criteria.md`. This ref owns judgment only (vague input, conflict, nuance).

## Clarify-before-assume

| Situation | Action |
|-----------|--------|
| Missing fact, non-blocking | Record as `assumption` with `blocking: false`; note in doc |
| Missing fact, blocking | Surface question; do not invent |
| Unclear statement | Ask; do not guess; do not record as fact |
| Ambiguous statement | Name it; offer options; do not record as fact until resolved |
| Implied fact from context | Search the record first (`refs/planning/challenge-layers.md` ladder step 2). Recorded or user-stated → record with a citation, no question. Silent and blocking → confirm |
| Inferred `existence` / `commitment` from repo scan | Confirm before recording `project_posture` ([project-posture.md](project-posture.md)) |
| Off-level owner unclear | Ask which document owns this answer ([note-sessions.md](note-sessions.md)); do not record on the current level |
| Industry default | Record it as an `assumed` backlog entry and list it; ask only when the ask rule holds (`refs/planning/decision-horizons.md`) |
| Prior level fact seems wrong | A later user statement or recorded decision corrects it → fix the stale wording across stems, no question. Two user statements conflict → reconcile per **Conflict resolution** below; skip if already clarified in session state or raw-history unless new evidence reopens the tension |
| User accepts a gap | Record as `assumption` with `blocking` set as the user stated; not as fact |

**Founder end-word:** a stated user answer or recorded decision is final — no re-confirm, no re-ask without new evidence (`refs/planning/challenge-layers.md` ladder step 4). The quality veto and risk-accept still apply.

**Never silently drop** user qualifiers (e.g. "mostly", "except for", "only in prod").

**Never record as fact** a statement that is still unclear or ambiguous. An accepted gap is an assumption, not truth.

## Nuance capture

Preserve in `decisions[]` or `level_facts`:

- Scope boundaries ("only enterprise tier", "not mobile")
- Temporal qualifiers ("by Q3", "after migration")
- Conditional behavior ("if SSO enabled")
- Priority signals (MoSCoW / Kano / RICE / **P1–P3 on PRD requirement leaves only** — never P-tags elsewhere)
- Negative requirements ("must NOT store PII")

Flattening nuance into generic statements is a gate failure.

## Goal re-anchoring

At each level transition and after major decisions:

1. Restate the user's **primary goal** from executive-summary vision/problem **prose**. Cite a ranked metric as `goal_ref` (`ES-*`).
2. Show how the current level's work serves that goal in one sentence.
3. If current facts drift from goal → surface misalignment via question. When misalignment traces to a **frozen Discover-level Must / metric / OMTM**, name a ranked **Plan→Discover reopen** candidate and route `ask-discover` — do not silent-unfreeze or treat as Plan-only WWAS trim ([cascade.md](cascade.md) Inheritance rule 6).
4. Resurface any **standing red flags** ([note-sessions.md](note-sessions.md)) — never leave them silent across re-anchors.

## Standing self-challenge (auto-reflection)

At **every** Plan phase transition (before marking a phase todo `completed`, advancing, or offering freeze) — not only on conflict or major decisions. This **is** the auto-reflection layer (`refs/planning/challenge-layers.md`) — continuous, no formal report.

1. Ask: does continuing **this exact step, as written**, still serve the real goal for **this real scenario** — or has something diverged that the fixed procedure did not anticipate?
2. If yes (still serves) → proceed; record a one-line reflection when non-obvious (auto-close when alternatives unlikely).
3. If no / uncertain → stop advancing: founder question (delivery per effective `question_mode`), scoped `--challenge` (**standard**), or Plan→Discover reopen — do not execute the next hard-coded step because the checklist says so. Two+ plausible alternatives → founder question required (not hardcoded `AskQuestion`).
4. Open standing red flags and Discover-reopen candidates always count as “uncertain” until founder accept or route.

This is **not** user-invoked `--challenge` and **not** smells ([req-smell.md](req-smell.md)). When auto-reflection finds load-bearing mismatch, escalate to standard challenge or upstream reopen.

## Conflict resolution

When child level contradicts parent, or two user statements / recorded facts disagree:

1. Present both statements side by side (one line each).
2. **Already clarified?** If a prior turn recorded `type: conflict_resolution`, or the user already explained how both hold or which wins — apply that; do not re-ask. **Reconfirm** is allowed when **new** evidence reopens the same tension (e.g. a new statement revives the old contradiction).
3. **Not yet resolved** — ask for the user's **explanation or rationale** first (what changed, which reflects intent, how both can be true). Prefer rationale-first prompts over narrow option forks or “pick A vs B” unless effective `question_mode` is `ask` and 2–4 options are genuinely crisp.
4. Record resolution as `decision` with `type: conflict_resolution`.
5. Update affected `level_facts` in both levels if needed.

## Decision log format

Stored in `session-state.json` (not raw-history). Verbatim Q&A is YAML history only.

```json
{
  "id": "d-001",
  "level": "prd",
  "type": "decision|assumption|conflict_resolution|nuance|project_posture|scope_change|note_routed|viability_verdict|rationale|re_decision|revival",
  "text": "Full decision text with qualifiers preserved",
  "goal_ref": "ES-1",
  "parent": "BRD-2",
  "blocking": false,
  "user_confirmed": true,
  "timestamp": "ISO-8601"
}
```

| `type` | When |
|--------|------|
| `project_posture` | Existence × commitment confirmed (includes `domain_context`) |
| `scope_change` | New Must after `signed_v1` (or reject inflation) |
| `note_routed` | Off-level answer parked, deepened, applied, or discarded |
| `viability_verdict` | Gate 7 / premise-test verdict recorded (`proceed` … `kill`); `text` names dissenting seats |
| `rationale` | Ranked-leaf decision minted; `text` cites `r-NNN` — body lives in the ledger |
| `re_decision` | Queue item drained (keep / postpone / kill / revive) |
| `revival` | Killed item revived as a **new** id; `text` points at the graveyard snapshot |

Do not copy `flips_when`, evidence claims, or graveyard snapshots into this log. Pointer + type only.

## Assumption format

```json
{
  "id": "a-001",
  "level": "mrd",
  "text": "Target market is mid-market SaaS (50-500 employees)",
  "goal_ref": "ES-2",
  "blocking": false,
  "source": "user_stated|inferred|search_result|record",
  "validated": false
}
```

`source: inferred` requires confirm-before-record. Do not set `validated: true` unless the user confirmed or evidence landed.

## Question patterns

| Pattern | `ask` mode | `text` mode | `auto` mode (per-question) |
|---------|------------|-------------|----------------------------|
| Single-select | `AskQuestion` single-select | Numbered list; "reply with number" | Short (≤3 terse options, question ≤~120 chars) → `AskQuestion`; else → inline text |
| Multi-select | `AskQuestion` multi-select | Bulleted options; "reply with numbers or names" | ≥3 substantive options or long labels → inline text |
| Confirm | `AskQuestion` confirm | "Confirm: [statement] — yes/no?" | Yes/no or short confirm → `AskQuestion` |
| Free-text follow-up | `AskQuestion` with Other | "Or describe in your own words:" | Long prompt or multi-paragraph fork → inline text always |
| Challenge remediation fork | `AskQuestion` when effective `ask` | Full A\|B\|C context inline when effective `text` | Multi-paragraph post-report fork → **text** always (`refs/planning/challenge-layers.md`) |

**Adaptive heuristic (canonical):** when effective mode is `adaptive`, choose `delivery` per clarification:

| Signal | Deliver as |
|--------|------------|
| Question text > ~120 chars **or** any option label > ~60 chars **or** ≥3 options with substantive prose | **text** — full context, recommendation, numbered/bulleted options in chat |
| Short confirm, single-select ≤3 terse options, yes/no | **AskQuestion** |
| Multi-paragraph remediation fork (challenge post-report) | **text** (always under auto) |

Discover copy stays in sync: [goal-anchor.md](../../rr-discovery/refs/goal-anchor.md) § Question patterns.

After each answer: append raw-history YAML, then update the decision/assumption log in session state, then continue the current Plan phase. Off-level answers: classify owner first ([note-sessions.md](note-sessions.md)); `type: note_routed` when parked.

Posture confirm: `type: project_posture`, `user_confirmed: true`. New Must after `signed_v1`: `type: scope_change` or reject — [project-posture.md](project-posture.md).

## Session completion signals

Phrase recognition only ("done", "that's enough", "good to proceed", "move on", "next level", "stop", "pause", "done for now").

| Signal | Action |
|--------|--------|
| **Advance** | Phase Done-when met; auto-reflection clear; no binding Gate 7 `hold`/`kill`; clarifications drained or accepted |
| **Stop / pause** | User stop/pause; pending clarifications; binding panel `hold`/`kill`; open quality debt without risk-accept |
| **Do not offer freeze** | Standing red flag / Discover-reopen open; smell-clean alone — freeze bar per [execute-handoff.md](execute-handoff.md) |

"move on" is not a gate bypass. Cascade order / humanize-before-select: [cascade.md](cascade.md).
