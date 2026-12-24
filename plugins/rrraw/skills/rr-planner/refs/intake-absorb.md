# intake-absorb (planner)

**Audience:** `rr-planner` when `payload.action: intake`. Wrapper over shared `refs/planning/intake.md`. Prefer continue stages **1→6** in-session when unblocked: from an idea to one planned task.

**Does not:** Skip stages 2–6 to reach code; thin-patch Plan docs; `Read` rr-requirements `refs/*`; invent `docs/rr/` in non_rr. Write code: that is stage 7, **rr-builder**.

## Flow

```
Read refs/planning/intake.md
  → situate (stage 1)
  → if stages 2–4 not PASS: peer-invoke skills/rr-requirements/SKILL.md
       with purpose (--intake / --change / --challenge)
       via Task sub-agent OR parent-inline Read SKILL.md + purpose
  → after 2–4 PASS: mint (stage 5) + detail (stage 6)
  → stop; Next Up rr-builder --feature (default) or --adhoc (urgent) for stage 7
```

## Stage ownership

| Stage | Planner behavior |
|-------|------------------|
| **1 Situate** | Match class; report stage reached / first block |
| **2–4 Docs / challenge / select** | **Peer rr-requirements only** — invoke `skills/rr-requirements/SKILL.md` with purpose. Do **not** thin-absorb Plan internals or load rr-requirements refs. |
| **5–6 Mint + detail** | After 2–4 PASS — [mint.md](mint.md) from its step 2. A stub that rr-requirements wrote in stage 4 keeps its id |
| **7 Code** | Not here. Offer **rr-builder** |

## Peer invoke

When Plan work is needed: **Task** `skills/rr-requirements/SKILL.md` **or** parent-inline `Read` that SKILL + purpose payload; let rr-requirements Procedure resolve its own refs. Shared law only: `refs/planning/intake.md`.

- Its interview asks the user, and a `Task` cannot. Read it in this session when a question is likely.
- When it returns, go on with the next stage here. Its own Next Up does not end this run.

## Entry bias

Prefer one-session walk when additive and unblocked. On stage-3 judgment → peer rr-requirements/rr-discovery; resume only after return + stages complete.

**non_rr:** collapse to situate → mint → detail; never invent `docs/rr/`; no rr-requirements peer needed for Plan cascade.

## Next Up

AskQuestion = legal pipeline moves only (`refs/planning/intake.md`). Never “skip docs / skip challenge / code now.”

| Block | Offer |
|-------|-------|
| Docs gap / product decision / cohesion | peer `rr-requirements` `--intake` / `--change` / `--challenge` |
| Discover reopen | `rr-discovery` |
| The idea stays in the docs or goes into the next slice | Nothing to mint. A slice is being built → `rr-planner --prepare` once. Else when its slice is frozen: `rr-planner` |
| More than one task | `rr-planner --prepare` |
| Ready 1–6 | `rr-builder --feature --task {id}` (default) or `--adhoc --task {id}` (urgent) |

## Done-when

- Situate + first blocking stage reported
- Either stopped at a blocking stage with clear Next Up, or stages 1–6 PASS and the task handed over per [mint.md](mint.md) § Return
- No code: application source is unchanged
- No planner-owned Plan patching (recording a How decision is not: `refs/planning/intake.md` § Anti-triggers)

## Non-goals

- Obligation-only cascade substitute for Plan absorb
- Thin docs absorb that bypasses rr-requirements Procedure
- Auto-coding past open challenge/impact
