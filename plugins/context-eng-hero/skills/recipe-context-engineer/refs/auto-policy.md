# CE autonomy policy (`--auto` vs `--manual`)

**Audience:** recipe-context-engineer. Same `auto` vs `manual` pole model as marketplace shared contract; CE-specific floors below.

## When effective autonomy is `auto`

1. **No approvals** on gates marked skippable in action refs (`shared-write-gates.md` **auto** mode; learn/improve close-contract skips).
2. **Resolve** per [params.md](params.md) safe-default table.
3. **Always escalate / hard-stop:**
   - Write outside **plugin source** or into install cache
   - Invent absorb-into / learn source when signals missing
   - `git add` / `git commit` / PR from improve or learn
   - Secrets in draft content

## When effective autonomy is `manual`

Confirm per `gate-prompts.md` and `questioning.md`; same always-escalate floor.

## Composition

- **`--auto-learn`** ≡ **`--auto`** + **`--learn`** — bare **`--auto`** on a write action does **not** imply learn.
- **`--improve --auto`** / **`--optimize --auto`** (`--optimize` ≡ `--improve`): skip **approve-apply-plan** and **post-improve-routing** when merge plan and write gates PASS ([actions/improve.md](actions/improve.md)).