# s-tools

Project toolchain configs: **lefthook**, **mise**, and **sonar-project.properties**. Human index only — runtime policy is [SKILL.md](SKILL.md). Slash-or-parent invoke (`disable-model-invocation`); not ambient.

## Why

Agents copy hook YAML, mise pins, and Sonar scope from blog snippets or stale templates — then local pre-commit diverges from CI, lockfiles drift, or Sonar gates lie about what ships. **s-tools** centralizes authoring and validation for those three files so hooks call the same entrypoints as CI and Sonar properties match real coverage artifacts.

**Hook tiering:** pre-commit stays fast (lint + `test:unit`, **≤ 30s** wall clock); pre-push carries types, security, and **`test`** (**≤ 3m** wall clock) — not `test:coverage` XML export. Document exceptions only when the extra wait is clearly worth it. **Task SoT is per repo** (`mise` default, or `just` — see [refs/mise.md](refs/mise.md) § Task SoT mode): every hook `run:` reaches the task bodies via `just`, a hook script, or direct `mise run` — no bare `uv run` / `npm test` in `lefthook.yml`. Polyglot repos may have stack-specific mise task examples under `refs/stacks/` (maintainer docs); agents load those via [SKILL.md](SKILL.md), not this README.

## What

Owns **setup/update** (author or patch) and **validate** (read project files, diff against practices, PASS/FAIL + suggestions) for:

| Tool flag | Target artifact(s) |
|-----------|-------------------|
| `--lefthook` | `lefthook.yml` (repo root) |
| `--mise` | `mise.toml`, `mise.lock` |
| `--sonar` | `sonar-project.properties` (repo root) |

**Justfile** is not a first-class `--just` flag in v1; lefthook jobs should call `just …` (preferred); recipes either delegate to `mise run …` (`mise` mode) or hold the bodies (`just` mode, detected from the repo) per the lefthook and mise refs.

**Out of scope:** Open Sonar issue remediation (`s-ci --fix --sonar`), forge/CI pipeline YAML as a whole, commit-time hook repair routing (`s-git` refs/commit), application or test implementation (`rr-builder` lanes).

## Actions

| Action | Flags | Effect |
|--------|-------|--------|
| Setup / update | `--setup` or `--update` (aliases) | Create missing files or patch toward ref defaults; report paths written |
| Validate | `--validate` | Audit existing files against refs; per-tool PASS/FAIL + checklist misses |

`--setup` and `--validate` are **mutually exclusive** — see [refs/params.md](refs/params.md).

Shared optional flags (peer parity): `--auto` / `--manual`, `--dry-run` (plan-only, no writes).

## When

### Use when

- Adding or fixing **lefthook** pre-commit/pre-push to mirror CI quality jobs
- Pinning or aligning **mise** tools/tasks with lefthook and GitHub Actions
- Scoping **Sonar** sources, tests, exclusions, and coverage report paths for a monorepo slice
- Auditing whether existing toolchain files match team practices before a release or CI change

### Avoid when

- User wants Sonar **issues fixed** on a PR → **s-ci** `--fix --sonar`
- User only needs **local git** commit/hook fix during a finish commit → **s-git** (+ commit ref)
- User wants full workflow YAML, Dependabot, or deploy charts → **s-ci** / nested forge skills
- General implement, test, or review → **rr-builder**

## UX

### Invoke

Explicit `/s-tools` or parent skill **Read** of this SKILL — not model-ambient. Tool flags: `--lefthook`, `--mise`, `--sonar`. Action flags: `--setup` \| `--update`, `--validate`. Optional: `--auto`, `--manual`, `--dry-run`.

### Intake

Resolve **action** then **tools** (see routing in SKILL.md). When either is missing, clarify before loading refs.

### Clarify

**Action missing:** Prefer AskQuestion — Setup/update | Validate | Cancel. Text-mode: same three options; do not stall.

**Tools missing:** Prefer AskQuestion **multi-select** — Lefthook | Mise | Sonar | All. Text-mode: numbered list; accept comma-separated names (`lefthook,mise`).

**Writes under manual:** Confirm before overwriting an existing file unless **effective `auto`** and the ref marks the change as safe default (narrow additions only).

### Output

Short report: per selected tool, **PASS** or **FAIL** (validate) or **written** / **skipped** / **dry-run plan** (setup). Bullet concrete fixes — checklist item ids from the tool ref, not generic advice.

### Close

Stop after report; do not chain into **s-ci** ship or **s-git** commit unless the user asks separately.

## Constraints

- **Boundary:** Config files only — no remediation of Sonar rule violations or app code
- **Scripts:** v1 is judgment + read/write project files; no packaged CLI yet
- **Paths:** Plugin-root-relative refs only; mutate **project** paths the user owns (repo root configs)
- **SoT for commands:** `run:` in lefthook must call committed `just` / `mise run` (mise mode) / `scripts/*` also used in CI — no direct package-manager CLIs in YAML; no inline-only hook scripts as sole source
- **Eval-first:** Thicken refs from real project misses, not hypothetical stacks
- **README = human:** This file is not an agent load target; routing lives in [SKILL.md](SKILL.md). Do not add `README.md` under `refs/` for agent indexes — use named refs (e.g. `detection.md`).

## Flag contract (summary)

Full catalog: [refs/params.md](refs/params.md).

| Class | Flags |
|-------|--------|
| Tools | `--lefthook`, `--mise`, `--sonar` |
| Actions | `--setup` / `--update`, `--validate` |
| Shared | `--auto` / `--manual`, `--dry-run` |

```
s-tools/
├── SKILL.md
├── README.md
└── refs/
    ├── params.md
    ├── testing-ci.md
    ├── lefthook.md
    ├── mise.md
    ├── sonar.md
    └── stacks/
        ├── detection.md       # agent: marker → stack ref
        ├── uv-pip.md
        ├── maven.md
        ├── gradle.md
        └── …
```