# rr-main

An interactive **plugin guide**. It explains the plugin, shows where your project stands, suggests what comes next, and hands off to another skill once you confirm. This page is for people; at runtime the skill reads [SKILL.md](SKILL.md) and [refs/](refs/).

## Why

Founders, engineers and operators start without a map: which skill owns Why, What, How, Do and CI, what is frozen, and what to run next. **rr-main** answers from its catalog and the live status, and does not start planning, building or CI on the way. It is done when you know where you are, or when you accepted a handoff.

## What

It sorts your request into one action (orient, explain, situate, suggest or handoff). From there it answers with a cheat sheet per role, the catalog of public skills, a read-only look at the status, or suggestions for the next step. Before it hands off to the `SKILL.md` of another skill, it asks.

**Out of scope:** Versions, freeze, writing to `docs/rr/`, running the cascade, a slice or CI, and replacing the plugin's `INTENT.md` or README.

## Actions

| id | Outcome | Pick when |
|----|---------|-----------|
| `orient` | Brief plugin pitch + role cheat sheets | Bare invoke / `--help` / “what is this” |
| `explain` | How a skill / flag / phase / concept works | “how does X work”, skill name in ask |
| `situate` | Where you are + current project state (read-only) | “where am I”, “status”, “what’s frozen” |
| `suggest` | Next Up options (no execution) | “what next”, stuck, after situate |
| `handoff` | After confirm → peer `SKILL.md` + purpose | A clear “do X now” **or** you accept the offered handoff |

## When

### Use when

- You are new here, or ask “what is RRRaw / which skill do I use”
- You want a public skill, flag, phase or concept explained without running it
- You want to see status, freeze and phase, or ask what to do next
- You are ready to run a skill and willing to confirm it

### Avoid when

- You want “just build it”. It will only suggest and offer a handoff
- You expect it to do the work of another skill (cascade, slice pipeline, forge ship). It points to that skill
- You expect it to start by itself. You have to call it
- You expect writes to `docs/rr/`, a version, a freeze or host CI

## Philosophy

- **Answer and suggest.** That is the default. Nothing is planned, built or shipped from here.
- **Confirm before handoff.** It never runs another skill silently. It asks first, in chat when there is no question tool.
- **Route, don't reimplement.** When another skill covers the request, you get an explanation or an offer to go there.
- **Status first, read-only.** When docs are missing, it says so and suggests the setup.
- **Filtered by role.** The cheat sheets show what is most useful, not every flag.

## UX

The skill owns the process, not the user: plugin `INTENT.md` UX. What follows is specific to this skill.

### Invoke

Bare `@rr-main` / `/rr-main`, `--help`, or a clear request in words (orient / explain / status / what next / do X). Flags are optional.

### Intake

A bare call means `orient`. Words or flags become one action. It asks only when the action is unclear (at most two options), or when the orientation needs your role.

### Clarify

Questions cover your role, an unclear action, and the confirmation of a handoff. Without a question tool the same options come as text, and the run does not stall.

### Output

A pitch, an explanation, a look at the status or a Next Up list, sometimes with the offer of a handoff. No files, no code, no CI.

### Close

It stops after the answer and any suggestions. When you accept a handoff, the other skill takes over (by Task, or by reading its `SKILL.md` with the purpose), and **rr-main stops owning the turn**. When you decline, it goes back to suggesting.

## Constraints

- **Invoke:** Manual `@rr-main` / slash (`disable-model-invocation: true`)
- **Gates:** Confirm before any other skill starts, `rr-requirements`, `rr-planner`, `rr-builder` and `s-ci` included; situate never changes anything
- **Paths:** Relative to the plugin root, without `..`, in skill and ref markdown
- **Catalog:** Lists only skills from `skills[]` in `plugin.json`, and `humanizer:humanizer` from the plugin it depends on
- **Maintenance:** Fix only audit ids that FAIL, and keep the outcome of the skill as it is

## Notes

- The procedures of the other skills are in `skills/<peer>/`
- Roles: [refs/role-map.md](refs/role-map.md). Catalog: [refs/skill-catalog.md](refs/skill-catalog.md)
- Spec and overview of the plugin: `INTENT.md` and `README.md` at the plugin root
