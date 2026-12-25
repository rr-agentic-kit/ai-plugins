# nature-expectation-packs

**Owner:** Plan-only **reflective method** — given capabilities + `domain_context`, derive what this kind of system usually owes and turn it into proposed defaults. Method SoT lives here only.

**Load when:** Interview / capability naming ([plan-interview.md](plan-interview.md)); nature reflection after capabilities or `domain_context` signal product class (auth, identity, tenancy, ops-altitude, siblings). Challenge probes reflection owed vs landed ([challenge-method.md](challenge-method.md)).

**Does not:** Act as a mandatory Plan checklist or closed catalog. Does not name vendor IdP products. Does not invent Execute ops runbooks. Does not produce a list of questions.

## Relevance gate

Caching / logging / audit / metrics / recover / verify / IdP / … are **not** required on every Plan. Each **may** be owed when nature/capability signals make it load-bearing. Reflection decides in/out; silence without judgment fails. Do **not** dump a universal checklist; do **not** force-fit every example family into every PRD.

## Procedure

1. **Name nature surface(s)** in play from capabilities + `domain_context` (and which clearly are not). **Done when:** each capability has its surfaces or “none”.
2. **Derive** which expectations apply **for this project** — and which explicitly do not (non-goal, with a reason when it is debatable). **Done when:** each surface has its list.
3. **Tag** each with layer and class ([altitude-router.md](altitude-router.md)).
4. **Propose a default** for each and land it:
   - Clearly owed, and nobody would choose otherwise → write the requirement or AC.
   - A choice → entry in `docs/rr/decisions.yaml` with class, `due`, decider and default. Requirements layer: `owner_skill: rr-requirements`, and the requirement is written on the default. Other layers: per the router.

   **Done when:** every expectation from step 2 is a requirement, a backlog entry or a non-goal.
5. Only the entries for which the ask rule holds go into an interview round. The rest appear in its list of assumed defaults.

Do **not** wait for a founder process dump. Do **not** “fire matching packs from a table.”

## Example families (illustrative only — not SoT, not mandatory)

### Access / identity

Typical expectations: recover, verify, IdP/SSO, B2B tenant access, mailbox OAuth, and failure states (empty, denied, expired, mismatch). Keep axes separate:

`invite` ≠ `register-tenant` ≠ `session login` ≠ `IdP SSO` ≠ `mailbox OAuth`

| Expectation | Proposed default | Class · due · decider | Lands as |
|-------------|------------------|-----------------------|----------|
| Who may create an account | Invite only | `structural` · `H0` · `user` | Asked: the ask rule holds |
| Recover access without support | Yes, by email | `structural` · `H2` · `user` | Assumed default + requirement |
| Invites expire | Yes, after 7 days | `parametric` · `H1` · `agent` | AC for the expired state; the 7 days is an assumed default |
| Company single sign-on | Not before go-live | `structural` · `H3` · `user` | Assumed default + non-goal of the slice |
| How sessions are stored | Follow the repo pattern | `structural` · `H0` · `tech-lead` | Backlog for the How phase, `open` |

Placement: [domain-routing.md](domain-routing.md) **Example — Access / identity axes**.

### Cross-cutting / ops-altitude at Plan

Caching, logging, audit trail, metrics/observability, and siblings of that class — **in** when the bet’s nature implies them (multi-tenant, regulated, high-churn reads, etc.); **out** when nature does not. The PRD holds the outcome (“an admin can see who changed what”); how it is built goes to the backlog.

## Done-when

- Every derived expectation is a requirement, a backlog entry (class, due, decider, default) or a stated non-goal
- No silent axis conflation across invite / register-tenant / login / IdP / mailbox OAuth when those axes are in play
- Silent omission / waiting-for-dump / blind checklist dump all fail
- **Freeze enforcement:** an in-scope expectation that is none of the three → Fail freeze ([execute-handoff.md](execute-handoff.md))
