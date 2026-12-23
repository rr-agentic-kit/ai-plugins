# brownfield-inventory

**Owner:** How to map the UI that already exists, what counts as drift, and the content of `inventory.md`.

**Load when:** `--inventory`; also before `--plan` on a product that has UI code and no inventory.

**Does not:** Fix drift, judge usability (`--evaluate`) or propose a redesign.

## Scan

Read code first; the workbench and the running app fill gaps. Cite a path, with a line where it helps, for every claim. What you could not find out is listed as unknown.

1. **Foundation** — UI framework, component kit and version, styling method, workbench, icon set, i18n setup. Sources: package manifest, lock file, config, app entry point.
2. **Tokens** — where they are defined, which tiers of [token-architecture.md](token-architecture.md) exist, how themes switch. List names and roles, not values.
3. **Components** — every shared component: level (primitive, composite, pattern), path, number of places that use it, states it handles, stories.
4. **Screens** — routes, navigation, shells and layouts, main regions.
5. **Patterns in use** — how the product already does forms, dialogs, tables, loading, errors, confirm and undo. Take the variant used most and name the others.
6. **Drift** — next section.

Large code base → scan shared UI directories and the screens of the scope completely. For the rest, count and sample, and say so.

## Drift

| Kind | How to recognize it |
|------|---------------------|
| Bypassed token | Raw color, size or font value in a component, or a primitive token used directly |
| Duplicate component | Two components with the same job, or a local copy of a shared one |
| Second system | Two component kits, icon sets or styling methods in use |
| Diverging pattern | The same task solved in different ways on different screens |
| Missing state | A component that loads data and has no error or empty state |
| Orphan | A shared component or token that nothing uses |

Per finding: kind, places, how often, and one of these:

- **follow**: new work uses the named variant; the old places stay
- **fix with the work**: fix it where a slice touches the file anyway
- **needs a decision**: which variant wins is `structural`; propose a backlog entry

Drift is a fact, not a to-do list. Do not plan a cleanup nobody asked for.

## inventory.md

```markdown
---
owner: s-ux
track: "0.2"
commit: <short sha the scan ran on>
---

# UI inventory

**Reuse first:** <the five to ten components and patterns new work should start from>

## Foundation
## Tokens
| Token group | Tier | Defined in | Notes |
## Components
| Component | Level | Path | Used in | States | Stories |
## Screens
| Screen | Route | Shell | Main components |
## Patterns in use
| Topic | Standard here | Variants |
## Drift
| Kind | Where | Count | Proposal |
## Unknown
```

A re-run replaces the file. New work reads **Reuse first** and **Patterns in use** before proposing a new component.

## Done when

- Every row has a path as evidence, and samples are marked as samples
- Each topic of [interaction-patterns.md](interaction-patterns.md) has a standard here, or "none"
- Every drift finding has one of the three proposals
- No source file changed
