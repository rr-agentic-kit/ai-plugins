# req-smell

**Owner:** Linguistic anti-patterns checklist for requirements and WWAS AC before slice freeze.

**Load when:** `exit-gates` todo; pre-freeze gate; challenge targeting AC.

**Layer:** Smells tier — always-on, fast, inline/gate table. **Not** `--challenge` (`refs/planning/challenge-layers.md`). Freeze bar (smell-clean ≠ freeze-ready): [execute-handoff.md](execute-handoff.md).

**Does not:** Replace product judgment. Does not author test code. Fail freeze until cleaned or explicit hold. Does not satisfy standard challenge for freeze-suggest.

## WWAS shape (required)

Acceptance = **Why** / **What** / observable **Acceptance** — product pass/fail. No sprint-sizing language.

## Smell checklist (fail until fixed or hold)

| Smell | Fail example | Clean direction |
|-------|--------------|-----------------|
| Vague verbs | “support”, “handle”, “enable”, “seamless” | Observable action + outcome |
| Loopholes | “as appropriate”, “where possible”, “etc.” | Closed condition or explicit non-goal |
| Passive voice | “errors are handled” | Who/what system does what |
| Open-ended lists | “including but not limited to…” | Finite enumerated set or deferred status |
| Incomplete conditionals | “If X…” with no else / timeout | Full branch or non-goal |
| Unobservable AC | “user is happy” | Measurable or inspectable signal |
| Mechanism-as-AC | “use Redis lock”, “mode 0600”, “over TLS 1.3”, “env var X”, “sha256” | Name the **property**, not the technology: “locked”, “private to the owner”, “secure in transit”, “not visible to the agent”. Protocol, algorithm, file mode, env/field names, ports, versions → backlog, or the delta/ADR when decided |
| Sprint ceremony | “fits in one sprint” | Slice / phase language only |

## Altitude rule (PRD text)

PRD leaves, stories and AC say *what* and *how well* (secure, private, recoverable, within N seconds), never *with what* (SSL/SSH, AES, Redis, file modes, env var or header names, library names). A technology name is allowed only when the business case or an external party fixes it as a requirement; then cite that source. Fix by rewording to the property and moving the technology to the delta or ADR when it is decided, else to the backlog ([altitude-router.md](altitude-router.md)). Do not keep it as a finding.

## Gate behavior

1. Scan selected requirement leaves + AC for the slice.
2. Any smell → block freeze **or** record explicit `hold` assumption with user confirm.
3. Challenge may re-run this checklist ([challenge-method.md](challenge-method.md)) — that is a separate layer.

## Done-when

- Zero open smells on freeze candidates, or documented holds
- WWAS shape present on freeze-bound AC
- Caller does **not** treat smell-clean as standard challenge clear — freeze bar SoT [execute-handoff.md](execute-handoff.md)
