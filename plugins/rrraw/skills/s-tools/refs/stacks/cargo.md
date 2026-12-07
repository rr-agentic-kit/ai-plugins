# Stack: Cargo (Rust)

**Markers:** `Cargo.toml`.

## mise tools

Pin **rust** (provides `cargo` + `rustc`) in `[tools]` — not rustup/default toolchain alone without mise lock alignment.

```toml
[tools]
rust = "1.85"  # or "stable"; lock resolves exact
```

Optional parallelism: pin **cargo-nextest** in `[tools]` when the suite needs it.

## Tasks (template)

**`[tasks]` bodies use `mise exec -- cargo`** (and `mise exec -- cargo-nextest` when pinned). Hooks: `just …` → `mise run <task>`.

```toml
[tasks."test:unit"]
run = "mise exec -- cargo test --quiet --lib"

[tasks.test]
run = "mise exec -- cargo test --quiet"
# or: run = "mise exec -- cargo nextest run"

[tasks."test:coverage"]
run = "mise exec -- cargo llvm-cov --lcov --output-path lcov.info"
```

Coverage task assumes `cargo-llvm-cov` is available (pin via mise `ubi:` / `cargo:` backend or document in `[tools]`).

## Hook tiers

| Tier | Command |
|------|---------|
| pre-commit | `test:unit` (lib-only or `#[ignore]` e2e) |
| pre-push | `test` |
| Sonar | `test:coverage` if Rust is in Sonar scope |

## Anti-patterns

- Bare `cargo test` in lefthook YAML
- Committed `rust-toolchain.toml` **instead of** mise `[tools]` + lock without documenting which is SoT (prefer mise for hook/CI; toolchain file may stay for editor hints if versions match)
- Doc tests only on pre-push without documenting time cost