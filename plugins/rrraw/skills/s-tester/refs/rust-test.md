# Rust Test Reference (cargo test)

Load for Rust tests. Production Rust standards: `s-coder/refs/rust.md` — this ref covers **test** layout and oracles only.

## Commands

```bash
cargo test --workspace                 # Unit, integration and doc tests
cargo test -p <crate> <name>           # Tests of one crate that match a name
cargo test -p <crate> --lib            # Unit tests only
cargo test -p <crate> --test <file>    # One file in tests/
```

- `--all-targets` and `cargo nextest run` skip doc tests: run `cargo test --doc` as well.
- Use the commands of the project when it has some. Coverage: `cargo llvm-cov`.

## Layout

- **Unit:** `#[cfg(test)] mod tests` with `use super::*;` in the file under test. It can reach private items; still test through the public ones.
- **Integration:** each file in `tests/` is a crate of its own and sees only the public API. Do not make an item `pub` for a test. Shared helpers go in `tests/common/mod.rs`, which is not run as a test.
- **Fixtures:** build the path from `env!("CARGO_MANIFEST_DIR")`.

## Reproduce a Bug First

In a study of coding agents on real Rust issues, 44.5% of the tasks already failed at this step with the best agent, mostly on dependencies and workspace paths and then on tests that did not touch the reported behavior.

1. Put the test in the crate that has the bug, next to an existing test. No new crate, script or example.
2. Copy the `use` lines from a test that already compiles there. Use the `[dev-dependencies]` it has.
3. Run it. It must compile and fail with the **reported** symptom. A compile error or another failure is not a reproduction.
4. Fix the code, run the test again, then the tests of the workspace.

## Assertions

- `assert!(result.is_ok())` alone proves little and hides the error. Assert the value: `assert_eq!(result.unwrap().name, "x")`. `unwrap()` and `expect()` are fine in tests.
- Assert the error variant and its data, and print the result when it differs:

```rust
assert!(
    matches!(&result, Err(ArtifactError::NotFound(id)) if id == "x"),
    "{result:?}"
);
```

- Test the edges of checked conversions and arithmetic: empty, zero, maximum, one past the maximum.

## Async and Time

- `#[tokio::test]`. Do not wait for real time: `#[tokio::test(start_paused = true)]` moves the clock on by itself when all tasks are idle (dev-dependency `tokio` with the `test-util` feature).
- For a background task, test that it stops: cancel, then await its `JoinHandle`.

## Doubles, Data and Boundaries

| Need | Use |
|------|-----|
| Input variations | `rstest` with `#[case]`, when the project has it; else a loop over a table with the input in the message |
| Trait double | A small fake; `mockall` when calls must be checked. `#[automock]` goes above `#[async_trait]` |
| Files | `tempfile::TempDir`, bound to a name: `let _ = TempDir::new()` deletes it at once |
| Git, HTTP | A repository in a `TempDir`, a local mock server. Never a live URL |
| Invariants (parsers, round trips) | `proptest`, when the project has it |

## Oracle validation (fail-when-removed)

After green: break the behavior under test, confirm that the test fails for the right reason, then restore it. If it still passes, make the assertion stronger.
