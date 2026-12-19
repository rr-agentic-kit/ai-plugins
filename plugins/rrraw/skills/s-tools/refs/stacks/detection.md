# Stack detection

Load **0–N** stack refs after tool refs when setup/validate runs, based on repo markers at the **project root**. Report: `detected stack: <name> — applied refs/stacks/<file>.md`.

| Markers | Stack ref | Quiet / CI notes |
|---------|-----------|------------------|
| `uv.lock` or `pyproject.toml` + `uv` in mise/CI | [uv-pip.md](uv-pip.md) | `[tools] uv`; `mise exec -- uv run …` |
| `package-lock.json`, npm scripts with vitest/jest | [npm.md](npm.md) | `[tools] node`; `mise exec -- npm …`; `CI=true` |
| `pnpm-lock.yaml` | [pnpm.md](pnpm.md) | `[tools] node` + `pnpm`; `mise exec -- pnpm …` |
| `bun.lock` / `bun.lockb` | [npm.md](npm.md) (Bun) | `[tools] bun`; `mise exec -- bun run …` |
| `pom.xml` | [maven.md](maven.md) | `[tools] java` + `maven`; `mise exec -- mvn` |
| `build.gradle` / `build.gradle.kts` | [gradle.md](gradle.md) | `[tools] java` + `gradle`; `mise exec -- gradle` |
| `Cargo.toml` | [cargo.md](cargo.md) | `[tools] rust`; `mise exec -- cargo …` |
| `go.mod` | [go.md](go.md) | `[tools] go`; `mise exec -- go test …` |

## Mise task mapping pattern (all stacks)

1. Pin stack CLI in `mise.toml` `[tools]`.
2. Define `test:unit`, `test`, `test:coverage` (and `test:e2e` if needed) per **loaded stack ref** above.
3. Expose `just` recipes that only call `mise run <task>`.
4. lefthook `run:` → `just …` (or `scripts/hooks/*` → mise).

When multiple markers match (e.g. polyglot monorepo), load each relevant ref and note per-slice tasks in the report.
**Task SoT note:** stack refs show `[tasks]` templates (`mise` mode). In `just` mode, emit the same bodies as justfile recipes (hyphenated names, `mise exec -- <cli>`) — see [../mise.md](../mise.md) § Task SoT mode.
