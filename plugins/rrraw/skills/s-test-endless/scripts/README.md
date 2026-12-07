# pack_work_packs

**Intended path:** `plugins/rrraw/skills/s-test-endless/scripts/pack_work_packs.py` (new `scripts/` under s-test-endless). Semantics SoT remains `refs/work-pack-sizing.md`.

**Run** — do not Read script source as docs.

```bash
# From rrraw plugin root
python3 skills/s-test-endless/scripts/pack_work_packs.py --input steps.json
```

| | |
|--|--|
| Stdout | JSON `{ok, packs:[{filename, pack_sequence, frontmatter, step_indices, estimated_context_units}], error}` |
| Exit 0 | ok |
| Exit 2 | bad input |

Plan leaf designs lean steps, invokes once, Writes `trp-*.md` from designed step bodies + helper frontmatter. Do not re-implement collision/bin-pack/re-bin in the agent.
