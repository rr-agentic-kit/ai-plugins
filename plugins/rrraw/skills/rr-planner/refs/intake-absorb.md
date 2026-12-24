# intake-absorb (builder)

**Audience:** `rr-builder` when `payload.mode: intake`. Wrapper over shared `refs/planning/intake.md`. Prefer continue stages **1→7** in-session when unblocked.

**Does not:** Skip stages 2–6 to reach code; thin-patch Plan docs; `Read` rr-requirements `refs/*`; invent `docs/rr/` in non_rr.

## Flow

```
Read refs/planning/intake.md
  → situate (stage 1)
  → if stages 2–4 not PASS: peer-invoke skills/rr-requirements/SKILL.md
       with purpose (--intake / --change / --challenge)
       via Task sub-agent OR parent-inline Read SKILL.md + purpose
  → after 2–4 PASS: mint (stage 5) + detail (stage 6)
  → offer/continue --feature (default) or --adhoc (urgent) for stage 7
```

## Stage ownership

| Stage | Builder behavior |
|-------|------------------|
| **1 Situate** | Match class; report stage reached / first block |
| **2–4 Docs / challenge / select** | **Peer rr-requirements only** — invoke `skills/rr-requirements/SKILL.md` with purpose. Do **not** thin-absorb Plan internals or load rr-requirements refs. |
| **5–6 Mint + detail** | After 2–4 PASS — contracts in `skills/rr-builder/refs/feature.md` (adhoc wraps same) |
| **7 Code** | Continue into `skills/rr-builder/refs/feature.md` or `skills/rr-builder/refs/adhoc.md` run loop (AskQuestion: `--feature` default \| `--adhoc` if urgent) |

## Peer invoke

When Plan work is needed: **Task** `skills/rr-requirements/SKILL.md` **or** parent-inline `Read` that SKILL + purpose payload; let rr-requirements Procedure resolve its own refs. Shared law only: `refs/planning/intake.md`.

## Entry bias

Prefer one-session walk when additive and unblocked. On stage-3 judgment → peer rr-requirements/rr-discovery; resume intake / `--feature` / `--adhoc` only after return + stages complete.

**non_rr:** collapse to situate → mint → detail → code; never invent `docs/rr/`; no rr-requirements peer needed for Plan cascade.

## Next Up

AskQuestion = legal pipeline moves only (`refs/planning/intake.md`). Never “skip docs / skip challenge / code now.”

| Block | Offer |
|-------|-------|
| Docs gap / product decision / cohesion | peer `rr-requirements` `--intake` / `--change` / `--challenge` |
| Discover reopen | `rr-discovery` |
| Ready 1–6 | continue `--feature` (default) or `--adhoc` (urgent); same session OK |

## Done-when

- Situate + first blocking stage reported
- Either peer-invoked rr-requirements before code with clear Next Up, or stages 1–6 PASS and stage 7 started/offered via `skills/rr-builder/refs/feature.md` / `skills/rr-builder/refs/adhoc.md`
- No code while stages 2–6 incomplete on rr
- No builder-owned Plan patching (recording a How decision is not: `refs/planning/intake.md` § Anti-triggers)

## Non-goals

- Obligation-only cascade substitute for Plan absorb
- Thin docs absorb that bypasses rr-requirements Procedure
- Auto-coding past open challenge/impact
- Slice-validate / delivered on feature/adhoc continuation
