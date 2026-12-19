# Questioning

Intake Q&A. Never block on nice-to-haves. One question at a time.

## Delivery channels

SoT for how choices reach the user in this skill.

1. Enumerable (2–4 options): AskQuestion, one per turn.
2. Tool missing, rejected, or failed: ask the same options as numbered prose and wait. Do not say the tool is unavailable; do not stall.
3. Open answers (names, lists, free text): plain text.

## Required by action

### `--setup`

Fields and defaults: `refs/shared/setup.md`. Skill-specific asks:

| Field | Required | Notes |
|-------|----------|-------|
| Countries | Yes | At least one; drives board research |
| Roles | Yes | At least one title; seniority default from resume when seeded |
| Companies | No | Named, criteria, or none |
| Board approvals | Yes | User approves each researched board before it is added |
| Browser opt-in | No | Per login-walled site; default none |

### `--search`

| Field | Required | Notes |
|-------|----------|-------|
| Settings | Yes | Missing → setup first |
| Scope override | No | Subset of countries / roles / sites for this run |
| `search-resume` choice | When a status file exists | `refs/search-status.md` |

## Gates

| Gate id | Options | When |
|---------|---------|------|
| `search-resume` | Continue / Re-search / Start over | Status file exists |
| `site-approve` | Add / Skip, per researched board; above 4 candidates, one multi-select per evidence tier | Setup research |
| `browser-optin` | Use browser for this site / Manual links only | Login-walled enabled site without opt-in |
| `diff-confirm` | Apply / Edit / Cancel | Every settings write |
| `shortlist` | Shortlist / Reject / Later, per result | After the ranked table |
