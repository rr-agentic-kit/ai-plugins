# s-review scripts

Deterministic helpers — run via shell; do not load source as docs.

## `chunk_scope.py`

Emit chunk boundaries for large scopes (thresholds SoT: `refs/chunking.md`).

```bash
python3 skills/s-review/scripts/chunk_scope.py [--root .] [allowlist-prefix…]
```

**Stdout:** JSON `{ "chunks": [ { "chunk_id": str, "path_prefixes": [str…] }, … ] }` sorted by `chunk_id`.

| Exit | Meaning |
|------|---------|
| 0 | JSON on stdout |
| 1 | I/O / arg error (stderr) |

## `render_review_report.py`

Lean findings envelope → `report.md` / task sidecar (schema: `refs/templates/reports/review-report.schema.json`).

```bash
python3 skills/s-review/scripts/render_review_report.py --in findings.json --out report.md
```

Agents **Read** the schema only; do **not** Read `*.md.j2` or paste the markdown skeleton by hand.

| Exit | Meaning |
|------|---------|
| 0 | `wrote <path>` on stdout |
| 2 | Schema/JSON/I/O — fix lean JSON and re-run; do not Write full markdown |
