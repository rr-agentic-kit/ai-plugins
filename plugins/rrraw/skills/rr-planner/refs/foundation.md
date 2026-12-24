# foundation

**Owner:** What counts as a UI scope; the parts that UI work stands on and their status; § Foundation of `solution-brief.md`.

**Load when:** **shape**; **assess** when the scope has a UI; **check**; **s-prepare**, when it orders the tasks of a slice.

**Does not:** Name tokens, screens, components or stories (**s-ux**). Pick a token value.

## Does the scope have a UI?

- **With a slice:** yes when a person meets one of `pins.requirement_ids` on a screen. Read those requirements. That a journey cites their feature is not enough: a feature with screens can have a slice without any.
- **Without a slice:** yes when a journey in `docs/rr/{track}/requirements/journeys.md` cites one of the features. No such file → judge from the requirements.

A command line or an API is not a UI here.

## The foundation slice

The thinnest set of parts that the first screens can stand on. It is not a frozen slice: it has no `slice.yaml`, because it delivers no requirement by itself. It is planned as `kind: foundation` tasks of the first slice with a UI on the track. Each comes before the first task that uses it and names the requirement ids it prepares in `unlocks`.

- Build only what the first screens use. A part grows with the screens that need more.
- A later slice finds the parts in place. It gets a foundation task only for a part that is missing or that its screens have outgrown.
- A product or slice without a UI plans only the last two parts, when they are needed.

## Parts

| Part | Needed when | It exists when |
|------|-------------|----------------|
| Tokens | UI | Three tiers with names, neutral values, and components that read semantic tokens (`skills/s-ux/refs/token-architecture.md`) |
| Component kit | UI | One kit is installed, reads the tokens, and has the primitives of the first screens |
| App shell | UI | The navigation and regions of `structure.md` render, a route opens a screen, and an unknown route and a crash show a page with a way back |
| Workbench | UI | One story renders in the tool that `structure.md` names, and its accessibility check runs (`skills/s-ux/refs/workbench.md`) |
| `track()` seam | The scope has events in `metrics.yaml` | One function takes every product event, the provider sits behind it, and a test can read what was sent |
| Flag and kill switch | Brownfield | One place answers "is this on?", the answer is off by default, switching it needs no deploy, and a test can set both. From `B2` on it can also be on for a share of users |

The analytics provider behind `track()` is a separate choice, and a reversible one: start with one that writes to the log.

## Status

| Status | Write next to it |
|--------|------------------|
| `exists` | The path |
| `build` | What is missing. A half-finished part is `build` and names the missing half |
| `not needed` | The reason |

A status is true for the code and the scope it was judged on. Before tasks are cut from it, compare each `build` and `not needed` with the code and the slice of today, and correct what changed.

**An existing product keeps what it has.** Do not add a second kit, workbench or flag tool. Its own tokens count as `exists`, also with fewer tiers: write that down, and let new work use them. Moving to three tiers is a structural decision, not a foundation task. Sources: `inventory.md` § Foundation and § Tokens, and the code.

## Component kit

`structural` and expensive to reverse: propose, the user picks. An existing kit wins. Otherwise start from these and check each candidate per [assess.md](assess.md) § Library scan:

| Stack | Look at | Trade-off |
|-------|---------|-----------|
| React | shadcn/ui on Radix or Base UI; MUI; Mantine | shadcn/ui copies the components into the repo: full control, and updates are yours. The others are packages with their own look to theme |
| Vue | Reka UI or shadcn-vue; Vuetify; PrimeVue | The first two leave the styling to you; the others are complete and harder to restyle. PrimeVue is commercial from version 5, free only for small organizations |
| Svelte | Bits UI or shadcn-svelte; Skeleton | The same trade-off |
| Angular | Angular CDK; Angular Material; PrimeNG | CDK gives behavior without a look. PrimeNG is commercial from version 22, free only for small organizations |
| Native mobile | The kit of the platform | A cross-platform kit only when both platforms share the code |
| Server-rendered pages | Native elements and own CSS; a web component library | Fewer parts, fewer ready patterns |

A kit has to expose its colors, spacing and type as variables. Without that, the tokens cannot reach it.

The workbench is reversible: take the default of `skills/s-ux/refs/workbench.md` § Choose and list it. Do not ask.

## Format

All six parts, in this order, in § Foundation of the solution brief:

```markdown
## Foundation

| Part | Status | Where, or what is missing | Rests on |
|------|--------|---------------------------|----------|
| Tokens | build | three tiers in `src/styles/tokens.css`, neutral values | dec-014 |
| Component kit | build | button, field, dialog | dec-015 |
| App shell | build | header, main, action bar; `/checkout` | `structure.md` § Navigation |
| Workbench | build | Storybook with the accessibility addon | dec-016 (assumed) |
| `track()` seam | build | log provider first | dec-017 (assumed) |
| Flag and kill switch | not needed | greenfield: nobody uses the old path | — |
```

Paths that do not exist yet are proposals; the task that builds the part decides. When a part is built, the next planner run sets it to `exists` with the path.

## Done when

- All six parts have a status with a path, a gap or a reason, checked against the code
- Every `build` names only what the scope uses
- The kit cites a `dec-NNN` or the code
- No token value, color or font appears
