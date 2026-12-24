# feature-flags

**Owner:** How a flag, a kill switch and a change in steps are written in code.

**Load when:** The change is behind a flag or needs a kill switch, or it changes a contract, a schema or an event that old and new versions share.

**Does not:** Say when a flag or a kill switch is needed, or what it has to prove (`skills/rr-planner/refs/guardrails.md`). Choose a flag tool.

## Flag

- **Use what the repo has.** Nothing there → the smallest thing that answers without a deploy, and only when the task asks for it (`skills/rr-planner/refs/foundation.md` § Parts).
- **Ask in one place.** The flag's name is in one file, behind a function that says what it means. The rest of the code gets the answer passed in.
- **Ask where the ways part:** at the route, the handler or the entry of the component, not in every function below it.
- **Off by default.** Off is the old behavior, unchanged.
- **The flag service does not answer** → a defined result: the last known answer, else the default of the flag. No waiting for it, and no error for the person.
- **The same answer for one person during one flow.** Ask once at the start and keep the answer, or use a stable key. A person whose flag changes in the middle must not end up between the two ways.
- **Client and server both depend on it** → the server decides and tells the client. Hiding a button does not switch off its endpoint.
- **Not a permission.** A flag does not decide who may see data.

```ts
// flags.ts: the only file that knows the name
export const guestCheckoutOn = (sessionId: string): boolean =>
  flags.isOn('guest-checkout', { key: sessionId, fallback: false })
```

**Test both sides:** off, the old behavior is unchanged; on, the new one runs. A test sets the flag itself and does not rely on the default.

**Remove it** in the task that is planned for that (`skills/rr-planner/refs/guardrails.md` § Rollout), together with the old way and its tests. Until then nothing else may use the same flag.

## Kill switch

The flag, when turning it off is enough. A change that is live already gets a small switch of its own, which is on by default.

- It stops new work at once. What happens to people and jobs in the middle is written in **Guardrails** of the task: build that, not only the `if`.
- It works when the thing it switches off is broken. It does not depend on the same service, queue or page.
- Log each change of state once, with who changed it when the tool knows that.

## Expand, migrate, contract

For everything that old and new versions use at the same time: a database schema, an API, a message, a stored file, an event. Each step is a deploy of its own, and each one but the last can be undone alone.

| Step | Do | Go on when |
|------|----|------------|
| **Expand** | Add the new form next to the old one. New fields are optional. Write both, read the old one | Every running version can live with both |
| **Migrate** | Fill in old data, in batches that can be stopped and run again. Then read the new one, still write both | No reader of the old form is left. Measure it, do not assume it |
| **Stop writing** | Write only the new form. The old one still exists, unused | No running version writes the old form |
| **Contract** | Remove the old form | — |

- A rename is an add and a remove. Never do both in one deploy.
- Contract cannot be undone by a revert. It is never in the same deploy as the step before it: a version that still writes the old form would fail. Both wait for the end of the rollout.
- An event changes in `metrics.yaml` first (`rr-requirements --measure`). While both names are sent, the KPI must not count them twice.

## Done when

- The name of the flag is in one file, and both answers are tested
- With the flag service down, the person gets the defined result
- The version that runs now works with what this change writes, and this change reads what that version wrote
