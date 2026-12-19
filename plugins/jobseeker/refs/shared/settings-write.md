# Settings write protocol

Every skill that adds or changes a setting follows this, in order. Schema: `settings-schema.md`.

1. **Re-read** the settings file immediately before writing. Another skill may have changed it since intake.
2. **Version check.** File `version` newer than you know → stop; tell the user to update the plugin. Missing file → you are creating it with `version: 1`.
3. **Merge, don't replace.** Change only the keys you need. Keep every unknown key, array order, and section you do not own.
4. **Foreign sections.** Writing outside your own section is allowed only to add or update a field you need (example: `resume-expert` adds a `search.roles` entry for a variant it discovered). Never delete another section's keys.
5. **Diff, then confirm.** Show the changed keys as before → after. Write only after the user confirms (AskQuestion; text fallback with the same options: apply / edit / cancel).
6. **Write once.** One Write call with the complete JSON. It must parse; check braces and trailing commas before the call. No multi-call partial edits.
7. **Report.** State the path and the keys changed.

Creating `base_dir`: `key-artifacts/` and `opportunities/` are created on first confirmed `global.base_dir`, never before.

Never write secrets. Never write a path outside `base_dir` or the settings directory without explicit user consent.
