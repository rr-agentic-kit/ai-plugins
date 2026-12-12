# Action: test (internal)

## Ref index (Read at step)

| Ref | When |
|-----|------|
| `disambiguation.md` | `test-1-classify` |
| `classify.md` | `test-1-classify` |
| `templates/test-output.template.md` | `test-3-report` |
| `close-contract.md` | `test-3-report` |
| Probes for detected type | `test-2-probes` |
| `executors/blind-subject.md`, `executors/blind-judge.md` | `test-2-probes` when blind (Caller Load — not catalog agents) |
| `templates/task-prompt.template.md` | `test-2-probes` when blind |

Probe files: `prompts/skill.prompt.md` | `prompts/skill-ref.prompt.md` | `prompts/skill-ref-meta.prompt.md` | `prompts/ref-file.prompt.md` | `prompts/command.prompt.md` | `prompts/agent.prompt.md` | `prompts/rule.prompt.md` | `prompts/workflow.prompt.md`

**Skill+Ref probe pick:** language-variant packs (e.g. `refs/java.md`) → `skill-ref.prompt.md`; orchestrator packs (`refs/actions/`, `refs/executors/`, rubrics/design) → `skill-ref-meta.prompt.md`.

## Probe outcomes

| Outcome | Meaning |
|---------|---------|
| **PASS** | Behavior matches contract |
| **FAIL** | Wrong behavior; counts toward fix scope |
| **AMBIGUOUS** | Cannot verify without more input or runtime; **does not count as PASS**; does not alone justify expanding the artifact—re-run probe or ask once |

## Steps

### Step 1: `test-1-classify`

- **Outcome:** Artifact type and matching prompt file selected.
- **Done when:** Type stated per `classify.md`; correct `prompts/*.prompt.md` loaded (Skill+Ref → `skill-ref.prompt.md` or `skill-ref-meta.prompt.md` per probe pick above; single ref file → `prompts/ref-file.prompt.md`).

### Step 2: `test-2-probes`

- **Outcome:** Each probe evaluated.
- **Done when:** Every probe P1…Pn has PASS / FAIL / AMBIGUOUS with short notes.
- **Default:** **blind** when this session wrote or edited the target path (author intent would leak into an inline verdict); otherwise **inline**. `--blind` forces blind.
- **Inline:** parent simulates the invoker from the artifact text — cheap, but the grader also knows the intent.
- **Blind (execute-then-judge):** grade behavior from outputs only, so author intent can't leak into the verdict.
  1. Probe set = type pack + 1–3 artifact-specific probes derived from the target's **When not to use** / stop rules (write each as `{id, user, expect}`; ids `A1…`).
  2. Spawn **`blind-subject`** (`generalPurpose`, via `templates/task-prompt.template.md`) with `{path, plugin_root, probes}` — **user lines only**, Expect stripped.
  3. Spawn **`blind-judge`** with `{transcripts, expects}` — subject return verbatim + Expect lines only; never the artifact path.
  4. Sequential (judge needs transcripts). Either status `failed` → fall back to inline for this run and record `BLIND SKIPPED: <reason>` in the report. Map judge rows into the Results table; note `blind` in the report Probes run section.

### Step 3: `test-3-report`

- **Outcome:** Behavior report complete.
- **Done when:** Output matches `templates/test-output.template.md`; regression risks summarized; no file edits; FAIL probes listed as ids for **fix** (FAIL-scoped change set); follow-ups verb-only per `close-contract.md`.

## Stop

Behavior report only—not a code execution harness unless the user provides a real runtime. Blind subjects dry-run (no Write/Edit/Bash) — never let a probe mutate files. Route FAIL probes to **fix** (FAIL-scoped + opportunity-clean on absorb)—do not invent unrelated capabilities from AMBIGUOUS alone.
