# pm_mint_ids

**Path:** plugin-root `scripts/pm_mint_ids.py` (shared by `pm-discovery` + `pm-planner` compose). Not under `skills/*/scripts/` — shared planning helpers live at plugin `scripts/`.

**Run** — do not Read script source as docs.

```bash
# From plugin root
python3 scripts/pm_mint_ids.py --input slots.json
# or
python3 scripts/pm_mint_ids.py < slots.json
```

| | |
|--|--|
| Stdout | JSON `{ok, assignments, id_remap, items_removed, error}` |
| Exit 0 | ok |
| Exit 2 | bad input / mint error |

Compose agent builds ordered slots after compound split, invokes once, applies `assignments` / `id_remap` / `items_removed`. Never hand-walk dense vs frozen reserved_ids skip.
