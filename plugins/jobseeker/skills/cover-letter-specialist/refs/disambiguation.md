# Disambiguation

Load at intake. Select **action** and resolve **input sources** before loading action refs.

## Action routing

| Signals | Action |
|---------|--------|
| "write cover", "draft letter", "generate cover", "short note for", "apply to" + no letter yet | `generate` |
| "review my cover", "evaluate", "roast cover", "score this letter", "ready to send?" | `evaluate` |
| "improve", "fix", "tighten", "de-AI", "shorter", "optimize cover" + existing letter | `improve` |

If user names **resume-coach** workflows explicitly ("master cover components", "full application", "tailor resume"), **defer** to `recipe-resume-coach` and state the boundary.

**Intent seeding:** When action is explicit ("evaluate this cover letter"), skip mode ambiguity.

## Input source detection

Resolve each required input (letter, resume, JD):

| Source | Detection | Handling |
|--------|-----------|----------|
| **Path** | User gives file path or attaches file | Read from disk |
| **Paste** | Inline text in message | Use as body; label source `paste` |
| **URL** | http(s) link to posting or doc | Fetch readable text; note fetch time; if blocked, ask for paste |

**Prefer accelerators when present:** `~/career/applications/...` tailored resume, archived JD, prior letter versions.

## Collision routing

| User goal | Route |
|-----------|-------|
| Master cover block library | `recipe-resume-coach` → `workflows/master-cover.md` |
| Tailor cover via components + coach gates | `recipe-resume-coach` → `workflows/tailor-cover.md` |
| Resume T10 / T14 only | `recipe-resume-coach` |
| Standalone letter shape / critique / optimize | **this skill** |

## Defaults

- Audience: senior+ SWE / AI / ML
- Language: English
- Length/channel bands: `refs/questioning.md` Delivery channels (SoT)
- Tone: non-dramatic unless user overrides
