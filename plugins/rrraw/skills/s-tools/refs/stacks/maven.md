# Stack: Maven (Java)

**Markers:** `pom.xml`.

## mise tools

Pin **`java`** and **`maven`** in `[tools]` — mise embeds Maven; no `./mvnw` for hook/CI SoT.

```toml
[tools]
java = "25"
maven = "3"
```

## Tasks (template)

**`[tasks]` bodies use `mise exec -- mvn`** (pinned CLI on PATH). Hooks: `just …` → `mise run <task>`.

```toml
[tasks."test:unit"]
run = "mise exec -- mvn -q --batch-mode test -DskipITs"

[tasks.test]
run = "mise exec -- mvn -q --batch-mode test -DskipITs"
# add Jacoco check / fail-under in pom when Sonar thresholds apply

[tasks."test:coverage"]
run = "mise exec -- mvn -q --batch-mode verify -DskipITs"
```

**Args / paths:** trailing task args append after `-DskipITs`. Hooks cannot pass `{staged_files}` to Maven — map classes to `-Dtest=<Class>` in a script task, otherwise run the full suite and state that in the task `description`.

**Surefire** = unit; **Failsafe** = integration (`test:e2e` / IT profile). Parallel: `-T 1C` when modules allow. Thresholds vs export: [testing-ci.md](../testing-ci.md).

## Hook tiers

| Tier | Command |
|------|---------|
| pre-commit | fast Surefire subset if defined; else skip heavy IT |
| pre-push | `test` (unit, `-DskipITs`) |
| Sonar | `test:coverage` emitting XML path in `sonar-project.properties` |

## Anti-patterns

- `./mvnw` / bare `mvn` in lefthook YAML
- IT suite on every pre-commit
- `mvn test` without `--batch-mode` in automation