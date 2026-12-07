# Shared autonomy policy (`--auto` vs `--manual`)

**Audience:** Every rrraw skill with a Declared defaults `auto` field. Load alongside [`params.md`](params.md).

**Model:** `--auto` changes **ask vs resolve** only — it adds no capabilities. `--manual` is the opposite pole. Skill default `auto: true` → user `--manual` forces manual; default `auto: false` → user `--auto` forces auto.

## When effective autonomy is `auto`

1. **No approvals** — no AskQuestion for confirm/approve/keep/rollback / pick-when-one-safe-default-exists.
2. **Resolve** — use the skill’s safe-default table (in that skill’s params / input-resolution).
3. **Always-escalate floor** (non-exhaustive; skills may add deltas):
   - Force-push / history rewrite of pushed commits / discard uncommitted work
   - Push to default branch, merge PR/MR, ready↔draft flip
   - CI weakening (delete tests/scanners, `allow_failure`, skip/`@Disabled` without evidence)
   - Secrets in tree; production deploy/publish
   - Ambiguous forge target / unknown forge with no single default
   - Founder facts invention; freeze over open quality debt; unfreeze; kill verdict
4. **Stop-conditions** (not prompts; cannot waive): dirty-tree isolation gate, trunk guard, epoch/wall-timeout caps, missing required refs, incompatible flags.

## When effective autonomy is `manual`

1. **Confirm each material step** before side effects (stage advance, write, commit, push, absorb, ship).
2. **Loose escalate** — prefer AskQuestion over silent resolution whenever choice is non-obvious; lower bar than the always-escalate floor.
3. Same stop-conditions and always-escalate floor still apply (manual cannot skip safety floors).

## Overrides

- Explicit “ask me before X” / “don’t ask about Y” narrows or widens gates for that topic for the run.
- User-global git rules (e.g. “commit only when asked”) do **not** override a parent **`drive: auto`** ship authorization documented in **rr-builder** [ship.md](../../skills/rr-builder/refs/ship.md).

## Adoption pointer

Each skill’s **Safe defaults (effective auto)** and **Manual ask posture** tables live in that skill’s `refs/params.md` or `refs/input-resolution.md` — not duplicated here.