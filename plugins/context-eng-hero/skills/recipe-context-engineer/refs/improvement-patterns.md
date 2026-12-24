# Improvement patterns (audit-redesign taxonomy)

Use these labels in **audit-redesign** narrative opportunities. Parallel to `failure-patterns.md` (compliance FAIL taxonomy)—**do not** merge opportunity ids into type-rubric PASS/FAIL rows.

Map each opportunity to one primary pattern. Group bullets under one pattern when they share a root cause.

| Pattern | Meaning | Typical dimension ids |
|---------|---------|------------------------|
| **COHESION** | Unclear seams; mixed concerns; pack boundaries fuzzy | `imp.cohesion.seams` |
| **DISCLOSURE** | Wrong always-on vs progressive load; body/ref economics | `imp.disclosure.economics` |
| **FRAMING** | LLM-hostile wording; buried constraints; weak forcing functions | `imp.framing.llm` |
| **ORCHESTRATION** | Clarify/TodoWrite/close ergonomics costly or inconsistent | `imp.orchestration.ergonomics` |
| **FREEDOM** | Degrees of freedom mismatch (too rigid or too open) | `imp.freedom.fit` |
| **EVAL-LOOP** | Hard to audit/test; no observable done-when / auditable loop | `imp.eval.loop-fitness` |
| **LOAD** | Executor cognitive load; too many hops or decisions per turn | `imp.load.executor` |
| **SCRIPTABLE** | Agent forced to invent deterministic multi-step work (or dump→filter) a one-shot tool could return | `imp.load.executor` |
| **COLLISION** | Discovery overlap or sibling skill/command collision | `imp.discovery.sibling-collision` |

**Shared-knowledge examples** (same pattern labels; no new ids):

| Smell | Pattern |
|-------|---------|
| Echo of rubrics/output templates into agent body, or parallel JSON that restates Ranked/Findings | **COHESION** |
| Wrong always-on sub-skill used only to share static judgment/files | **DISCLOSURE** |
| Agent re-orchestrates / re-invokes parent skill for the same job | **LOAD** / **ORCHESTRATION** |
| Procedure makes the LLM mint/scan/allocate/parse via multi-step invent (registry ids, path walks) when a single CLI/script could emit the value | **SCRIPTABLE** |
| Shell/grep/find dumps large name lists into context for the LLM to filter, instead of emitting the needed value | **SCRIPTABLE** |

**Detect ≠ absorb:** Ranking **SCRIPTABLE** does **not** require `scripts/` on the skill today. Opportunity = the waste. Absorb (fix/redesign) separately chooses: point Procedure at an existing CLI, index a custom helper from the skill, or tighten stdout filters. When the waste is **report/scaffold paste** (large markdown tables, severity math, repeated report shapes), prefer the **Lean emit + schema + render** recipe in `helper-cli.md` / `templates/reports/README.md` over adding more prose procedure. Stock one-off `git`/`gh` calls are not auto-opportunities; custom repeated optimizations should be indexed from the skill when absorbed.

**Not compliance:** These are ranked improvement opportunities (Keep / Improve / Restructure), not ship-blocking FAILs. Compliance blockers belong in a skim section only—see `rubrics/audit-redesign.rubric.md`.

## Token waste (proof before deletion)

Delete text as waste only with one of these proofs. No proof → keep it. The unit is a section, row, line, or sentence; when a section ends up empty, delete its heading too. Pattern label: **DISCLOSURE**; dimension: `imp.disclosure.economics`.

| Proof | Holds when | Evidence to record |
|-------|------------|--------------------|
| **Duplicate** | Other text (a line, section, or code example) states the same rule with every threshold, exception, scope word, reason, key, and value. It sits in this file, in the loader, or in a file loaded on every path that loads this one, script-selected paths and fallbacks included (run the selector for each scope) | Both quotes + the loader line that loads the surviving copy, when that copy is in another ref |
| **Inert** | No step reads the text or acts on it: source links that no other line relies on, author notes | A search of the loader, the files it loads, and the scripts it runs, showing no use |
| **Self-correcting** | Every wrong choice is caught by a later build, startup, test, or review in the same workflow, on every version the file supports, the catch points to the right fix, and no worse choice passes. A failure that needs a rare request or rare data counts only if a test covers it | Each wrong choice, the error or finding seen in a run, and the fix it leads to |

**Ask first: without this line, what else could the model choose?** List the alternatives, including the quick ways to silence an error.

- **A worse alternative works and nothing later flags it** (less suitable or abandoned library, retired API or syntax that still compiles, ignored setting, slower design) → keep the line. Steering that choice is the file's main value.
- **A later step catches every wrong alternative** (syntax error, failed test, bug that review reports) → test the line against **Self-correcting**. If the catch was not seen in a run, set `confidence: hypothesized` and send the line to Deferred.
- **The loader is the step that does the catching** (review, security, or test skill) → **Self-correcting** never applies to its checks. When one loader both writes and reviews, the catch must come from a different step.

**Not waste:**

- **Pointer** to a file the loader does not already load. Check each pointer in a list separately; one that only repeats the loader's own entry is a **Duplicate**.
- **"Checked on <date> / at <version>"** line: it shows when the rules go stale.
- **Repeat at a gate or before an irreversible step.**
- **Rule the model seems to know.** Naming a rule when asked does not show the model follows it unprompted. Closed-book runs (the task done without the file) cover only the models and tasks tried, so set `confidence: hypothesized` and send the line to Deferred. Use build tasks, not questions, and run them on one mid-tier model (such as Sonnet), not the top one: a line that is safe to drop there is probably safe on stronger models.

**Code examples: reduce, do not keep whole.** An example usually restates rules the file already has and adds one or two facts of its own. Those facts are a reason to keep the facts, not the block. For every code example:

1. List each choice it shows: annotation, argument, type, limit, order, structure.
2. Mark each choice:
   - **stated**: a rule in the file already says it, with the same scope and values.
   - **own**: only the example shows it, and a different choice would still build and run but behave worse. A guard or limit that only the example has is **own**, even when its number is a sample value.
   - **filler**: everything else. This covers names, wiring, sample values the file does not present as a default or limit, and exact spelling (method, overload, argument form) where a wrong guess fails to compile. A retired API that still compiles is not filler.
3. Write **every** **own** choice as a rule line next to the related rules: the behavior wanted and when it applies. Add what goes wrong without it when the file (comments in the example count) or a run shows that. When nothing shows it, write the line without a reason; a missing reason never drops the choice.
4. Delete the block, then fix every line that pointed at it or described it ("as above", "see the example", "snippets compiled").
5. Check: each **own** choice in the marked list has a line in the edited file. Any without one → restore it before reporting the cut.

An **own** choice the model would probably make anyway still gets its line; dropping it needs a proof from the table. If several parts only work in one arrangement and one line cannot say it, keep only the code lines that show the arrangement. Keep a block whole when it is copied as is (output template, config file, command) or is a directory tree or diagram. When a rule and an example say the same thing, the rule is the surviving copy.

Reducing needs no trial, because every **own** choice stays in the file: evidence is the marked list, `confidence: observed`.

**Trial (only when the user asks for one; it costs far more tokens than one trim saves):** give separate agents the same build task with three versions of the file: full, examples removed, examples reduced. The task must not hint at the choices. Score each **own** choice by what the code does, not by whether it compiles. Removed matches full → the model makes that choice unprompted on that task: list its line under Deferred. Reduced is worse than full → reword the line or keep its code lines.

**Surviving copies:** Before deleting, list each **Duplicate** deletion with its surviving copy. A surviving copy must not appear as a deletion or in Deferred. After editing, find every surviving copy in the edited files; restore the deleted line if its copy is gone.

**Ranking:** Put all proven deletions and reduced examples for one artifact in one row, `confidence: observed`, `absorb: fix`. Set `impact: medium` when the net cut (bytes deleted minus rule lines added) is 5% or more of the file's bytes (count emptied headings and blank lines; do not round up); otherwise list them under Deferred with the reason `proven, under 5%`, so they are not mistaken for unproven lines.

## Assessment quality (not compliance FAIL labels)

Use these when reviewing audit-redesign judgment quality (self-check, challenge notes, or learn-from-miss). They are **not** type-rubric FAIL ids.

| Label | Meaning |
|-------|---------|
| **NONDET** | Same evidence anchor flips omit / medium / high across runs |
| **FP-CRAFT** | Taste or compliance re-litigation emitted as opportunity |
| **FN-SKIP** | Dimension not scanned, or valid medium+observed dropped for count |
