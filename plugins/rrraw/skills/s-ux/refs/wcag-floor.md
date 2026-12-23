# wcag-floor

**Owner:** Accessibility criteria for `--evaluate`: target **WCAG 2.2 level AA**, which rows block dogfood, and how to test them.

**Load when:** `--evaluate`; the critical rows are check 7 of [dogfood-bar.md](dogfood-bar.md).

**Does not:** Replace a conformance audit. These are the criteria most product UIs break; the standard has more (for example captions and other media criteria, 1.2.x, when the product has audio or video).

**Critical** misses block dogfood. **Important** ones are Major: due before go-live, or earlier when someone on the team is affected. Numbers are success criteria (SC).

## Perceivable

| SC | Check | Weight |
|----|-------|--------|
| 1.1.1 | Images and icons that carry meaning have a text alternative; decorative ones are hidden from assistive technology | critical |
| 1.3.1 | Headings, lists, tables and field labels are real structure in the markup, not only styling | critical |
| 1.4.1 | Color is never the only sign of an error, a status or a selection | critical |
| 1.4.3 | Contrast of text: at least 4.5:1; at least 3:1 for large text (24 CSS px, or about 18.7 CSS px bold). Exempt: disabled controls, decoration, logos | critical |
| 1.4.11 | Contrast of control boundaries, focus indicators and meaningful graphics: at least 3:1. Exempt: disabled controls | important |
| 1.4.4, 1.4.10 | Text at 200% zoom loses nothing; at 320 CSS px width there is no scrolling in two directions, except for content such as wide tables and maps | important |
| 1.4.12 | Wider text spacing set by the person cuts nothing off | important |
| 1.4.13 | Content shown on hover or focus can be dismissed, hovered, and stays until dismissed | important |
| 1.3.2, 1.3.4 | Reading order makes sense without styling; no orientation is forced | important |
| 1.3.5 | Fields about the person carry their purpose, so they can be filled in automatically | important |

## Operable

| SC | Check | Weight |
|----|-------|--------|
| 2.1.1 | Everything works with the keyboard alone | critical |
| 2.1.2 | Focus can always leave a component | critical |
| 2.4.7 | The focused element is visibly marked | critical |
| 2.4.3 | Focus order follows the meaning of the page | critical |
| 2.4.11 | The focused element is not completely hidden by a sticky bar or an overlay | important |
| 2.4.1, 2.4.2, 2.4.6 | Repeated blocks can be skipped; page titles, headings and labels describe their content | important |
| 2.4.4, 2.4.5 | A link makes sense in its context; a page can be found in more than one way | important |
| 2.2.1 | A time limit can be turned off, adjusted or extended | important |
| 2.2.2, 2.3.1 | Moving or updating content can be paused; nothing flashes more than three times in a second | important |
| 2.5.1, 2.5.7 | Multipoint and path gestures, and dragging, have a single-pointer alternative | important |
| 2.5.2, 2.5.3 | An action fires on release and can be aborted; the accessible name contains the visible label | important |
| 2.5.8 | Targets are at least 24 by 24 CSS px, or have enough space around them | important |

## Understandable

| SC | Check | Weight |
|----|-------|--------|
| 3.3.1 | An input error is identified in text, at its field | critical |
| 3.3.2 | Every field has a label, and instructions where the format is not obvious | critical |
| 3.1.1, 3.1.2 | The language of the page, and of passages in another language, is set | important |
| 3.2.1, 3.2.2 | Focusing a field or changing a value does not cause a surprising change of context | important |
| 3.2.3, 3.2.4, 3.2.6 | Navigation, naming and the place of help are the same on every page | important |
| 3.3.3, 3.3.4 | An error comes with a suggestion; legal, financial and data-changing submissions can be reversed, checked or confirmed | important |
| 3.3.7 | Information already given in this process is filled in or can be selected, not typed again | important |
| 3.3.8 | Signing in needs no memory or puzzle test without an alternative; pasting and password managers work | critical when it stops sign-in, else important |

## Robust

| SC | Check | Weight |
|----|-------|--------|
| 4.1.2 | Every control exposes its name, role, state and value | critical |
| 4.1.3 | Results, errors and progress that appear without a focus change are announced | important |
| 1.3.1, 2.4.1 | Landmarks (main, navigation, search) mark the regions of the page | important |

WCAG 2.2 removed 4.1.1 Parsing. Do not report it. New in 2.2, so older checklists and tools miss them: 2.4.11, 2.5.7, 2.5.8, 3.2.6, 3.3.7, 3.3.8.

## How to test

| Method | Finds | Does not find |
|--------|-------|---------------|
| axe, through the workbench addon ([workbench.md](workbench.md)) or in browser tests | Missing names and labels, wrong roles, much of the contrast | Whether a name makes sense; focus order; most of the criteria |
| `skills/s-ux/scripts/contrast.py` | Contrast of one color pair in each state and theme | Text over images or gradients: measure the worst spot |
| Keyboard only: Tab, Shift+Tab, Enter, Space, arrows, Escape | 2.1.x, 2.4.x, focus after dialogs | What is announced |
| Screen reader: VoiceOver, NVDA or TalkBack, on the primary task | Names, announcements, reading order | Visual problems |
| Browser zoom to 400% at a window 1280 CSS px wide | 1.4.10 and cut-off content | — |

For contrast, take the computed colors of the rendered element, not the token names. Blend transparent colors with what is behind them first; the script rejects alpha.

Prefer native elements over ARIA. For a custom widget, compare with the matching pattern of the WAI-ARIA Authoring Practices.

## Done when

- Every critical row has a result, with the method that produced it
- Automated tools and at least the keyboard run are done, or marked `not run`
- Findings cite the SC number
