# CE autonomy policy (`--auto` vs `--manual`)

**Audience:** recipe-context-engineer. SoT for what effective `auto` skips; action refs and gates link here instead of restating it.

## Composition

- **`--auto-learn`** ≡ **`--auto`** + **`--learn`** — bare **`--auto`** on a write action does **not** imply learn.
- **`--optimize`** ≡ **`--improve`**, with the same `--auto` composition.

## Gate skips under effective `auto`

| Action | Skipped (resolved without AskQuestion) | Still runs |
|--------|----------------------------------------|------------|
| learn (`--learn --auto`) | Learn intake asks (bind stated defaults when signals are present); **post-learn-routing** | Absorb via fix/redesign per `actions/learn.md`; zero gaps → **Next Up** only |
| improve (`--improve --auto`) | **approve-apply-plan**; **post-improve-routing** | Merge, apply, shared write gates incl. **Independent verify gate** |
| create / design / extract / fix / redesign (bare `--auto` or learn chain) | post-*-routing → **Next Up** | Shared write gates incl. **Independent verify gate** |

Nobody asks the user to approve, keep, or roll back an `auto` write: not this skill, an orchestrating parent, or a delegated Task. Gate FAIL after 2 revision cycles → named FAIL report, files left for git (SKILL **Exit conditions**).

## Always escalate / hard-stop (both modes)

- Write outside **plugin source** or into the install cache
- Invent absorb-into / learn source when signals are missing (unresolvable or cache-only → stop)
- Secrets in written content

## When effective autonomy is `manual`

Confirm per `gate-prompts.md` and `questioning.md`; same floor.
