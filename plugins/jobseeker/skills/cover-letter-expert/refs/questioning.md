# Questioning

Intake Q&A. **Never block** on nice-to-haves; do ask before drafting when evidence gaps remain.

## Delivery channels

**Length / channel SoT** for this skill. Required for **generate** before requirement extraction. Other refs link here — do not restate bands.

| Channel | When | Output shape |
|---------|------|----------------|
| **FULL** | SMB/mid-size; HM likely reads; posting invites letter; referral follow-up with room for narrative | **150–300 words**; 4-block prose per `reference/structure.md` |
| **SHORT** | Recruiter-sourced; tight timeline; "brief note" in posting; warm intro where brevity wins | 2–3 sentences; static band **40–100 words** |
| **SKIP** | Big-tech portal with no cover field; posting says not to include; duplicate channel adds no signal | Recommend skip; offer 1-sentence rationale for user records |

**Coach divergence:** `resume-expert` Gate 6 tailored cover remains **250–350** until unified later — not this skill's band.

AskQuestion when signals conflict. Text-mode equivalent:

1. Full letter (recommended for HM-read roles)
2. Short note (2–3 sentences)
3. Skip cover (posting does not need one)

Record chosen channel in the session; static script uses `--channel`.

## Required by action

### generate

| Field | Required | Notes |
|-------|----------|-------|
| Resume | Yes | Path, paste, or `opportunities/{opp}/resume.md` / `key-artifacts/{variant}-resume.md` under `base_dir` |
| JD / role description | Yes | Path, paste, URL, or `opportunities/{opp}/position-details.md` |
| Company name | Yes | For opening + static token check |
| Role title | Yes | For opening + static token check |
| Existing letter | No | Only if rewriting in-session |
| `voice_sample` | No | Short writing sample for tone pass |
| `extra_facts` | No | Interview-defensible facts not on resume |
| Company notes | No | Product/stack/initiative research user supplies |

### evaluate

| Field | Required |
|-------|----------|
| Letter body | Yes |
| JD / role | Recommended (judgment + token checks) |
| Resume | Recommended (fact-support spot-check) |

### improve

Same as evaluate, plus: confirm user wants apply rewrites (unless `--auto`).

## Gap questions (generate)

After requirement → evidence mapping, ask **≤5** targeted questions for `partial` or `none` matches. Examples:

- Which system owned the latency win cited in the JD?
- Can you name the team size for the platform migration bullet?
- JD asks for X — closest adjacent experience?

**Do not draft** until user answers or explicitly waives gap closure.

## Optional write

If user wants a file: read `global.base_dir` from the shared settings (`refs/shared/settings-schema.md`; missing → `--setup`), then confirm `opportunities/{opp}/cover-letter.md`. The user exports the PDF beside it; sending creates frozen `cover-letter.sent-{date}.*` copies (`refs/shared/lifecycle.md` Send flow). Role-level base letters go to `key-artifacts/{variant}-cover-letter.md`. Otherwise deliver in chat.