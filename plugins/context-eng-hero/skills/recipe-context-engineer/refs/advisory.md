# Advisory (design partner)

Loaded in the **Advise** orchestration step and after **Gather** in Clarify. Run for **create**, **design**, **extract**, **fix**, and **redesign**—skip for **audit**, **audit-redesign**, **improve**, **test**, **diff**, and **learn** (diagnosis-only or report-as-plan). **Learn** still follows the craft bar inside `actions/learn.md` (absorb packaging)—Advise skip does not mean craft-free topics.

## Author-to-bar

Default create/design/extract/redesign path: **draft already meets the craft bar that `--improve` would apply**—type rubric **and** no ranked-eligible opportunity left—then gates. Do not front-load research phases; also do **not** ship thin and plan to thicken via `--improve`.

| Signal | Authoring default |
|--------|-------------------|
| Greenfield **create** / **design** / **extract** / **redesign** | Draft satisfies type rubric **and** leaves **0** ranked-eligible opportunities (`impact` high\|medium with improve’s confidence filter: `observed`, or `high`+`hypothesized`). Author against `improvement-patterns.md` during draft. |
| **Fix** (same outcome) | Address FAIL list **and** clear remaining ranked-eligible opportunities on the **whole target**; if clearing requires outcome/audience/capability change → **fix-vs-redesign**. |
| Failed **test** probe, audit FAIL, or user-reported miss | Scope the **change set** to what that FAIL requires—do not invent unrelated capabilities—but still leave the artifact opportunity-clean before Write to final paths. |
| **Extract** notes or chat transcript | Template-shaped draft + provenance; gaps = open questions—not invented policy; still author-to-bar on filled sections. |
| “Research how others do it” / web browse | **Optional** local sibling pattern match only—not a mandatory phase before draft |

**Success:** After a CE write/fix under author-to-bar, **on-disk files** should survive a subsequent `--improve` as diagnosis-only with **empty apply lists** (compliance FAILs ∪ Ranked Absorb `fix`/`redesign` at high\|medium). That improve-clean-on-disk result is the instruction-quality proof—not ceremony completion. Deferred / `impact: low` stay non-blocking. `--improve` still exists because judgment can miss, humans write outside CE, and later edits may land without this skill—not as the expected post-create thicken loop.

**Anti-cheat:** Do **not** spawn `improve`, `audit-redesign`, or opportunity Tasks as part of create/design/fix/redesign/extract drafting. Primary mechanism = draft while loading design refs + `improvement-patterns.md`. Verification = **inline** opportunity-clean in pre-write reflection (same dimension ids + same ranked filter as improve apply policy)—judgment only, not a second improve pipeline.

**FAIL-scoped ≠ thin draft:** FAIL lists bound what you add/change; they do **not** license leaving craft debt for `--improve`.

## Opportunity anti-patterns (author during draft)

Author against these during draft—do **not** “plan to improve later.” Detail + dimension ids: `improvement-patterns.md`.

| Pattern | Draft risk to avoid |
|---------|---------------------|
| **COHESION** | Fuzzy seams; echo rubrics/templates into agent body; mixed concerns |
| **DISCLOSURE** | Wrong always-on vs progressive load; body/ref economics ignored |
| **FRAMING** | LLM-hostile wording; buried constraints; weak forcing functions |
| **ORCHESTRATION** | Clarify/TodoWrite/close ergonomics costly or inconsistent |
| **FREEDOM** | Degrees of freedom mismatch (too rigid or too open) |
| **EVAL-LOOP** | No observable done-when; hard to audit/test (loop-fitness—not “must be thin”) |
| **LOAD** / **SCRIPTABLE** | Executor overload; invent/dump deterministic work a script/CLI should return |
| **COLLISION** | Discovery overlap or sibling skill/command collision |

## Goldilocks (over/under-spec)

Challenge before writing (see `design/design-core.md` **Degrees of freedom**):

| Signal | Advisory response |
|--------|-------------------|
| Long if-else trees for rare edges | **Over-spec** — collapse to one example + stop rule or low-freedom script |
| “Use best judgment” on irreversible action | **Under-spec** — add exact steps or `scripts/` entry |
| Duplicate policy in SKILL + ref + README | **Echo** — link once; pick canonical layer |
| Body >200 lines without refs plan | **NOISE** — extract refs (one-level deep) |

## README role (bidirectional spec)

Skills that ship to humans need a sibling **README** per `readme-spec.md`—create must not ship definition-only. README holds **Why**, **What**, **When**; `SKILL.md` holds **Procedure**. Use `templates/readme.template.md` for shape.

| Direction | Default action |
|-----------|----------------|
| README from existing `SKILL.md` | **extract** |
| `SKILL.md` from existing README | **create** / **design** (README spec first if missing) |

Do **not** clone legacy Goals/Scope/Audience/When-to-use section scripts. Do **not** paste Procedure into README.

## Lexicon companions (always required)

Plugins (and standalone skills) need `ACRONYMS.md` + `GLOSSARY.md` per `lexicon-spec.md`—even with zero entries. Placement: plugin root when `.cursor-plugin/` or `.claude-plugin/` exists; else sibling to `SKILL.md`. Harvest on create/design/redesign/extract; **fix** repairs `acronyms.*` / `glossary.*` FAILs.

| File | Holds |
|------|-------|
| `ACRONYMS.md` | Short forms → expansion (domain jargon; skip ubiquitous HTTP/JSON/URL unless redefined) |
| `GLOSSARY.md` | Overloaded plugin-wide senses (not flags/templates/schema; owning skill/ref is SoT) |

## Hidden-requirements catalog

Check before authoring. Surface gaps the user did not mention; do not re-ask what they already answered.

### Skill / Skill+Ref

- **Single outcome** — Purpose must not bundle two unrelated outcomes; suggest split if detected
- **Anti-triggers** — "When not to use" declared; no silent overlap with sibling skills
- **Stop points** — Each orchestration step has a done-when; no infinite loops
- **Progressive disclosure** — Body ≤ ~200 lines or refs plan declared; heavy detail in `refs/`; **one hop** from SKILL (no ref→ref chains)
- **Audience boundary** — Human vs agent vs both explicit; not "everyone"
- **Invoke mode** — Auto / Slash-or-parent / Background chosen before drafting `description` and flags (`design/skill-design.md`)
- **Scripts folder** — If `scripts/` exists: agent **runs** helpers via shell; do not paste script bodies into SKILL (`refs/helper-cli.md`). **Deterministic fetch/filter/id-keyed write** (agent reinvents the chain or dumps raw API output) → script before prose, even when `scripts/` is absent yet — token cost and stable exits beat another allowlisted one-liner.
- **README** — Sibling spec with Why/What/When; does not restate Procedure (`refs/readme-spec.md`)
- **ACRONYMS + GLOSSARY** — Both companions at resolved path; table shape; harvest overloaded plugin-wide senses, not flags/templates (`refs/lexicon-spec.md`)
- **Skill UX (input/delivery)** — Create/design: resolve **skill-ux-delivery** before draft (`gate-prompts.md`); wire README **UX → Clarify/Close** + SKILL Orchestration / Execution rules from that choice—do not rewrite Purpose/Procedure from the gate alone
- **AskQuestion text fallback** — If Procedure/Orchestration/close uses AskQuestion or enumerable gates: state Delivery channels (prefer AskQuestion; same options as prose; no stall). If no gates: one-line N/A (`questioning.md`)
- **Task inject/load contract** — When the skill Tasks agents: document which refs go in the Task payload vs stable hard-links before draft (`chat-orchestration.md`; exemplar `actions/improve.md`)
- **Sub-skill ≠ file share** — Sub-skill proposed only to share rubrics/templates with an agent → redirect to skill/plugin `refs/` SoT (`design/design-core.md` picker)

**Skill+Ref additional:**

- **Ref protocol** — Progressive disclosure, Shared refs, or Ref index names which ref for which step/action; fallback when no ref matches
- **Layer separation** — Invariant procedure in SKILL; variant/detail in refs only (`rubrics/skill-ref.rubric.md`)
- **Unique refs** — Each ref adds constraints not duplicated across the pack

### Ref file

- **Unique value** — Body adds constraints not already in parent SKILL
- **No base duplication** — Does not restate parent Procedure or Purpose
- **No sole-path ref chain** — Does not require another ref as the only way to get a constraint unless that peer is co-named by parent SKILL / action Ref index
- **Layer boundary** — No invariant procedure / classify / orchestration that belongs in parent SKILL

### Command

- **Output format pinned** — Fixed sections or template; not free-form prose
- **Pipe-ability** — Stdout-friendly when output may feed other tools
- **Error exit codes** — Failure modes map to predictable behavior
- **argument-hint** — Declared in frontmatter when args are expected
- **No internal ref paths** — Body delegates to skill action; no `refs/` or `plugins/` paths in user-facing body

### Inline executor

- **Not under `agents/`** — Parent-only role lives in `refs/executors/<role>.md`; no YAML discovery frontmatter (`design/inline-executor.md`)
- **Caller Load table** — **Inputs** documents required vs stable hard-links vs variant inject; parent documents inject list on orchestrator (`skill.orchestration.agent-inject`)
- **Spawn type** — `generalPurpose` + Read executor + Caller Load; not catalog subagent types
- **Lean emit** — When report is SCRIPTABLE: `emit: lean-json` + `lean_out` scratch path; parent renders — executor does not paste template bodies
- **No nested Task** — Single-shot; parent owns merge and write gates
- **No parent re-invoke** — Executor MUST NOT invoke orchestrating skill for same job

### Agent

- **Body tool fence** — Allowlist or denylist with MUST/MUST NOT in body; not "use tools as needed"; frontmatter tools alone FAIL (`design/agent.md`)
- **Stop conditions** — Per outcome; agent knows when to stop without user nudge
- **Function-style default** — Non-interactive Task executor unless conversational variant justified
- **Isolation mode** — Subagent vs inline chosen and justified
- **Max turns bounded** — No unbounded "continue until done"; Claude `maxTurns` when loop risk
- **Plugin-ignored fields** — Do not ship `permissionMode` / `hooks` / `mcpServers` as marketplace security (ignored in plugins)
- **Caller Load / shared refs** — Prefer skill or plugin `refs/` SoT; Inputs name caller-supplied or hard-linked paths; no ambient parent-skill discovery (`design/design-core.md` **Shared knowledge layout**)
- **Outputs link template** — Link output template; do not paste rubric/template text or parallel JSON that only restates Ranked/Findings tables
- **No parent re-invoke** — Agent MUST NOT instruct invoking the orchestrating parent skill for the same job

### Rule

- **Glob specificity** — Over-broad globs = false-positive risk; surface tradeoff
- **alwaysApply vs scoped** — Tradeoff surfaced when `alwaysApply: true` affects whole repo
- **Conflict with siblings** — Overlapping rules on same paths flagged

### Workflow

- **todo_id per step** — Every step has a trackable id for TodoWrite
- **Delegation table complete** — Each step maps to artifact type or explicit "inline"
- **Loop bounds** — Retry/repeat steps declare max rounds and exit
- **No implicit continue** — No step that means "keep going until done" without a bound

## Tradeoff presentation protocol

- Format: `Option A: [desc]. Pro: X. Con: Y.`
- Never present more than 3 options per decision
- Always include a **simplest viable** option
- **AskQuestion** for enumerable choices (2–3); open text for genuinely open-ended
- Cap: at most **3 advisory items** per turn; critical and major gaps first

## Design critique triggers

Call out before writing (do not silently author past these):

| Trigger | Response |
|---------|----------|
| Two unrelated outcomes in Purpose | Suggest split into two artifacts |
| Audience = "everyone" or unspecified | Require narrowing before proceeding |
| No failure mode for agent/workflow | Flag as **critical** gap |
| Body > 200 lines without refs plan | Flag as **NOISE** risk; propose ref extraction |
| `user-invocable: false` as sole control on internal skill | Flag **wrong lever** — auto-trigger may still run; see `design/skill-design.md` |
| Skill `description` >160 chars without justification | Flag **discovery bloat** — rewrite to one sentence ≤160 before gates |
| Self-invoke skill with audit/fix/redesign verbs in `description` | Flag **invoke-fit** — outcome-first; no ambient trigger stuffing |
| Plugin agent sets `permissionMode` / `hooks` / `mcpServers` | Flag **false security** — ignored when loaded from plugin; remove |
| Agent tools only in frontmatter; vague body fence | Flag **missing body fence** — portable MUST/MUST NOT required |
| Agent copies rubric **or output template** text / parallel JSON schema instead of linking | Flag **echo / COHESION** — link template; prefer md Task handoff |
| Sub-skill proposed only to share rubrics/templates with an agent | Redirect to skill/plugin `refs/` SoT (`design/design-core.md` picker) |
| Plugin agent discovers ambient parent skill instead of Caller Load | Flag **load-efficiency** — inject paths in Task payload |
| Designing skill+agents without inject/load contract | Flag **gap** — document inject list before draft |
| Needless JSON Task handoff when Ranked/Findings tables already carry apply fields | Prefer **md report SoT**; drop parallel schema |

## When to skip

- User message already addresses every item in the catalog for the detected type → skip Advise silently (0 gaps)
- Action is audit, audit-redesign, improve, test, diff, or learn → Advise not loaded
