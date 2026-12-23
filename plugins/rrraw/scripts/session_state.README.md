# session-state CLI

**Run** — do not load this script source into agent context. Lives at plugin-root `scripts/` (not under `skills/*/scripts/`).

```sh
sh scripts/session_state.sh view --path docs/rr/0.1/requirements/_state/session-state.json
sh scripts/session_state.sh get --path … --keys checkpoint,metadata
sh scripts/session_state.sh append-decision --path … --json '…'
```

## Contract

| Command | Purpose |
|---------|---------|
| `view` | Presets: `resume` (default), `status`, `tail` — never includes `item_registry` |
| `get` | Named top-level keys; `item_registry` blocked unless `--allow-registry` |
| `append-decision` / `append-assumption` | Mutate arrays (assumption upserts by `id`; decision rejects a duplicate `id` → `DUPLICATE_ID`) |
| `rename-decision --from --to` | Rename a decision id (latest occurrence when duplicated); refuses an existing `--to` |
| `replace-level-fact --level --match (--text \| --remove)` | Replace or remove the **one** `level_facts[level]` string containing `--match` (`NO_MATCH` / `AMBIGUOUS_MATCH` otherwise) |
| `append-note-index --level --json` | Append or upsert (by `id`) a `note_sessions[level]` index entry |
| `set-checkpoint` / `set-metadata` / `set-resolution` | Shallow patches |
| `append-level-fact` / `append-completed` | Append helpers |
| `dump --i-know` | Full file — **anti-pattern** for agents |

Stdout: one JSON envelope `{command, ok, result, error}`. Atomic write via temp + rename.

## Agent stop-rule

Never `Read` whole `session-state.json` into context. Prefer `view`/`get`/mutators. See `refs/planning/output-formats.md` Session checkpoint access budget.
