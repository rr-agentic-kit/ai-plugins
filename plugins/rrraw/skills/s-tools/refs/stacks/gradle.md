# Stack: Gradle (JVM)

**Markers:** `build.gradle`, `build.gradle.kts`.

## mise tools

Pin **`java`** and **`gradle`** in `[tools]` — not `./gradlew`.

```toml
[tools]
java = "25"
gradle = "9"
```

## Tasks (template)

**`[tasks]` bodies use `mise exec -- gradle`** (pinned CLI on PATH). Hooks: `just …` → `mise run <task>`.

```toml
[tasks."test:unit"]
run = "mise exec -- gradle -q --console=plain test -x integrationTest"

[tasks.test]
run = "mise exec -- gradle -q --console=plain test jacocoTestCoverageVerification -x integrationTest"

[tasks."test:coverage"]
run = "mise exec -- gradle -q --console=plain test jacocoTestReport -x integrationTest"
```

Use `integrationTest` (or separate source set) for e2e; `-x integrationTest` on fast tasks. Thresholds vs export: [testing-ci.md](../testing-ci.md).

## Hook tiers

| Tier | Command |
|------|---------|
| pre-commit | `test:unit` |
| pre-push | `test` |
| Sonar | `test:coverage` |

## Anti-patterns

- `./gradlew` in lefthook YAML or tasks
- JaCoCo XML on `test` / pre-push when a separate `test:coverage` exists
- Hook YAML calling `gradle` without mise task