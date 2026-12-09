---
name: pm-discovery
description: /pm-discovery — freeze ES→MRD→BRD to business-case; bootstrap, resume, challenge, or brownfield extraction via --from-product / --import.
disable-model-invocation: true
---

# pm-discovery

**Human overview:** [README.md](README.md)

## Purpose

Prove a product (venture or internal) exists before naming Plan capabilities. Owns discovery Q&A, cascade through BRD, brownfield extraction drafts (`--from-product` product evidence, `--import <path>` engineering handoff), and the frozen `business-case.yaml` handoff. Compose and challenge run as non-interactive `Task` agents under `agents/planning/*`. Cascade prose persists only after [compose-prose.md](refs/compose-prose.md) → `humanizer:humanizer`.

## When to use

- Bootstrap or repair the docs framework (`--setup`) — does not start discover
- Discover a product or bet (`--discover` / `--all`, or `--executive-summary` / `--mrd` / `--brd`)
- Brownfield: extract Discover stems from product evidence the user supplies (`--from-product`) — research + compose → extraction draft (`maturity: code-extraction`); not interview-driven
- Brownfield: import an engineer's existing discovery/plan docs read-only (`--import <path>`) → extraction drafts for PM confirm
- Change a frozen discovery track (`--change` with `--section` + `--target` on ES/MRD/BRD)
- Resume a paused discovery session (`--resume`) — promote extraction drafts (`code-extraction`) → `draft` when continue-shaping
- Challenge **existing** ES/MRD/BRD docs (`--challenge` + [challenge-method.md](refs/challenge-method.md))

## When not to use

- PRD compose, RICE/stories, research reports, feature backlog → `pm-planner`
- Implementation, code review, tickets, launch calendars, reading source code/config/git history (engineering's extraction — bring it in via `--import`)
- Feasibility / how-to-build questions — park as Engineering handoff (out of PM scope) in `docs/pm/eng-handoff.md`
- Jumping to features before freeze — park via [note-sessions.md](refs/note-sessions.md)

## Procedure

TodoWrite `merge: false` before step 1 with stable ids `resolve`, `posture`, `ideation`, `premise`, `level-<n>` (one per `payload.cascade_levels` entry), `sweep`, `compose`, `humanize`, `stage-exit`, `verdict`, `freeze-handoff`, `write`. When `action` is `from-product`: use `resolve`, `posture`, `from-product`, `level-<n>`, `sweep`, `compose`, `humanize`, `write` — **omit** `ideation` and **omit** `freeze-handoff` while any stem is `maturity: code-extraction`. When `action` is `import`: use `resolve`, `posture`, `import`, `write` — same omissions. Mark `completed` before advancing. Re-add `sweep`, `compose`, `humanize`, `stage-exit`, and `verdict` with `merge: true` when entering the next level. Omit discovery level todos when `action` is `challenge`. When `action` is `setup`: only `resolve`, `setup`. When `action` is `status`: only `resolve`.

Phrases: `refs/planning/progress.md` on every invocation.

1. **resolve** — Load [input-resolution.md](refs/input-resolution.md). Accept legacy `--exec-summary` → `executive-summary`. No `--prd` / `--research` as primary. Status-first: read `docs/pm/pm-status.yaml` then `docs/pm/{track}/discovery/status.yaml` + **session-state via** `sh scripts/session_state.sh view --path {output_dir}/session-state.json` (never full-file `Read`). If cascade docs exist, rewrite via `sh scripts/validate_planning.sh --rewrite <dir>` from **this skill’s plugin root**. Sync agent config via `refs/planning/agent-config.md`. Done: payload emitted; resume/status-first tool output includes a session-state projection. Stop: that ref's deterministic errors.

| `payload.action` | Next | Todos after `resolve` |
|------------------|------|------------------------|
| `setup` | step 2 (completes `write`). Stop. | `setup` |
| `discover`, `executive-summary`…`brd`, `change` | step 3 → step 5 → step 6 | posture through write |
| `from-product` | step 3a → step 6 (no freeze-handoff) | posture, from-product, levels, compose, humanize, write |
| `import` | step 3b → step 6 (no freeze-handoff) | posture, import, write |
| `challenge` | step 4 (completes `write`) | `write` only |
| `status` | Status report ([input-resolution.md](refs/input-resolution.md) § Status report) — no compose, no challenge. Stop. | none |

If `payload.chain` includes `challenge`, run step 4 after last freeze and before step 6.

2. **setup** — Load `refs/planning/setup.md`. Run `sh scripts/validate_planning.sh --setup --repo-root <PROJECT_ROOT>` from **this skill’s plugin root** (same package as `SKILL.md` / `scripts/` — not an older cache version). Completes `write`. Do not start discover. Default `output_dir` = `docs/pm/{track}/discovery/`.

3. **discover** — Load [project-posture.md](refs/project-posture.md) (includes `domain_context`). Done: that ref's persist condition.
   - **Ideation gate** — If problem space without concrete idea → load [ideation.md](refs/ideation.md) before L1 compose; else skip. Persist OST/assumptions/pretotype when produced (humanize session artifacts via [compose-prose.md](refs/compose-prose.md)). **Skip entirely when `action` is `from-product` or `import`.**
   - For each level in `payload.cascade_levels`, execute [cascade.md](refs/cascade.md). Before marking any level todo `completed`, run [goal-anchor.md](refs/goal-anchor.md) **Standing self-challenge** (auto-reflection — `refs/planning/challenge-layers.md`). Mark `level-<n>` on entry, `sweep` after re-decision sweep, `premise` after ES premise test (skip on later levels), `compose` after compose `Task`, `humanize` after [compose-prose.md](refs/compose-prose.md), `stage-exit` after Gate 6, `verdict` after Gate 7.
   - After compose draft: **mandatory** [compose-prose.md](refs/compose-prose.md) before treating persist complete.
   - On-demand: [interview-method.md](refs/interview-method.md), [strategy-lenses.md](refs/strategy-lenses.md), [gtm-framing.md](refs/gtm-framing.md).
   - Done: last listed level frozen. After BRD freeze → step 5. **Not for `from-product` / `import`** — see 3a / 3b.

3a. **from-product** — Load [from-product.md](refs/from-product.md) after posture. Research **product evidence only** (README, user docs, UI copy, release notes, support themes, user-supplied exports — `--input` paths or `PROJECT_ROOT` docs); never source code, config, manifests, or git history. Persist `from_product_evidence`; compose stems as extraction drafts (`maturity: code-extraction`); ask **contradictions only**; stop without freeze. On later `--resume` / continue-shaping that edits toward normal Discover: promote maturity → `draft`, then enter step 3 discover chain (gates/freeze as interview-sourced).

3b. **import** — Load [import-rrraw.md](refs/import-rrraw.md) after posture. Read-only on `--import <path>`; strip engineering content; land stems + items in `docs/pm/{track}/` as extraction drafts (`maturity: code-extraction`, revs unfrozen); ask **contradictions only**; stop without freeze. Promotion is the same as 3a.

4. **challenge** — Load `refs/planning/contracts.md`, [challenge-method.md](refs/challenge-method.md), [blind-spots.md](refs/blind-spots.md), `refs/planning/decision-ledger.md`, `refs/planning/challenge-layers.md`. `Task` challenge agent for **exactly one** ES/MRD/BRD stem; **inject** `challenge-method.md` path into the Task prompt. Default depth = **standard**; `deep` only when explicit. Before the `Task`, run `sh scripts/validate_planning.sh --sync-status <output_dir>` (pre-challenge sync). Persist `{stem}.challenge.report.md` (humanize prose body). Stamp `docs/pm/{track}/discovery/status.yaml` challenge per `refs/planning/baselines.md`. Drain findings with the cheaper-first ladder in `refs/planning/challenge-layers.md` — record search before any founder question; a stated answer is final. Completes `write`.

5. **freeze-handoff** (after BRD Gates 1–7) — Load [business-case-handoff.md](refs/business-case-handoff.md). **Refuse** while any stem is `maturity: code-extraction`. Mint freeze, write `business-case.yaml`, stamp detail + summary (`discovery_complete`, `phase`, `summary` line), require conditional artifacts if techniques ran. Fail freeze on missing required fields or decorative metrics. **Auto-suggest** Plan Next Up only after standard challenge clear or risk-accept (`refs/planning/challenge-layers.md`, `refs/planning/progress.md`).

6. **write** — Apply `refs/planning/success-criteria.md`, pre-save ([proactivity.md](refs/proactivity.md)), persist `session-state.json` **via** `scripts/session_state.sh` mutators + phase `status.yaml` + refresh `pm-status.yaml` per `refs/planning/output-formats.md`. Next Up habits: `refs/planning/progress.md`. Done: session-state + statuses written (no full-file checkpoint `Read`).

## Shared refs (load on demand)

| Ref | When |
|-----|------|
| [input-resolution.md](refs/input-resolution.md) | Every invocation |
| `refs/planning/progress.md` | Every invocation |
| `refs/planning/challenge-layers.md` | Challenge / freeze-suggest / auto-reflection |
| `refs/planning/setup.md` | `action: setup`; resolve rewrite/sync |
| `refs/planning/baselines.md` | **Version law** — resolve; freeze; challenge stamp; open-next |
| [cascade.md](refs/cascade.md) | Discover-path actions |
| [project-posture.md](refs/project-posture.md) | Discover / from-product / import start |
| [from-product.md](refs/from-product.md) | `action: from-product` |
| [import-rrraw.md](refs/import-rrraw.md) | `action: import` |
| [ideation.md](refs/ideation.md) | Ideation gate / assumptions / pretotype (not from-product / import) |
| [compose-prose.md](refs/compose-prose.md) | Every cascade `.md` persist |
| `refs/planning/project-lexicon.md` | After compose-prose / from-product research persist |
| [business-case-handoff.md](refs/business-case-handoff.md) | BRD freeze → Plan handoff |
| `refs/doc-standards/<level>.md` | Composing that level |
| [goal-anchor.md](refs/goal-anchor.md) / [expert-panel.md](refs/expert-panel.md) | Discovery pass / Gate 7; auto-reflection |
| [note-sessions.md](refs/note-sessions.md) | After every Q&A; level entry |
| [challenge-method.md](refs/challenge-method.md) | `--challenge` / `--challenge deep` |
| `refs/planning/contracts.md` | Before any subagent `Task` |
| `scripts/session_state.README.md` | resolve / resume / write session-state (run CLI; do not load `.py`) |

Shared planning package: plugin `refs/planning/` (link there directly — no skill stubs). Versioning SoT is `refs/planning/baselines.md` only — do not copy into this skill tree.

## Agent delegation

Set `model` per `refs/agent-model-classes.md` at plugin root when spawning `Task`.

| Agent | Path | Model class | Contract |
|-------|------|-------------|----------|
| compose | `agents/planning/compose.md` | `author` | `refs/planning/contracts.md` § compose — allowlist `executive-summary`\|`mrd`\|`brd` |
| challenge | `agents/planning/challenge.md` | `judge` | `refs/planning/contracts.md` § challenge + [challenge-method.md](refs/challenge-method.md) |

Compose does **not** own humanize — skill runs [compose-prose.md](refs/compose-prose.md) after draft receipt.
