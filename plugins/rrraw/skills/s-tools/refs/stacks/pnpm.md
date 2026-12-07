# Stack: pnpm (Node)

**Markers:** `pnpm-lock.yaml`.

Pin **`node`** and **`pnpm`** in mise `[tools]` (pnpm is a mise backend). Same task split as [npm.md](npm.md).

## Tasks (template)

```toml
[tools]
node = "24"
pnpm = "10"

[tasks."test:unit"]
run = "mise exec -- pnpm run test:unit --reporter=silent"

[tasks.test]
run = "mise exec -- pnpm run test --reporter=silent"

[tasks."test:coverage"]
run = "mise exec -- pnpm run test:coverage --reporter=silent"
```

Extra args: `pnpm run <script> --flag` forwards without `--` (unlike npm). Full hop rules: [mise.md](../mise.md) § Argument survival.

CI/hooks: `mise exec -- pnpm install --frozen-lockfile`.

## Anti-patterns

- Direct `pnpm test` in lefthook YAML
- Export reporters enabled on pre-commit `test:unit`