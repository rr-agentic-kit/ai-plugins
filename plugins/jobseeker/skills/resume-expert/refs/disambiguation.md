# Disambiguation

Load at intake. Detect starting state, workflow intent, and role variant before routing.

## Starting state detection

Ask or infer from user message and attached files:

| State | Signals | Route |
|-------|---------|-------|
| **Existing resume** | User pastes or points to a formatted resume file | `master-resume.md` → branch `existing` |
| **Raw notes** | LinkedIn export, bullet fragments, project notes, no resume structure | `master-resume.md` → branch `raw` |
| **Existing, external source** | Link or file the skill cannot paste-read (claude.ai artifact or canvas, Google Doc, PDF) | `master-resume.md` → branch `existing`, step `master-import-source` first |
| **Blank** | No career artifacts; user wants to build from scratch | `master-resume.md` → branch `blank` |

**Detection order:**

1. User explicitly states state → use it
2. `{base_dir}/key-artifacts/master-resume.md` exists → likely has master; check intent
3. User pastes structured resume content → `existing`
4. User pastes unstructured career text → `raw`
5. None of the above → `blank`

If ambiguous between existing and raw, one AskQuestion: "Do you have a formatted resume to expand, or raw notes to structure first?"

## Workflow intent detection

| Intent signals | Workflow |
|----------------|----------|
| "master resume", "build resume", "expand resume", "career file" | `master-resume.md` |
| "tailor resume", "adapt for", JD pasted with resume context | `tailor-resume.md` |
| "cover letter components", "master cover", "cover blocks" | `master-cover.md` |
| "tailor cover", "write cover letter for" | `tailor-cover.md` |
| "full application", "apply to", both resume + cover | `full-application.md` |

If multiple intents, prefer the prerequisite path first (master before tailor).

## Role variant classification

**Required before tailor-resume and tailor-cover.** Lock one variant; do not proceed without it.

**Variant set.** The four below are defaults. When the user declares their own (settings `resume.variants` or `search.roles[].variant_slug`, or stated in chat), use that set instead: keyword taxonomy = the closest default below, stated once; none close → Universal SWE.
**No-evidence variant (stop-rule).** The user says they lack experience for a variant, or the master has no evidence for it → do not draft or offer it; record one line `No <variant> variant: no experience (confirmed <date>)` in the master and continue.

| Variant | When to use | JD signals |
|---------|-------------|------------|
| **staff-swe** | Platform, system design, staff/principal SWE | Microservices, API design, technical leadership, SLOs |
| **ai-engineer** | Production LLM, RAG, agents | RAG, LLM, prompt engineering, evals, LangChain |
| **ml-engineer** | Model serving, MLOps, pipelines | PyTorch, feature stores, drift, A/B testing, Kubeflow |
| **hybrid** | Staff + AI platform, AI infra | LLM platform, inference cost, multi-team enablement |

**Rules:**

- AI Engineer ≠ ML Engineer — center of gravity must match JD
- Hybrid only when JD explicitly spans platform + production AI
- If JD is ambiguous, AskQuestion with the four variants above
- Record locked variant in session; reference `reference/keyword-taxonomies.md` for that variant

## Prerequisite checks

| Target workflow | Requires |
|-----------------|----------|
| `tailor-resume.md` | `key-artifacts/master-resume.md` or a role resume (or user-provided master) |
| `master-cover.md` | Master resume (recommended; can build in parallel if resume in progress) |
| `tailor-cover.md` | Tailored resume + `key-artifacts/master-cover-letter.md` + JD |
| `full-application.md` | Master resume + JD |

Missing prerequisite → route to prerequisite workflow; state what's missing and why.

## Default assumptions

- Audience: senior+ (8+ years) tech
- Output language: English
- Base directory: `global.base_dir` from the shared settings file (`file-paths.md`; setup if missing)
- Tailored resume length: 2 pages
- Cover letter length: 250–350 words
- Non-dramatic tone unless user requests otherwise
