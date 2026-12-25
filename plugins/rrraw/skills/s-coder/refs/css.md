# CSS Patterns

Rules for stylesheets and Tailwind v4 entry files. The Tailwind parts were checked on 2026-12-25 with Tailwind 4.3.3.

## Rules

| Prefer | Avoid | Why |
|--------|-------|-----|
| Every `@import` at the top of the file: remote `url(…)` imports such as web fonts, then `@import "tailwindcss"`, then local files | `@import` after a rule, `@custom-variant` or `@theme` (S8778) | The browser ignores an import that comes after a rule. Tailwind inlines local files, so a late one looks fine, but its own inlined rules cut off a remote import below it |
| `&` in a selector that a style rule encloses, or in the parentheses of `@custom-variant` | A selector with `&` and no style rule around it, also in the block of `@custom-variant` (S8776) | Without a parent rule, `&` means the scoping root, usually `:root`, which is rarely intended |
| Fix the code that a lint rule reports | Turning the rule off in the Stylelint config because the framework accepts the code | The exemption covers the whole project and hides the next real error. Only when no valid form passes, as with an unknown at-rule such as `@theme`, allow that one name in the options of the rule |

## Tailwind v4: a variant that combines conditions

`@custom-variant name (…)` takes a selector or an at-rule, or a list of them where any one is enough. When a media query **and** a selector must both hold, use the block form: give each selector its own variant and combine them with `@variant`:

```css
@custom-variant not-forced-light (html:not([data-theme="light"]) &);
@custom-variant forced-dark (html[data-theme="dark"] &);

@custom-variant dark {
  @media (prefers-color-scheme: dark) {
    @variant not-forced-light {
      @slot;
    }
  }

  @variant forced-dark {
    @slot;
  }
}
```

## Check that a cleanup changed nothing

Moving an import or rewriting a variant must leave the compiled CSS as it was. Build before and after, and `diff` the two CSS files.

A variant that no class uses is not in the build, so its rewrite is not tested. Add `@source inline("dark:flex");` with the variant's own name to the entry file for both builds, and remove it afterwards.
