# humanizer CLI

Stdlib-only helper for mechanical detect/replace. **Stdout:** one JSON object per run. Parse JSON only.

## Invoke

`<skill-dir>` is the directory holding `SKILL.md`:

```bash
python3 <skill-dir>/scripts/cli.py scan [path]
python3 <skill-dir>/scripts/cli.py apply-safe [--dry-run] [path]
python3 <skill-dir>/scripts/cli.py suggest-register [path]
```

Omit `path` to read stdin. Exit `0` on success; `1` on failure; `2` on usage (argparse).

## Envelope

```json
{
  "command": "scan",
  "ok": true,
  "result": { "hits": {}, "auto_fixable": false, "needs_judgment": true, "stats": {} },
  "error": null
}
```

On failure: `"ok": false`, `"error": { "code": "...", "message": "..." }`.

## Commands

| Command | `result` keys agents branch on |
|---------|----------------------------------|
| `scan` | `hits`, `auto_fixable`, `needs_judgment`, `stats` |
| `apply-safe` | `changed`, `changes`, `text` or `preview` (dry-run) |
| `suggest-register` | `voice`, `tone`, `confidence`, `signals` |

Mechanical patterns: `patterns.json` (source of truth). Judgment rules: `refs/lexicon.md` only.

## Design

Shell-call budget: [`../README.md`](../README.md).
