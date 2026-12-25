---
name: recipe-context-engineer
description: Hardens scoped skills, commands, rules, agents, and workflows via gated design and write loops—slash or explicit Read only.
disable-model-invocation: true
allowed-tools: Read, Write, Edit, Bash(python3 *scripts/audit_static.py*), Bash(python3 *scripts/render_ce_report.py*), Bash(python3 *scripts/seed_apply_plan.py*), Bash(python3 *scripts/open_doc.py*), Bash(*.venv/bin/python *scripts/audit_static.py*), Bash(*.venv/bin/python *scripts/render_ce_report.py*), Bash(*.venv/bin/python *scripts/seed_apply_plan.py*), Bash(*.venv/bin/python *scripts/open_doc.py*), Bash(git status --porcelain*), Task, AskQuestion, TodoWrite
---

# Context engineer

## Purpose

Make **skills, commands, rules, agents, and workflows** discoverable, bounded, and safe to reuse—**author-to-bar** on every write (type rubric + opportunity-clean), without mixing judgment workflows with high-risk edits or shipping gate-clean / improve-dirty debt.

## When to use

- Picking or narrowing **artifact type** (including Skill+Ref and ref file)
- **Auditing**, **improving** (compliance + opportunities + absorb), **fixing**, **creating**, **extracting**, **testing**, **comparing**, or **learning from a live run miss (patch or friction)** on a scoped artifact file
- **Clarifying** outcome, audience, and failure modes before authoring

## When not to use

- Ad-hoc **production code review** with no artifact path
- **Ambient** "audit everything" or "improve this skill" without a declared target file or live miss
- Repo-wide exploration without a scoped question

## Procedure

Every invocation follows this loop. Compress steps only when the user message already satisfies them.

```
1. Intake   — read user message + editor context; Read `refs/disambiguation.md`
            Done when: disambiguation loaded; path resolved or Exit stop fired
2. Classify — type per **Artifact types**; if unclear → one AskQuestion (hints: `refs/classify.md`)
            Done when: type stated (or assumption noted once)
3. Route    — if action unclear → `refs/gate-prompts.md` action-routing
            Done when: action id known (or design-assist default stated)
4. Advise   — `refs/advisory.md` for create, design, extract, fix, redesign; skip audit, audit-redesign, improve, test, diff, learn
            Done when: gaps listed or Advise skipped per action table
5. Act      — Read and execute `refs/actions/<action-id>.md`; TodoWrite step ids from that ref (or single-shot N/A when action allows)
            Done when: action ref steps complete per that ref's Stop/Done when
6. Close    — `refs/close-contract.md` + gate or `refs/ui-brand.md` Next Up
            Done when: matching post-*-routing gate or Next Up emitted
```

**Intent seeding:** User states an action (a verb, or a flag in `refs/params.md`) → skip step 3, go to step 5. Effective `auto` and its gate skips: `refs/auto-policy.md`.

**No deferral:** After step 6, if the user picks a follow-on, re-enter at step 5—do not tell them to type a command.

## Artifact types

Pick the **narrowest** type; do not merge types. A folder with SKILL.md + `refs/` is **Skill+Ref**, not plain **Skill**.

| Type | When |
|------|------|
| **Skill** | Reusable procedure or policy; single SKILL.md, no sibling `refs/` pack |
| **Skill+Ref** | Base SKILL.md + `refs/` (or `references/`) loaded per progressive disclosure—variant or deep-dive refs |
| **Ref file** | Skill-private `refs/*.md` (or `references/*.md`) — not an entry point; loaded because parent SKILL / action Ref index names it |
| **Command** | Named slash entry with fixed input/output contract |
| **Agent** | Isolated-role Task executor with Role / Tools and boundaries / Stop / Inputs / Outputs (`agents/` or `agents/<group>/`) |
| **Inline executor** | Parent-only Task executor under `refs/executors/<role>.md` — agent body shape, no discovery frontmatter; spawned via `generalPurpose` + Caller Load |
| **Rule** | Always-on or glob-scoped constraint |
| **Workflow** | Multi-step orchestration with delegation and per-step outputs |

## Ref index

Draft/gates/probes/templates/rubrics load only from the **action** Ref index (`refs/actions/<id>.md`)—that table is SoT for staged Reads. Do **not** treat the Authoring table below as always-on.

### Orchestration (always)

| Ref | Read when |
|-----|-----------|
| `refs/params.md` | Flags + declared defaults |
| `refs/auto-policy.md` | Autonomy; SoT for gate skips under effective `auto` |
| `refs/classify.md` | Step 2 detection hints; fix-vs-redesign + README routing |
| `refs/disambiguation.md` | Step 1 |
| `refs/questioning.md` | Intake gaps; clarify steps (incl. skill-UX gate); **Delivery channels** |
| `refs/advisory.md` | Step 4 |
| `refs/gate-prompts.md` | Routing, skill-ux-delivery, and post-action gates |
| `refs/ui-brand.md` | Action banners and Next Up |
| `refs/close-contract.md` | Step 6; template follow-ups |

### Authoring (action Ref index only)

Load these only when the active action Ref index names them (create/design/extract/fix/redesign draft paths)—not on audit / improve / test / learn / diff alone.

| Ref | Read when |
|-----|-----------|
| `refs/chat-orchestration.md` | Authoring workflows/commands |
| `refs/design/design-core.md` | Draft/plan: shared principles + type picker |
| `refs/design/skill-design.md` | Authoring skills (invoke + allowed-tools) |
| `refs/design/command.md` | Authoring commands |
| `refs/design/agent.md` | Authoring plugin agents |
| `refs/design/inline-executor.md` | Authoring parent-only Task executors (`refs/executors/`) |
| `refs/frontmatter-schemas.md` | Frontmatter field SoT (draft/gates) |
| `refs/readme-spec.md` | Skill folder README (bidirectional spec) |
| `refs/lexicon-spec.md` | Plugin/skill ACRONYMS + GLOSSARY companions |
| `refs/helper-cli.md` | Target has `scripts/` or deterministic fetch/filter/id-keyed write case |
| `refs/template-required-map.md` | Drafting; reflection evidence |

## Exit conditions

| Condition | Exit behaviour |
|-----------|----------------|
| Path unresolvable after 2 AskQuestion rounds | Stop. "Cannot proceed without a target path." |
| Action type unresolvable after 1 AskQuestion | Default to design-assist; state default |
| Contradiction unresolved after 1 AskQuestion | Conservative default per `refs/disambiguation.md`, stated once; if that default is unsafe → "Conflicting signals: [A] vs [B]. Rephrase and re-invoke." Stop. |
| Instruction still unclear after 1 AskQuestion + 1 open ask | Proceed with the stated assumption |
| Write-path gate FAIL after 2 revision cycles | Stop; report the named FAIL, ids, and written paths (review or revert via git). Do not claim done. |
| Bash unavailable (`audit_static.py` missing) | **Audit:** `STATIC SKIPPED`; continue judgment. **Write paths:** `STATIC SKIPPED` in the close packet; do not claim done. |
| Advisory produces 0 gaps | Skip Advise silently |
| No matching ref for a required Load | Use SKILL invariant + this Exit table; do **not** invent a ref. Stop if the action cannot proceed without that ref. |

## Scripts

Plugin-root `scripts/` need Python 3.14+ with `scripts/requirements.txt` (bootstrap: plugin `CLAUDE.md` **Python runtime**). `<py>` = `python3` when it meets that bar, else `.venv/bin/python`.

| Script | Run | Used by |
|--------|-----|---------|
| `audit_static.py` | `<py> <plugin_root>/scripts/audit_static.py <target's plugin root> <path relative to it>`; output headed `unknown` for a skill, command or agent = wrong root, most checks were skipped | audit, write-gate static |
| `seed_apply_plan.py` | user-project root: `<py> <plugin_root>/scripts/seed_apply_plan.py <scratch-dir>` | improve merge (lanes) |
| `render_ce_report.py` | user-project root (paths confined to cwd): `<py> <plugin_root>/scripts/render_ce_report.py <kind> --in <json> --out <md>` | improve reports; exit 2 = fix JSON and re-run |
| `open_doc.py` | user-project root (path confined to cwd): `<py> <plugin_root>/scripts/open_doc.py <file>` | **approve-apply-plan**, **post-learn-routing**; exit 0 prints `opened` or `not-opened` + absolute path; exit 2 = file missing, outside the cwd or not a document (Markdown, text, HTML) |

## Actions

| Action id | Outcome | Run |
|-----------|---------|-----|
| create | New artifact from template + write gates | `refs/actions/create.md` |
| extract | Draft + provenance from context | `refs/actions/extract.md` |
| audit | Static + rubric report (no edits) | `refs/actions/audit.md` |
| audit-redesign | Ranked improvement opportunities (no edits) | `refs/actions/audit-redesign.md` |
| improve | Parallel audits → merge → fix then redesign under write gates; `--optimize` ≡ `--improve` | `refs/actions/improve.md` |
| fix | Edits for existing intent; opportunity-clean on touched sections | `refs/actions/fix.md` |
| redesign | Change outcome/scope + write gates | `refs/actions/redesign.md` |
| learn | Gap package from a live run miss—patch or friction; `--learn --auto` ≡ `--auto-learn` chains autonomous absorb (`refs/auto-policy.md`) | `refs/actions/learn.md` |
| test | Behavior probe report | `refs/actions/test.md` |
| diff | Two-path tradeoff summary | `refs/actions/diff.md` |
| design | Inline write from classify/clarify | `refs/actions/design.md` |

**Routing (fix vs redesign):** `refs/classify.md` **Routing** section.

**README ↔ SKILL routing:** `refs/classify.md` **README routing** section.

**Design assist:** Classify + Clarify until user requests file write → **design** action.

## Execution rules

- **Action ref is source of truth** for steps, staged Reads, and stop rules.
- **Author-to-bar:** Write paths author against design refs + `improvement-patterns.md`; reflection must pass judgment + harness + **opportunity-clean**. FAIL-scoped change sets ≠ thin first writes left for `--improve`.
- **Write-path priority** (higher wins when rules conflict): 1. safety floor (`refs/auto-policy.md`) → 2. outcome preservation (fix) or approved delta (redesign) → 3. FAIL-scoped set: every FAIL / Absorb id → 4. opportunity-clean — whole artifact on create/design/extract/redesign, **touched sections** on fix (untouched survivors → non-blocking close follow-up) → 5. minimal diff.
- **Anti-cheat:** never draft thin expecting `--improve`, `audit-redesign`, or a verify Task to fill gaps. The only executor run inside a write path is the `auto`-mode **Independent verify gate** (`refs/actions/shared-write-gates.md`).
- **Write-direct, no git ship:** write paths Edit the live target files, then run `refs/actions/shared-write-gates.md` on disk — no draft, no approve-before-write. Before the first Edit, run `git status --porcelain <target paths>`; pre-existing uncommitted changes go in the close packet, because a git restore would discard them; not a git repo or git missing → proceed and state `no git rollback` in the close packet (never ask). Never `git add` / `git commit` / push / PR.
- **TodoWrite:** `merge: false`; one todo per step id; mark `completed` before advancing. **Single-shot N/A** (one line) allowed for `audit`, `audit-redesign`, `diff`, and `test`; required for write paths and `improve`. Under **improve** nested apply: only `improve-1…6` todos — do not spawn nested `fix-*` / `redesign-*` lists (`actions/improve.md` Stop).
- **Visual output:** Stage banner at action start (`ui-brand.md`).
- **Post-action:** `close-contract.md`—never end on a bare report.
- **Question delivery:** Prefer AskQuestion; text-mode same options (no stall) — SoT `refs/questioning.md` **Delivery channels**.
- **Skill UX clarify:** On create/design skills, resolve **skill-ux-delivery** after invoke mode; draft wires authored Delivery channels (or one-line N/A) into the new artifact — maintain contract for dogfooded skills.
- **Authored Delivery channels:** When this skill authors skills/commands/workflows that use AskQuestion, those artifacts must include the same fallback rule (`design/design-core.md`).
