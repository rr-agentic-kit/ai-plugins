# Cover letter judgment rubric

Agent-scored **0–2** per dimension. Static ids come from `scripts/evaluate_static.py` — do not manually rescore static rows as judgment.

## Scale

| Score | Anchor |
|-------|--------|
| **0** | Missing or generic; could apply to any company; HM would skim past |
| **1** | Present but weak, vague, or partly boilerplate; some tailoring |
| **2** | Specific, credible, posting-aware; would survive skeptical HM read |

## Dimensions

| Id | Dimension | Score 2 requires |
|----|-----------|------------------|
| `j.read_posting` | Read the posting | Names real requirements or problems from JD, not keyword spray |
| `j.tailored` | Tailored | Company + role specific; no interchangeable template body |
| `j.goal` | Understands goal | States what hire should deliver in team's language |
| `j.complexity` | Understands complexity | Shows scope (scale, constraints, cross-team) matching level |
| `j.initiative` | Shows initiative | CV-invisible motivation or proactive angle |
| `j.experience` | Relevant experience | Proof points map to JD with checkable outcomes |
| `j.clarity` | Clarity / structure | 4-block flow readable; no wall of hype |

## Floors (improve stop)

- **FAIL** if any dimension is **0**
- **Improve continue** if any dimension is **1** after opportunities applied (optional polish)
- **PASS** judgment when all dimensions **≥ 1** and majority of proof dimensions (`j.experience`, `j.tailored`, `j.read_posting`) are **2**

## Extra probes (narrative, not scored)

- **Weakest sentence:** One sentence HM would challenge first
- **Interview probe:** One question an interviewer would ask from the letter
- **AI-generic tells:** Template rhythm, banned phrases missed by static, hedging
- **Fact-support spot-check:** When resume supplied, one claim ↔ resume line table sample

## Map FAIL narrative

| Smell | Likely dimension |
|-------|------------------|
| Could swap company name only | `j.tailored` |
| Lists skills without outcomes | `j.experience` |
| Ignores JD problems | `j.read_posting`, `j.goal` |
| Reads like LLM template | `j.clarity`, `j.tailored` |