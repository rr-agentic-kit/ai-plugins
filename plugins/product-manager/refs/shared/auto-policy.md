# Shared autonomy policy (`--auto` vs `--manual`)

**Audience:** `pm-discovery` and `pm-planner` (each has a Declared defaults `auto` field). `--dry-run` = plan the moves and report them; write nothing.

**Model:** `--auto` changes **ask vs resolve** only — it adds no capabilities. `--manual` is the opposite pole. Skill default `auto: true` → user `--manual` forces manual; default `auto: false` → user `--auto` forces auto.

## When effective autonomy is `auto`

1. **No approvals** — no AskQuestion for confirm/approve/keep/rollback / pick-when-one-safe-default-exists.
2. **Resolve** — use the skill’s safe-default table (in that skill’s input-resolution).
3. **Always-escalate floor** (planning floors; skills may add rows):
   - Inventing founder facts (market, customer, pricing, commitments the user never stated)
   - Freeze over open quality debt (no risk-accept)
   - Unfreeze of a frozen stem or slice
   - Kill verdict
   - Publishing or sharing planning docs outside the project (external tools, channels, links)
4. **Stop-conditions** (not prompts; cannot waive): missing required refs, incompatible flags, round / iteration caps.

## When effective autonomy is `manual`

1. **Confirm each material step** before side effects (stage advance, doc write, absorb, freeze).
2. **Loose escalate** — prefer AskQuestion over silent resolution whenever choice is non-obvious; lower bar than the always-escalate floor.
3. Same stop-conditions and always-escalate floor still apply (manual cannot skip safety floors).

## Overrides

- Explicit “ask me before X” / “don’t ask about Y” narrows or widens gates for that topic for the run.

## Adoption pointer

Each skill’s **Safe defaults (effective auto)** and **Manual ask posture** tables live in that skill’s `refs/input-resolution.md` — not duplicated here.
