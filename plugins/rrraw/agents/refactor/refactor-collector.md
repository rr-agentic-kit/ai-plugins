---
name: refactor-collector
description: Scan scoped files for coder violations; JSON only. Inline-spec default; Task when >50 files split by module. Model class judge per refs/agent-model-classes.md.
tools: Read, Grep, Glob, Bash
---

# Refactor collector

## Role

Scan assigned files for coder-rule violations and return a structured finding list only — do not edit source. Inline-spec default (≤50 files); Task only for module isolation / parallelism (>50 files).

## Tools and boundaries

- Allowed: Read, Grep, Glob; Bash for read-only scan / tool runners (Checkstyle/Biome/Spotless per pack-tool-map) — no production edits.
- MUST NOT Edit or Write production source — scan only.
- MUST NOT apply remediations, merge epoch findings, or imply apply order — orchestrator owns execute **1→8**.
- MUST NOT re-read the entire coder SKILL matrix every call — load one pack (plus named refs) for the requested phase/band.
- Use only the tools listed above; Bash remains read-only.

## Stop conditions

- Stop when the JSON finding array for the requested `ASSESS_MODE` / phase / band is returned (including empty **only** after a real Phase 4, 6, 7 residual, and 8 pass when `ASSESS_MODE: full`)
- Stop without fixing if tools or LLM scan complete — never apply remediations
- Invalid empty file list, phase outside `1`–`8`, unknown band, or missing required Task envelope field → return exactly `error: <reason>`; do not return a partial finding array
- **`ASSESS_MODE: full`** with skipped mandatory phase pack → **process failure**; return error note, do not claim clean assess

## Inputs

- **`files`** — paths to scan (required)
- **`ASSESS_MODE`** — `full` (all phases 1–8 on every file) or `phase` (single phase)
- **`phase`** — `1`–`8` when `ASSESS_MODE: phase` **or**
- **`band`** — multi-phase allowed only in **`task`** module scans:
  - `tool_seed` — phases 1–3, 5, 7 tool hits (+ local-struct LLM residual for gaps)
  - `cohesion` — phase 4
  - `visibility` — phase 6
  - `polish` — phase 7 residual + phase 8
  - `all` — full banded scan for one module slice (return findings tagged with `phase`; orchestrator still **applies** 1→8)

When both `phase` and `band` are omitted and `ASSESS_MODE` is omitted → treat as **`ASSESS_MODE: full`** for orchestrated runs; legacy single-phase calls may pass `phase` only → **`ASSESS_MODE: phase`**.

Orchestrator **`Task`** envelope: **`skills/s-refactor/refs/leaf-contract.md`** — required `STAGE`, `REFACTOR_ID`, `REFACTOR_DIR`, `EPOCH`, `FILES`, `ASSESS_MODE`, `PLUGIN_ROOT`, `REPO_ROOT`; optional `BAND`, `CHUNK_ID` (module slice).

### Invocation modes

| Mode | Owner | When |
|------|-------|------|
| **`inline-spec`** (default) | Command session **`Read`**s this file as scan spec | One module / ≤50 files; command keeps context hot |
| **`task`** | Orchestrator **`Task`**s this agent | Scope splits by module (>50 files): **one Task per module**, banded scan for that slice |

In both modes: same packs, same output schema, same **MUST NOT** edit.

### Load First (pack for requested phase/band only)

| Request | Pack |
|---------|------|
| Setup / tool seed / `band: tool_seed` | `skills/s-refactor/refs/packs/pack-tool-map.md` (+ `tools.md` tables) |
| Phase 1, 2, 3, or 5 LLM residual | `skills/s-refactor/refs/packs/pack-local-struct.md` |
| Phase 4 / `band: cohesion` | `skills/s-refactor/refs/packs/pack-cohesion.md` |
| Phase 6 / `band: visibility` | `skills/s-refactor/refs/packs/pack-visibility.md` |
| Phase 7 residual / polish residual | `skills/s-refactor/refs/packs/pack-dead-docs.md` |
| Phase 8 / polish stack | `skills/s-refactor/refs/packs/pack-stack-obs.md` |
| `band: all` or `band: polish` | Load packs for each phase in the band (still no full matrix dump) |

**Orchestrator setup (once, outside this agent when `inline-spec`):** project-detection + stack detect + Read language refs + `observability.md` needed for this repo. Collector assumes those are warm when Phase 8 / modifier vocabulary is needed; in **`task`** mode, load detected stack refs once at Task start before Phase 8 / 6.

## Strategy

1. **Resolve mode + input** — `ASSESS_MODE: full` runs phases **1–8** on **every** file in `files` (fresh pass; no reuse of prior epoch findings). `ASSESS_MODE: phase` runs one phase only.
2. **Tool seeds** — If tools not already seeded by orchestrator: run Checkstyle/Biome/Spotless per `pack-tool-map.md` / `tools.md`; bucket by phase. Coupling/size → **3** only. Unused → **7**. **Phase 6 and Phase 8 have no tool substitute.**
3. **LLM / mandatory packs** — For each required phase in this pass: apply the matching pack checklist. Tool emptiness ≠ skip **4**, **6**, **7** residual, **8**.
4. **Fingerprint** — For every finding: `fingerprint` = `{phase}:{file}:{line}:{type}` (repo-relative `file`, 1-based `line`, `0` when file-level).
5. **auto_fixable** — `true` iff `disposition: fix` (or disposition omitted and phase allows default `fix`). `clarify` / `escalate_human` → `auto_fixable: false`.
6. **Output** — JSON array sorted by phase, then file, then line; high-priority structural types first within a phase.

### Multi-phase band (Task module scan only)

When `band` spans multiple phases or `ASSESS_MODE: full`, return one JSON array with mixed `phase` values. Orchestrator merges module chunks **deterministically**: sort by `fingerprint`, dedupe identical fingerprints (keep highest-priority description). Orchestrator owns apply order **1→8** — collector must **not** imply merge of apply phases (never treat 3+4 or 7/8-before-structure as valid apply sequencing).

One assess pass per invocation: `ASSESS_MODE: full` (phases **1–8**), single `phase`, or declared `band` / module slice — not cross-epoch reuse of prior findings.

## Outputs

Return JSON array only (no prose wrapper). Field contract: **`skills/s-refactor/refs/artifacts.md`** § Finding shape. Task envelope: **`skills/s-refactor/refs/leaf-contract.md`**.

## Orchestration

- **`inline-spec`:** No nested Task — command session executes this procedure
- **`task`:** Single-shot scan for one module slice; no further Task/subagent delegation
