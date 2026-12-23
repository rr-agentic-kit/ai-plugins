# mint_compose_ids

**Intended path:** `plugins/rrraw/scripts/mint_compose_ids.py` (shared plugin-root scripts; both Discover + Plan compose). Not under `skills/rr-requirements/scripts/` — that tree does not exist; shared planning helpers already live at plugin `scripts/`.

**Run** — do not Read script source as docs.

```bash
# From rrraw plugin root
python3 scripts/mint_compose_ids.py --input slots.json
# or
python3 scripts/mint_compose_ids.py < slots.json
```

| | |
|--|--|
| Stdout | JSON `{ok, assignments, id_remap, items_removed, error}` |
| Exit 0 | ok |
| Exit 2 | bad input / mint error |

Compose agent builds ordered slots after compound split, invokes once, applies `assignments` / `id_remap` / `items_removed`. Never hand-walk dense vs frozen reserved_ids skip.
