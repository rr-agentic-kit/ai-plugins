# Rust Patterns

Rust rules for production code, mostly choices that `rustc`, default Clippy and tests let through. Checked on 2026-12-24 with Rust and Clippy 1.100, tokio 1.55.

Tauri commands, state, tray and windows: [`tauri-v2.md`](tauri-v2.md). Tests: `skills/s-tester/refs/rust-test.md`.

## Stack Reference

What the project already uses wins. For a new choice:

| Component | Tool |
|-----------|------|
| Errors a caller matches on (libraries, domain) | `thiserror` |
| Errors that are only reported (CLI, application boundary) | `anyhow` |
| Async runtime | `tokio` |
| Serialization | `serde` |
| Logging | `tracing` |

## 1. Before You Write

Most compile errors of coding agents in real Rust repositories are names and APIs that do not exist there, not borrow errors. Look them up first.

- **Project limits:** read the `Cargo.toml` of the crate and of the workspace for `edition`, `rust-version`, `[features]` and `[workspace.dependencies]`. Use no language feature or `std` API newer than `rust-version`.
- **API of a crate:** before the first call, find the signature at the version in `Cargo.lock`: an existing call in the repo, else the source in `~/.cargo/registry/src/*/<crate>-<version>/`. Do not write it from memory; paths and signatures change between versions.
- **Types of the repo:** open the definition before using a field, method or constructor.
- **Name not found:** check the module path, a Cargo feature that is off, and a trait that is not imported or whose bounds are not met, before you switch to another API or crate.
- **New crate:** only when neither `std` nor a dependency of the workspace does the job. Many crate names that models invent are really `std` modules or near-misses of a real name. Run `cargo info <name>` and check that the repository and the description are the project you mean; that a name exists proves nothing. Add it with `cargo add`, and name the new crate and its reason in the result.

## 2. Do Not Silence the Compiler

Each "Avoid" below compiles, and default Clippy does not report it.

| Situation | Prefer | Avoid |
|-----------|--------|-------|
| Borrow or move error (E0382, E0499, E0502, E0505, E0507) | Reorder, end the borrow earlier, take `&T` in the callee, `mem::take` / `Option::take`, `split_at_mut` | `.clone()` of data that does not need two owners (`Arc::clone` is fine) |
| Lifetime error (E0515, E0597, E0621) | Return an owned value; elide lifetimes; name one only for a real relation between input and output | `Box::leak`, a `'static` bound, one `'a` shared by unrelated parameters |
| Trait bound not met (E0277) | Fix the type at the call; bound a public function only by what its body uses | Extra bounds on a public function |
| Future is not `Send` | Drop the guard or the non-`Send` value before `.await`; add `Send + Sync` to the trait | `unsafe impl Send` |
| Integer types differ (E0308) | `T::try_from(x)?`, or `From` when it cannot fail | A narrowing `as`, which truncates |
| Arithmetic on money, quantities, sizes or outside input | `checked_*`, or `saturating_*` when clamping is the rule | Plain `+` `-` `*`: release builds wrap silently |
| Parsing or a lookup fails | Return the error; use a default only when the spec says that absent means that default | `unwrap_or_default()` / `unwrap_or(…)` on invalid input (**CWE-20**) |
| `Result` is not used | Handle it, return it, or log it with context | `let _ = …`, `.ok()` (**CP007**) |
| Lint warning | Fix it; else `#[expect(lint, reason = "…")]` on the smallest item (Rust 1.81+) | `#[allow]` on a module or crate |

**`unsafe`:** only for FFI or a measured need, never to get past a borrow or `Send` error. Keep the block minimal behind a safe function, with a `// SAFETY:` comment that says why each precondition holds.

## 3. Check Loop

- **While editing:** `cargo check -p <crate> --all-targets` after each coherent edit, before you build more on it. Fix the first error first; later ones often follow from it.
- **Before you finish:** the commands of the project (`justfile`, mise tasks, CI). Without any: `cargo fmt --all -- --check`, `cargo clippy --workspace --all-targets`, `cargo test --workspace`.
- `cargo test` with `--all-targets` skips doc tests.
- Add no new warnings. Add `-D warnings` only when the project does; it also fails on old ones.
- When the change touches `#[cfg(feature = …)]`, check with the feature on and off. `--all-features` only when no features exclude each other.
- Say which checks passed, which failed and which did not run.

## 4. Error Handling

- One error enum per feature with `thiserror`. `#[from]` when the source alone explains the failure; named fields plus `#[source]` when context such as a path is needed.
- With `anyhow`, add `.context("…")`, or `.with_context(|| format!(…))` when the message is built; `bail!` and `ensure!` for early exits.
- Keep the source error. No `Result<T, String>` and no `map_err(|e| e.to_string())` below the outermost boundary.
- No `unwrap()` in production. `expect("…")` only for an invariant that the code guarantees; the message names the invariant.

## 5. Async

- **Own it first:** one owner or a channel before shared state. `Arc<Mutex<T>>` only when several tasks really change the same data; `Arc<T>` when they only read it.
- **Locks:** do the I/O first, then lock. Clippy reports a `std` guard held across `.await`, but not a tokio one. If the decision depends on the state from before the I/O, check it again after locking. Use `std::sync::Mutex` when no `.await` happens under the lock.
- **Blocking:** `tokio::fs` instead of `std::fs`; `spawn_blocking` for blocking calls and heavy CPU work, with a limit on how many run at once.
- **Fixed set of futures:** `tokio::try_join!`. **A collection:** always with a limit, never `join_all` or one `spawn` per item:

```rust
stream::iter(ids)
    .map(|id| source.get(id))
    .buffered(8) // keeps the order; `buffer_unordered` does not
    .try_collect()
    .await
```

- **Every spawned task** has an owner that keeps its `JoinHandle` (or a `JoinSet`), a place where its error goes, and a way to stop:

```rust
fn start_sync(stop: CancellationToken) -> JoinHandle<()> {
    tokio::spawn(async move {
        let mut tick = tokio::time::interval(Duration::from_secs(300));
        loop {
            tokio::select! {
                () = stop.cancelled() => break,
                _ = tick.tick() => {}
            }
            if let Err(e) = sync_artifacts().await {
                tracing::error!(error = ?e, "sync failed");
            }
        }
    })
}
```

`select!` drops the branches that lose. Await work that must not stop halfway outside of it, as above.

## 6. Module Organization

```
crates/artifacts/src/
  lib.rs             # public API: `pub use`
  sync/
    mod.rs           # private `mod` lines, re-exports
    clone.rs
    error.rs         # SyncError
```

Submodules are private (`mod x;`); the parent re-exports what callers need. Widen from private to `pub(crate)` to `pub` only for a real caller (**CP030**).

A `#[cfg(test)] mod` is the last item of its file (S9045). This holds for files in `tests/` too. Clippy stays silent when a `#[test]` function follows the module, so look for it yourself.

## 7. Type Safety

- Newtypes for ids, paths and units that could be mixed up. When a value can be invalid, the only way in is fallible, so that no unchecked value exists:

```rust
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct ArtifactId(String); // private field

impl TryFrom<String> for ArtifactId {
    type Error = ArtifactError;

    fn try_from(value: String) -> Result<Self, Self::Error> {
        if value.is_empty() {
            return Err(ArtifactError::InvalidId(value));
        }
        Ok(Self(value))
    }
}
```

- `From` only when the conversion cannot fail.
- States that exclude each other are one enum, with the data of each state in its variant: `Running { started_at }`, `Failed { error }`. Not several `bool` and `Option` fields.

## 8. Traits

- Start with a concrete type. Add a trait for a second implementation or a test seam ([`testability.md`](testability.md)).
- Native `async fn` in a trait does not work with `dyn`. Use `#[async_trait]` for `Box<dyn Trait>`, native `async fn` for generics.
- A trait object that crosses `tokio::spawn` or a Tauri command needs `Send + Sync` on the trait:

```rust
#[async_trait]
pub trait ArtifactSource: Send + Sync {
    async fn get(&self, id: &ArtifactId) -> Result<Artifact, ArtifactError>;
}
```

- Some types are `Send` but not `Sync`, such as `git2::Repository`. Put them in a `std::sync::Mutex`, or let one blocking task own them.

## 9. Logging with Tracing

Cross-language Prefer/Avoid, **CP027**–**CP029**: [`observability.md`](observability.md).

- Values go in fields, not in the message: `debug!(id = %artifact.id, "processed artifact")`.
- `#[instrument]` records every argument: `skip` large and secret ones. Declare a field that is filled in later as `fields(count = tracing::field::Empty)`.
- For an `anyhow` error use `?e` or `format!("{e:#}")`; `%e` prints only the outermost message.

## 10. Closures

- A closure that only calls one method on its argument is written as the path of the method (S1612): `.and_then(OsStr::to_str)`, `.map(ToString::to_string)`, `.map_or_else(default, Path::to_path_buf)`.
- **`Result::ok` and a crate alias:** when the file imports its own `Result<T>`, the alias fixes the error type and the call fails with E0631 or E0599. Name the type of the items: `.filter_map(std::io::Result::ok)`.
- Keep the closure when the path does not compile because the call relies on auto-deref.
- **Find them:** `cargo clippy -p <crate> --all-targets -- -W clippy::redundant_closure_for_method_calls`. The lint is off by default and its help line names the path to use. It misses `|n| n.to_str()` on an `Option<&OsStr>`, so also search for `.to_str())`.
