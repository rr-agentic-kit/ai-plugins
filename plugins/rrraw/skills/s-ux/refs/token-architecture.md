# token-architecture

**Owner:** Tiers and names of design tokens, and when their values are decided.

**Load when:** `--plan` when the scope adds or changes tokens; `--inventory`, to describe the tokens that exist.

**Does not:** Give or recommend a value, color, font or scale. Not in structure files either.

## Tiers

| Tier | Answers | Refers to | Used by |
|------|---------|-----------|---------|
| primitive | Which values exist? | A raw value | Semantic tokens only |
| semantic | What is it for? | A primitive | Component tokens and components |
| component | Where does this component differ? | A semantic token | That component only |

```
component   button-primary-background → action-primary-background
semantic    action-primary-background → <hue>-<step>
primitive   <hue>-<step>              → <value, applied later>
```

- References go down one tier. A component that uses a primitive or a raw value is drift.
- Add a component token only when a component has to differ from the semantic one. Most components need none.
- Themes, dark mode and density change what semantic tokens point to. Components do not know the theme.

## Names

- Name semantic tokens by purpose: `<role>-<emphasis>-<property>-<state>`, leaving out the parts that do not apply: `text-muted`, `surface-raised`, `action-primary-background-hover`, `feedback-error-border`, `space-between-fields`.
- No look in a semantic name: no hue, size or weight. The test: would the name still be true after a redesign?
- Primitives are the opposite: they name a place on a scale (`<hue>-<step>`, `space-<step>`) and say nothing about use.
- Cover color, space, size, type, radius, elevation, motion and layer order. Skip a group that nothing uses yet.
- Every background role has a text role meant to be read on it, so that contrast can be checked per pair.

## When values are decided

- The **architecture** (tiers, names, how components consume tokens) is `structural`. It comes with the first UI work, because changing it later touches every component.
- The **values** are `parametric`. Until they are chosen, use the defaults of the component kit, or neutral ones.
- They are applied in **one task before go-live** (horizon `H3`, or `B3` on a brownfield track). Before that task nobody asks about colors or fonts, and nobody settles them on the side.
- That task changes token values only. If it has to edit components, the architecture has a hole: fix that first.
- Its check: every text and background pair and every control passes the contrast rows of [wcag-floor.md](wcag-floor.md), in each theme.
- An existing product keeps its values. New work uses its tokens.

Contrast has to hold with the neutral values too; dogfood is not exempt.

## Done when

- Every token in scope has a tier and a name by these rules
- No component refers to a primitive or a raw value
- No value is prescribed in `structure.md` or `ux-flow.md`
