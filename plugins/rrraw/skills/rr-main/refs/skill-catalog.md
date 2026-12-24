# rr-main skill catalog

**Audience:** `orient` / `explain`. Public skills only — mirror `plugin.json` `skills[]`. One-liners + when-not + peer path. No Procedure paste.

## Four phases

| Phase | Question | Skill | Ends with |
|-------|----------|-------|-----------|
| **Why** | Is it worth building? | `rr-discovery` | Frozen `business-case.yaml` |
| **What** | What do we build? | `rr-requirements` | Frozen slice, `slice.yaml` |
| **How** | How do we build it? | `rr-planner` | Checked tasks under `docs/rr/tasks/` |
| **Do** | Build, check and ship it | `rr-builder` | Slice delivered |

Each phase starts from what the one before it froze or checked. A question that belongs to another phase goes to its skill or to `docs/rr/decisions.yaml`.

## Public `rr-*`

| Skill | One-liner | When not | Peer |
|-------|-----------|----------|------|
| `rr-main` | Orient, explain, situate, suggest; confirm before peer handoff | Doing Discover/Plan/Build/CI work | `skills/rr-main/SKILL.md` |
| `rr-discovery` | Freeze ES→MRD→BRD to `business-case.yaml`; setup, resume, challenge, from-code | PRD / RICE / stories / architecture authorship | `skills/rr-discovery/SKILL.md` |
| `rr-requirements` | What to build after Discover freeze: PRD, sized features, slice freeze, intake, challenge | Problem/market/viability; stack, mechanism, UX-shape; coding / `--feature` | `skills/rr-requirements/SKILL.md` |
| `rr-planner` | How to build a frozen slice: stack and library fit, UI structure, foundation, ordered tasks, open design decisions; one task from an idea, a request or an incident | Requirements, AC, KPIs; writing code | `skills/rr-planner/SKILL.md` |
| `rr-builder` | Build a planned slice or hand off one lane; feature / adhoc for one task | Cascade planning; cutting or planning tasks; forge-only without ship handoff; local-git-only | `skills/rr-builder/SKILL.md` |

## Public `s-*` (builder lanes + ops)

| Skill | One-liner | When not | Peer |
|-------|-----------|----------|------|
| `s-prepare` | Cut a frozen slice into ordered tasks under `docs/rr/tasks/`; loaded by `rr-planner` | Product Plan / implement | `skills/s-prepare/SKILL.md` |
| `s-ux` | UX structure: journeys, screens, states, dogfood usability check, UI inventory | Colors, fonts, token values; writing UI code | `skills/s-ux/SKILL.md` |
| `s-coder` | Production implement/refactor standards for scoped change | Test-primary / multi-lane review / CI ship | `skills/s-coder/SKILL.md` |
| `s-tester` | Flag-driven test excellence via `refs/executors/*` | Planning docs / version mint | `skills/s-tester/SKILL.md` |
| `s-security` | OWASP audit with confidence gating (report-only) | Auto-fix security findings | `skills/s-security/SKILL.md` |
| `s-review` | Multi-lane review under `.ai/review/<runId>/` | Discover `--challenge`; local git only | `skills/s-review/SKILL.md` |
| `s-refactor` | Fixed-point behavior-invariant coder-rule refactor | Casual cleanup without scoped path set | `skills/s-refactor/SKILL.md` |
| `s-test-endless` | Coverage-first endless test perfection loop | One-shot assess without epoch loop | `skills/s-test-endless/SKILL.md` |
| `s-ci` | Forge router: PR/MR, CI debug, Sonar fix, Dependabot, publish/deploy route | Local git only | `skills/s-ci/SKILL.md` |
| `s-gh` | GitHub PR/issue/Actions patterns (also via s-ci) | GitLab-primary forge work | `skills/s-gh/SKILL.md` |
| `s-glab` | GitLab MR/issue/pipeline patterns (also via s-ci) | GitHub-primary forge work | `skills/s-glab/SKILL.md` |
| `s-publish` | Publish artifacts to Pages, registries, releases, object storage | Deploy cluster/GitOps | `skills/s-publish/SKILL.md` |
| `s-deploy` | Deploy via Helm, Kubernetes, GitOps (Argo CD) | Publish-only artifact push | `skills/s-deploy/SKILL.md` |
| `s-git` | Local git safety, worktrees, rebase, squash, conflicts | PR/MR ship / pipeline debug | `skills/s-git/SKILL.md` |
| `s-tools` | Setup/validate lefthook, mise, sonar-project.properties | Sonar issue fix; commit hook repair | `skills/s-tools/SKILL.md` |
| `humanizer:humanizer` | Humanize docs/MR prose; AI-tell removal | Planning freeze / code implement | skill `humanizer:humanizer` (plugin `humanizer`) |

## Catalog rules

- Explain answers cite this table + peer README when depth needed — never load peer `refs/` from rr-main to answer “how”
- Unknown / unlisted name → say not in catalog; nearest peer if obvious
- Nested builder lanes are listed because they appear in `skills[]`; prefer `rr-builder --<lane>` in role-map for engineers

## Anti-patterns

- Do not invent `rr-test` or other absent skills
- Do not copy peer Actions tables wholesale — one-liner + when-not only
