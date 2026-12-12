---
name: s-tools
description: Author or validate lefthook, mise, and sonar-project.properties so local hooks and Sonar scope match CI practices.
disable-model-invocation: true
---

# s-tools

**Human overview:** [README.md](README.md)

## Purpose

Steer **setup/update** and **validate** for repository toolchain configs: `lefthook.yml`, `mise.toml` / `mise.lock`, and `sonar-project.properties`. Load tool refs for practices and checklists; emit a short per-tool report.

**Boundary:** No Sonar issue remediation → **s-ci** `--fix --sonar`. No commit/hook repair during git finish → **s-git** (+ commit ref). No app/test implement → **rr-builder**.

## When to use

- User invokes `/s-tools` or a parent skill **Read**s this file
- Align or audit lefthook vs CI quality jobs
- Pin or document mise tools/tasks shared with hooks and CI
- Scope Sonar sources, tests, exclusions, and coverage paths

## When not to use

| Need | Use instead |
|------|-------------|
| Fix open Sonar issues on a branch / PR | **s-ci** `--fix --sonar` |
| Local commit, push, pre-commit hook fix | **s-git** |
| Author `.github/workflows/*` end-to-end | **s-ci** / project maintainer docs |
| Write product code or tests | **rr-builder** lanes |

## Procedure

TodoWrite `merge: false` with ids `resolve`, `select-tools`, `load-ref`, `execute`, `report` when more than one tool is selected; omit for a single-tool validate skimming one ref.

**Delivery channels:** Prefer AskQuestion for missing action and missing tools. Text-mode: same options as [README.md](README.md) §Clarify; do not stall.

**Missing-ref fallback:** Required ref missing or unreadable → **stop:** `missing ref: <path>`.

### 1. resolve

Parse flags per [refs/params.md](refs/params.md).

1. **Action:** If neither `--setup` / `--update` nor `--validate` → AskQuestion: Setup/update | Validate | Cancel. Cancel → stop.
2. If both setup and validate flags → **stop:** `CONFLICTING_FLAGS`.
3. **Shared poles:** Apply `--auto` / `--manual`, `--dry-run` to **effective** envelope.

Done: `effective.action`, `effective.auto`, `effective.dry_run`.

### 2. select-tools

If no `--lefthook`, `--mise`, or `--sonar` → AskQuestion **multi-select**: Lefthook | Mise | Sonar | All.

Done: `effective.tools` non-empty list.

### 3. load-ref

Read only rows selected in step 2:

| Tool flag | Read |
|-----------|------|
| `--lefthook` | [refs/lefthook.md](refs/lefthook.md) |
| `--mise` | [refs/mise.md](refs/mise.md) |
| `--sonar` | [refs/sonar.md](refs/sonar.md) |

If any of lefthook, mise, or sonar is selected, also Read [refs/testing-ci.md](refs/testing-ci.md).

**Stack detection:** Read [refs/stacks/detection.md](refs/stacks/detection.md) marker table; for each matching stack at the **project** root, Read the linked ref under `refs/stacks/` (0–N). Note in the report: `stack: <name>` when guidance applied.

Done: all selected refs (plus testing-ci, `detection.md`, and matching stack refs) Read.

### 4. execute

For each tool in `effective.tools`, in order lefthook → mise → sonar:

| Action | Behavior |
|--------|----------|
| `validate` | Read target file(s) at repo root; run **Validate checklist** in the loaded ref; collect PASS/FAIL per checklist id with one-line evidence |
| `setup` | If **effective `dry_run`**: describe patches only. Else: create missing files from ref **Annotated example** or surgical edits per ref **Setup defaults**; confirm before full replace unless **effective `auto`** |

Honor **effective `auto`**: confirm before destructive overwrite per [refs/params.md](refs/params.md) §Manual ask posture.

### 5. report

Emit compact markdown:

- Header: action + tools + `dry_run` if set
- Per tool: **PASS** / **FAIL** (validate) or **written** / **planned** / **skipped** (setup)
- Bullets: failed checklist ids or concrete next steps (e.g. `lefthook install`)

**Done when:** report delivered; user declined confirm → stop with reason.

| Stop | When |
|------|------|
| User declined | Overwrite confirm under manual |
| `CONFLICTING_FLAGS` | Setup + validate together |
| `missing ref` | Ref path unreadable |
| Cancel | User chose Cancel on action question |

## Invariants

- **`README.md` is human-only** (this skill’s root README explains the skill to people). **Do not** use `README` filenames under `refs/` for agent routing — use `SKILL.md`, `refs/*.md`, and `refs/stacks/detection.md` (+ stack refs).
- Plugin paths in this skill are relative to the **rrraw** plugin root; config mutations target the **user repository** root.
- v1: no packaged scripts — do not invent a CLI under `skills/s-tools/scripts/`.
- Lefthook `run:` must remain aligned with committed `just` / `mise run` (mise mode) / CI — see lefthook ref. Task SoT (`mise` or `just`) is a per-repo choice; detect it per [refs/mise.md](refs/mise.md) § Task SoT mode and never impose one.

## Orchestration

Multi-tool runs: TodoWrite ids above; one `in_progress` at a time. Enumerable forks: Prefer AskQuestion. Task agents: N/A.