# humanizer

Drafts and rewrites prose that people read, removing common AI tells (structure, wording, register). One skill: `humanizer:humanizer`.

## Install

Add the `ai-plugins` marketplace (see the repository README), then:

```text
/plugin install humanizer@ai-plugins
```

In Cursor, install `humanizer` from the same marketplace.

## Use

Agents can invoke the skill on their own when they write human-read text to a file. That relies on the skill description, so it is best-effort and not enforced by a hook. To force it, ask for it by name.

The `rrraw` plugin requires this plugin for its prose gates.

## Details

- Design notes: [`skills/humanizer/README.md`](skills/humanizer/README.md)
- Helper CLI (Python, stdlib only): [`skills/humanizer/scripts/README.md`](skills/humanizer/scripts/README.md)
