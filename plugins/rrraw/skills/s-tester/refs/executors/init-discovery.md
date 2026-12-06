# init-discovery

Function-style executor for `--init`. No routing logic.

## Input

`PhaseInput` with `phase: "init-discovery"` and normalized `payload.action === "init"`.

## Execution

1. Run `python3 skills/s-tester/scripts/discover_stack.py --root <REPO>` — parse stdout `stack` / `conventions` / `coverage_tooling` / `evidence` (do not invent multi-step build-file walks). Supplement with [init-mode.md](../init-mode.md) checklist only for gaps the helper did not cover.
2. Infer philosophy from repo evidence + helper output (judgment stays here).
3. Emit questions per question protocol; recommendations per suggestion protocol.
4. Merge helper `coverage_tooling` with [coverage-exclusions.md](../coverage-exclusions.md) patterns for existing exclusion config.
5. Build `claude_md_patch` per [claude-md-schema.md](../claude-md-schema.md) including Coverage exclusions field.

## Output

Return `PhaseOutput` JSON only. `data` contract: [contracts.md](../contracts.md) § init-discovery.

| `status` | When |
|----------|------|
| `ok` | Checklist complete, no blocking questions, patch ready |
| `partial` | Blocking questions remain |
| `failed` | Cannot read repo or unrecoverable error |

## Constraints

- Do not invoke other phase agents.
- Do not write `CLAUDE.md` directly; return patch for orchestrator.
