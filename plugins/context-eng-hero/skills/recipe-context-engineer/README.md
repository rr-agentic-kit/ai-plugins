# recipe-context-engineer

Author-to-bar orchestrator for designing, auditing, fixing, and creating plugin context artifacts.

## Why

Plugin teams ship skills, commands, rules, agents, and workflows that other engineers and agents reuse. Those definitions fail when they are hard to discover, unbounded, or unsafe to edit without gates. This skill exists so authors can harden one scoped artifact at a time—with mechanical checks and judgment rubrics—without turning every session into ambient code review.

**Done when:** A target path has a clear type, a chosen action completed, and (on write paths) reflection (judgment + harness + opportunity-clean) + pre-ship + Write + post-write static passed—or the user has an explicit draft-only outcome. **CE-written on disk ⇒ next `--improve` is diagnosis-only with empty apply lists** (or only low/deferred)—that improve-clean result is the author-to-bar proof.

## What

- **Artifact types:** Skill, Skill+Ref, ref file, command, agent, rule, workflow
- **Human spec:** Sibling `README.md` holds Why/What/When; `SKILL.md` holds Procedure (bidirectional per `refs/readme-spec.md`)
- **Lexicon:** Plugin-root `ACRONYMS.md` + `GLOSSARY.md` (always required; harvest overloaded plugin-wide senses on create/design/redesign/extract per `refs/lexicon-spec.md` — not flags/templates)

### Verification

Mechanical static audit; judgment type rubrics; prompt-based behavior probes.

## Actions

| Action | Outcome | Pick when |
|--------|---------|-----------|
| create | New artifact from template + write gates | New folder or file; no existing definition to extract from |
| extract | Draft + provenance from context | `SKILL.md` exists; user wants README or spec from definition |
| audit | Static + rubric report (no edits) | Check compliance quality without changing files |
| audit-redesign | Ranked Keep/Improve/Restructure opportunities (no edits) | Improvement diagnosis only; no auto-apply |
| improve | Parallel compliance + opportunity audits, then absorb under write gates; `--optimize` ≡ `--improve` | Declared path; want diagnose-and-apply (`--improve` / `--optimize`) |
| fix | Edits for existing intent + whole-artifact opportunity-clean | Audit or test FAIL; same outcome and scope |
| redesign | Change outcome/scope + write gates | Wrong capability, audience, or outcome |
| learn | Gap package from a live run miss—patch or friction; `--learn` interactive; `--learn --auto` ≡ `--auto-learn` = silent learn → absorb → gates with no approval stops (write gate auto-approves on PASS) | Live run miss (patch or friction); fold learning back via fix/redesign |
| test | Behavior probe report; `--blind` = execute-then-judge (dry-run subject Task + judge that sees transcripts only) | Verify agent behavior against prompts |
| diff | Two-path tradeoff summary | Compare two approaches or paths |
| design | Inline write from classify/clarify | Classify/clarify done; user requests file write this turn |

## When

### Use when

- Picking or narrowing artifact type (including Skill+Ref and ref file)
- Auditing, improving, fixing, creating, extracting, testing, comparing, or learning from a live run miss (patch or friction) on a scoped definition
- Clarifying outcome, audience, and failure modes before authoring
- Generating or updating a skill README from an existing `SKILL.md` (**extract**)
- Packaging gaps after a live run miss (patch or friction) so fix/redesign can absorb without re-deriving the miss (**learn**); topics are internal → handover (no approve gate); `--learn --auto` / `--auto-learn` runs the whole chain autonomously on plugin source (absorb included; write gate auto-approves on PASS)

### Avoid when

- Ad-hoc production code review with no artifact path
- Ambient "audit everything" or "improve this skill" without a declared target or live miss
- Repo-wide exploration without a scoped question

## Philosophy

- **Author-to-bar** — first-write completeness: draft already satisfies type rubric **and** leaves no ranked-eligible opportunity (`impact` high|medium with improve’s confidence filter); **on-disk** CE write success ⇒ next `--improve` is diagnosis-only with empty apply lists (instruction-quality proof)
- **FAIL-scoped changes** — on fix/absorb, change only what FAILs and ranked absorb require (don’t invent unrelated capabilities)—not permission to ship thin and thicken later via `--improve`
- **Anti-cheat** — do **not** spawn `improve`, `audit-redesign`, or opportunity Tasks as part of create/design/fix/redesign/extract drafting; verify opportunity-clean **inline** in pre-write reflection
- **Two-level audit** — compliance (`audit`: binary ship/write gate) stays separate from improvement (`audit-redesign`: ranked Keep/Improve/Restructure); `--improve` remains because writes can still miss, artifacts may be **manual / non-CE**, and later edits can land outside this skill—not because CE create should ship thin and thicken via improve
- **Live-miss → learn → absorb** — diagnose existing skill gaps from a live run miss (patch or friction); packages handover without a topics gate; fix/redesign folds the handover in; `--learn --auto` ≡ `--auto-learn` runs silent learn then absorb on plugin source with no approval stops (write gate auto-approves on PASS; zero gaps → Next Up only; never invent source)
- **Scoped-only** — one declared artifact path per session; never ambient repo review
- **Spec/executor split** — README = human spec; `SKILL.md` = Procedure and action refs
- **Gates-before-write** — draft in memory → reflection (judgment + harness + opportunity-clean) → pre-ship → approve Write to final paths → post-write static

## UX

### Invoke

`disable-model-invocation: true` — start via slash or explicit `Read` of `SKILL.md`; not ambient.

### Intake

Read user message and editor context; route plain requests to classified action via disambiguation and classify refs.

### Clarify

AskQuestion (or text-mode same options) on path/action/type/invoke/skill-UX; create/design: **skill-ux-delivery** after invoke — SoT `refs/questioning.md`. Shared flags + defaults: `refs/params.md`; autonomy: `refs/auto-policy.md`. Learn: no topics approve gate; `--learn --auto` / `--auto-learn` skips confirms and the absorb write-gate question (auto-approve on PASS). `--improve --auto` / `--optimize --auto` (`--optimize` ≡ `--improve`) skips approve-apply-plan and post-improve-routing on PASS paths. Bare `--auto` on fix/redesign skips post-action routing.

### Output

Stage banners per action; PASS/FAIL evidence tables; draft-only in chat when write gates fail.

### Close

**Next Up** or **AskQuestion** follow-ups; re-enter Act on user choice—no slash deferral.

## Design notes

- **Self-invoke** (`disable-model-invocation`) — orchestrator is expensive; requires explicit invocation
- **Dual close surface** — skill uses AskQuestion; commands may name slash as user homework only
- **STATIC SKIPPED** — audit continues judgment; write paths block until static PASS or user accepts draft-only
- **First-write completeness** — draft loads design refs + `improvement-patterns.md`; ship only when opportunity-clean would pass (not “smallest draft / thicken via improve”)
- **audit-redesign + improve** — diagnosis-only `audit-redesign`; `--improve` owns parallel Task audits (lean JSON → `render_ce_report.py`) + gated apply for residual misses, manual/non-CE artifacts, and out-of-band edits; Write leaves unstaged dirty (parent-only executors; not catalog agents)
- **Inline executor authoring** — parent-only Task executors SoT: `refs/design/inline-executor.md`; exemplar = `refs/executors/compliance.md` + `opportunity.md` under improve; `blind-subject.md` + `blind-judge.md` under test `--blind` (sequential, read-only)
- **Question tool fallback** — AskQuestion preferred; text-mode channel mandatory when tool/harness missing (`refs/questioning.md`)

## Constraints

| Topic | Fact |
|-------|------|
| **Invoke** | `disable-model-invocation: true` — slash or explicit `Read` of `SKILL.md` |
| **Author-to-bar** | First-write completeness + opportunity-clean before Write to final paths; improve-clean on disk = instruction proof; FAIL-scoped ≠ thin draft; no spawn-improve-as-write-substitute |
| **Write gates** | Memory draft → pre-write reflection (judgment + harness + opportunity-clean) → pre-ship → approve-revise-abort Write → post-write static; `--improve` leaves touch-list paths unstaged (never `git add`) |
| **Paths** | Plugin-relative only; no `..` or absolute paths in authored content |
| **README ↔ SKILL** | README = spec; SKILL = executor. Extract derives README from SKILL constraints, not Procedure paste |
| **Lexicon** | `ACRONYMS.md` + `GLOSSARY.md` at plugin root (or skill sibling if standalone); harvest overloaded plugin-wide senses (not flags/templates); empty tables allowed |
| **Skill UX** | Create/design: resolve **skill-ux-delivery**; audit catches lexicon + `*.clarify.delivery-channels` |
| **Clarify caps** | Path unresolvable after 2 AskQuestion rounds → stop; action unresolvable after 1 → default design-assist |
| **Write gate cap** | FAIL after 2 revision cycles → draft-only in chat |

## Notes

- Static audit: `scripts/audit_static.py` from plugin root
- Improve report render: `scripts/render_ce_report.py` (schemas + Jinja under `refs/templates/reports/`)
- Type rubrics (compliance): `refs/rubrics/`
- Improvement rubric (audit-redesign): `refs/rubrics/audit-redesign.rubric.md`
- Behavior probes: `refs/prompts/`

Executor source of truth: `SKILL.md`. This README is the human spec—not a Procedure echo.
