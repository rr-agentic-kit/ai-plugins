# recipe-context-engineer

Author-to-bar orchestrator for designing, auditing, fixing, and creating plugin context artifacts.

## Why

Plugin teams ship skills, commands, rules, agents, and workflows that other engineers and agents reuse. Those definitions fail when they are hard to discover, unbounded, or unsafe to edit without gates. This skill exists so authors can harden one scoped artifact at a time—with mechanical checks and judgment rubrics—without turning every session into ambient code review.

**Done when:** A target path has a clear type, a chosen action completed, and (on write paths) the target was written and static + reflection (judgment + harness + opportunity-clean) + pre-ship passed—or a named gate FAIL was reported. **CE-written on disk ⇒ next `--improve` is diagnosis-only with empty apply lists** (or only low/deferred)—that improve-clean result is the author-to-bar proof.

## What

- **Artifact types:** Skill, Skill+Ref, ref file, inline executor, command, agent, rule, workflow
- **Human spec:** Sibling `README.md` holds Why/What/When; `SKILL.md` holds Procedure (bidirectional spec)
- **Lexicon:** Plugin-root `ACRONYMS.md` + `GLOSSARY.md` (always required; harvest overloaded plugin-wide senses on create/design/redesign/extract — not flags/templates)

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
| fix | Edits for existing intent; opportunity-clean on touched sections | Audit or test FAIL; same outcome and scope |
| redesign | Change outcome/scope + write gates | Wrong capability, audience, or outcome |
| learn | Gap package from a live run miss—patch or friction; `--learn` interactive; `--learn --auto` ≡ `--auto-learn` = silent learn → absorb → gates with no approval stops | Live run miss (patch or friction); fold learning back via fix/redesign |
| test | Behavior probe report; `--blind` = execute-then-judge (dry-run subject Task + judge that sees transcripts only) | Verify agent behavior against prompts |
| diff | Two-path tradeoff summary | Compare two approaches or paths |
| design | Inline write from classify/clarify | Classify/clarify done; user requests file write this turn |

## When

### Use when

- Picking or narrowing artifact type (including Skill+Ref and ref file)
- Auditing, improving, fixing, creating, extracting, testing, comparing, or learning from a live run miss (patch or friction) on a scoped definition
- Clarifying outcome, audience, and failure modes before authoring
- Generating or updating a skill README from an existing `SKILL.md` (**extract**)
- Packaging gaps after a live run miss (patch or friction) so fix/redesign can absorb without re-deriving the miss (**learn**); topics are internal → handover (no approve gate); `--learn --auto` / `--auto-learn` runs the whole chain autonomously on plugin source (absorb included)

### Avoid when

- Ad-hoc production code review with no artifact path
- Ambient "audit everything" or "improve this skill" without a declared target or live miss
- Repo-wide exploration without a scoped question

## Philosophy

- **Author-to-bar** — the first write meets the type rubric and is opportunity-clean; a CE-written artifact should leave the next `--improve` with empty apply lists
- **FAIL-scoped, not thin** — fix/absorb changes what FAILs and ranked absorbs require; never ship thin to thicken later
- **Independent grading where the human steps out** — `auto` write paths are re-graded by executors that did not write them; manual paths rely on the user's own review (close packet + git diff)
- **Two-level audit** — compliance (binary gate) stays separate from improvement (ranked opportunities); `--improve` covers misses, non-CE artifacts, and out-of-band edits
- **Live-miss → learn → absorb** — package gaps from a live miss and fold them in via fix/redesign; `--auto-learn` runs the chain unattended
- **Scoped, write-direct** — one declared path per session; edit the live files, then static → reflection → pre-ship verify on disk; git is the review and rollback

## UX

### Invoke

`disable-model-invocation: true` — start via slash or explicit `Read` of `SKILL.md`; not ambient.

### Intake

Read user message and editor context; route plain requests to classified action via disambiguation and classify refs.

### Clarify

AskQuestion (or text mode with the same options) on path, action, type, invoke, and skill-UX gaps. `--auto` variants skip approvals per the autonomy policy (see Notes).

### Output

Stage banners per action; PASS/FAIL evidence tables; named FAIL report (with written paths) when write gates fail. A plan or handover to decide on opens in the editor first, and the question states its path.

### Close

**Next Up** or **AskQuestion** follow-ups; re-enter Act on user choice—no slash deferral.

## Design notes

- **Self-invoke** (`disable-model-invocation`) — the orchestrator is expensive, so it needs an explicit invocation
- **STATIC SKIPPED** — audit continues on judgment; write paths report it and never claim done
- **Parent-only executors** — improve's audits, the `auto` verify gate, and `test --blind` run as Task executors defined in refs (not catalog agents); reports go lean JSON → script render
- **Question tool fallback** — AskQuestion preferred; a text-mode channel is mandatory when the tool or harness is missing

## Constraints

| Topic | Fact |
|-------|------|
| **Invoke** | `disable-model-invocation: true` — slash or explicit `Read` of `SKILL.md` |
| **Author-to-bar** | First-write completeness + opportunity-clean before claiming done; improve-clean on disk = instruction proof; FAIL-scoped ≠ thin first write; no spawn-improve-as-write-substitute |
| **Write gates** | Write live target paths → static (+ tests for `scripts/`) → reflection (judgment + harness + opportunity-clean) → pre-ship → independent verify (`auto` only); no draft or approve-before-write; never `git add` |
| **Paths** | Plugin-relative only; no `..` or absolute paths in authored content |
| **README ↔ SKILL** | README = spec; SKILL = executor. Extract derives README from SKILL constraints, not Procedure paste |
| **Lexicon** | `ACRONYMS.md` + `GLOSSARY.md` at plugin root (or skill sibling if standalone); harvest overloaded plugin-wide senses (not flags/templates); empty tables allowed |
| **Skill UX** | Create/design: resolve **skill-ux-delivery**; audit catches lexicon + `*.clarify.delivery-channels` |
| **Clarify caps** | Path unresolvable after 2 AskQuestion rounds → stop; action unresolvable after 1 → default design-assist |
| **Write gate cap** | FAIL after 2 revision cycles → named FAIL report; files stay for git review |

## Notes

- Scripts and run lines: SKILL **Scripts** (`scripts/audit_static.py`, `scripts/seed_apply_plan.py`, `scripts/render_ce_report.py`, `scripts/open_doc.py`; schemas + Jinja under `refs/templates/reports/`)
- Spec contracts: `refs/readme-spec.md`, `refs/lexicon-spec.md`
- Clarify + delivery channels: `refs/questioning.md`; flags: `refs/params.md`; autonomy + gate skips: `refs/auto-policy.md`
- Executors: `refs/design/inline-executor.md`, `refs/executors/`
- Type rubrics (compliance): `refs/rubrics/`; improvement rubric: `refs/rubrics/audit-redesign.rubric.md`
- Behavior probes: `refs/prompts/`

Executor source of truth: `SKILL.md`. This README is the human spec—not a Procedure echo.
