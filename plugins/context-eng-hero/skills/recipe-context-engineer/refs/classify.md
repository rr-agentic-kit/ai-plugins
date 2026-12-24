# Classify (artifact types)

Detection hints and routing for the types in SKILL **Artifact types**. Load at orchestration step 2 and action classify steps.

## Detection hints

| Signal | Type |
|--------|------|
| `skills/<name>/SKILL.md` only | Skill |
| `skills/<name>/SKILL.md` + `refs/` or `references/` | Skill+Ref |
| `skills/<name>/refs/<topic>.md` (no SKILL edit) | Ref file |
| `skills/<name>/refs/executors/<role>.md` | Inline executor |
| `commands/<name>.md` | Command |
| `agents/<name>.md` or `agents/<group>/<name>.md` | Agent |
| `.cursor/rules/*.mdc` or `rules/` | Rule |
| `*workflow*.md` with Steps + Delegation | Workflow |

Never name a ref file `skill.md` (any casing): on case-insensitive filesystems Claude Code treats it as a nested skill entry point and install fails without YAML frontmatter.

Templates: `templates/skill.template.md` (Skill or Skill+Ref), `templates/ref-file.template.md`, `templates/executor.template.md` (inline executor), `templates/task-prompt.template.md` (orchestrator parent spawning Tasks), plus other type-specific templates in `templates/`.

## Routing (fix vs redesign)

**FAIL-scoped hint:** Prefer **test** or **audit** FAIL lists (and ranked Absorb `fix` ids) as the **change-set bound** before inventing unrelated capabilities—not a license for thin authoring.

| Signal | Action |
|--------|--------|
| Audit verdict FAIL | **fix** + audit report |
| Test probe FAIL, same contract | **fix** + test report |
| User: `--improve` / `--optimize` / improve this `<path>` (`--optimize` ≡ `--improve`) | **improve** (declared path required) |
| User: what can be removed / wastes tokens in `<path>` | **audit-redesign** (report only) or **improve** (remove); proofs in `improvement-patterns.md` **Token waste** |
| Live run miss (patch or friction) on existing skill | **learn** → then **fix** or **redesign** from handover |
| Learn handover (approved topics preserve outcome) | **fix** + user-project `LEARN-HANDOVER.*` → **plugin source** |
| Learn handover (any topic changes outcome/audience/capabilities) | **redesign** + user-project `LEARN-HANDOVER.*` → **plugin source** |
| Test FAIL / user story = wrong capability or outcome | **redesign** |
| User: add step, remove gate, change audience | **redesign** |
| User: wording, typo, violates own stop rule | **fix** |
| Extract → production with resolved open questions | **redesign** (first ship) or **fix** (polish only) |
| Ranked audit-redesign `absorb: fix` only | **fix** + opportunity ids |
| Ranked audit-redesign `absorb: redesign` | **redesign** + opportunity ids |

When ambiguous → **fix-vs-redesign** gate (`gate-prompts.md`).

## README routing (skill folders)

Bidirectional contract per `readme-spec.md`. Pick action from **write target**, not from "update the skill pack" alone.

| Write target | Existing sibling | Action |
|--------------|------------------|--------|
| `skills/<name>/README.md` | `SKILL.md` (+ refs) | **extract** (definition → spec) |
| `skills/<name>/SKILL.md` | README as spec (or user supplies draft spec) | **create** / **design** (spec → definition) |
| Both README and `SKILL.md` in one turn | — | One **AskQuestion**: which file is the write target this turn? |
| New skill folder (no files yet) | — | **create** — draft README spec first, then `SKILL.md` per `readme-spec.md` draft order |

**Extract** output path is `skills/<name>/README.md` when user asks to "write the README", "human spec", or "extract README from skill."

**Create/design** when README exists: derive `SKILL.md` from README—do not invent a parallel spec.

Detection: `skills/<name>/README.md` → artifact type **skill-readme** for static audit (`detect.py`).
