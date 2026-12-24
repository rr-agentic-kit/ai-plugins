# Stack: npm (Node)

**Markers:** `package-lock.json`, `npm` scripts, Vitest or Jest.

## mise tools

```toml
[tools]
node = "24"   # LTS line; lock resolves exact
# bun = "1.3"  # when the repo uses Bun instead of npm — same task pattern with mise exec -- bun
```

## Tasks (template)

**`[tasks]` bodies use `mise exec -- npm`** (pinned Node on PATH). Hooks: `just …` → `mise run <task>`.

```toml
[tasks."test:unit"]
run = "mise exec -- npm run test:unit --silent"

[tasks.test]
run = "mise exec -- npm run test --silent"

[tasks."test:coverage"]
run = "mise exec -- npm run test:coverage --silent"
```

**Extra args:** `npm run <script>` needs `--` before forwarded flags (`mise exec -- npm run test -- --changed`); without it npm consumes them. pnpm and bun forward without `--`. Hook `{staged_files}` → test selection is optional; default is full suite.

**package.json** scripts should call Vitest/Jest with `CI=true`. Thresholds in `vitest.config` `coverage.thresholds` for `test`; `coverage.reporter` including `lcov`/`json` only on `test:coverage`. Install in CI: `mise exec -- npm ci`.

## Hook tier placement

| Tier | Command |
|------|---------|
| pre-commit | `test:unit` (no coverage reporters) |
| pre-push | `test` (thresholds) |
| Sonar | `test:coverage` → `lcov.info` path in `sonar-project.properties` |

## Anti-patterns

- `run: npm test` in lefthook YAML
- System Node / nvm without `[tools].node` + lock
- Same script body for `test` and `test:coverage` when Sonar needs lcov