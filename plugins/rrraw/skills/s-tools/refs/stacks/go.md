# Stack: Go

**Markers:** `go.mod`.

## mise tools

Pin the language toolchain in `[tools]` — not a system Go install, `asdf`, or ad-hoc `GOROOT`.

```toml
[tools]
go = "1.25"  # pin minor/major; lock resolves exact
```

## Tasks (template)

**`[tasks]` bodies use `mise exec -- go`** (pinned toolchain on PATH). Hooks: `just …` → `mise run <task>`.

```toml
[tasks."test:unit"]
run = "mise exec -- go test ./... -count=1 -short"

[tasks.test]
run = "mise exec -- go test ./... -count=1 -parallel 8"

[tasks."test:coverage"]
run = "mise exec -- go test ./... -count=1 -coverprofile=coverage.out && mise exec -- go tool cover -func=coverage.out"
```

**Compound task caveat:** with `&&`, caller args land on `go tool cover`, not `go test`. Use script form when args must reach the test run:

```toml
[tasks."test:coverage"]
run = '''
#!/usr/bin/env bash
set -euo pipefail
mise exec -- go test ./... -count=1 -coverprofile=coverage.out "$@"
mise exec -- go tool cover -func=coverage.out
'''
```

Add `-race` on pre-push or CI-only (slower) — document in CONTRIBUTING.

## Hook tiers

| Tier | Command |
|------|---------|
| pre-commit | `test:unit` |
| pre-push | `test` |
| Sonar | `test:coverage` when Go is in Sonar scope |

## Anti-patterns

- Bare `go test` in lefthook YAML (bypasses mise)
- System / Homebrew Go without `[tools].go` + lock
- `go test` without `-count=1` in CI (cache masking flakes)
- Race detector on every pre-commit