# s-refactor scripts

Deterministic helpers — run via shell; do not load source as docs.

## `tool_seed.py`

Normalize Checkstyle / Biome / Spotless output into artifacts finding JSON.

```bash
python3 skills/s-refactor/scripts/tool_seed.py checkstyle --xml <report.xml> [--repo-root .]
python3 skills/s-refactor/scripts/tool_seed.py biome --json <biome.json> [--repo-root .]
python3 skills/s-refactor/scripts/tool_seed.py spotless --text <spotless.log> [--repo-root .]
```

**Stdout:** JSON array (`fingerprint`, `file`, `line`, `phase`, `type`, `description`, `disposition`, `auto_fixable`). Phase map aligns with `refs/packs/tools.md`.

## `merge_assess.py`

Merge **current-epoch** partials only and write `epoch-{NNN}-assess.json` with summary.

```bash
python3 skills/s-refactor/scripts/merge_assess.py \
  --refactor-dir .ai/refactor/<REFACTOR_ID> --epoch N
```

Globs `epochs/epoch-{NNN}-assess-partial-*.json` (not other epochs). Reads `scope.json` when `--scope-file` omitted.

## `update_state.py`

Recompute `consecutive_zero_fix_assessments` and `last_assess_remaining_fix` from an assess file.

```bash
python3 skills/s-refactor/scripts/update_state.py \
  --refactor-dir .ai/refactor/<REFACTOR_ID> \
  --assess epochs/epoch-00N-assess.json \
  --scope-changed no|yes --epoch N --write
```

`--scope-changed yes` when verified edits changed `expanded_files` (resets the clean streak).
