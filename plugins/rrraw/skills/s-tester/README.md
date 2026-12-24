# s-tester

The test lane of **rr-builder**: it assesses, writes, fixes and migrates tests, and finds out why some are flaky.

## Why

Each kind of test work needs the same route every time, through `refs/executors/*`, and a look at every file in scope in each epoch. It is done when status and findings match the contract of the action, and the checks that run the tests pass.

## What

A script (`scripts/resolve_input.py`) turns the test flags into one payload. The skill then hands the work to one phase agent or a chain of them, and formats the result (`scripts/render_tester_report.py` for md). The skill owns the routing and the epoch loops; each agent does one phase. Helpers: `scripts/README.md`.

**Out of scope:** production design (**s-coder**); OWASP (**s-security**); running a whole review (**s-review**).

## When

### Use when

- `--init`, `--assess`, `--complete-missing-tests`, `--fix-broken-tests`, `--migrate-tests`, `--diagnose-flaky`, or other primary test flags via **rr-builder** `--tester`
- The test lane of **s-review**; the **plan** stage of the builder (knowledge only) and its **build** stage (full skill, with s-coder)

### Avoid when

- You only want production code standards → **s-coder**
- OWASP / secrets audit → **s-security**
- You want to raise coverage over many epochs → **s-test-endless**
- You only want to post to an MR → **s-ci** after **s-review** `--ci`

## Philosophy

- **A test has to fail when the behavior it protects breaks.** That is checked (oracle validation).
- **What cannot be tested is excluded.** Files with only types, generated files and barrel files get a coverage exclusion.
- **Deterministic.** The same input gives the same scope, order and route.
- **Every file, every epoch.** What is left when the epochs run out makes the result `partial`.

## UX

### Invoke

Through **rr-builder** `--tester` with its test flags, through the test lane of **s-review**, or **read** by the builder in its plan and build stages.

### Intake

Flags become one payload per `refs/input-resolution.md`, which also has the table of conflicts.

### Clarify

When the main action is unclear, it asks once, as text when there is no question tool. Conflicting flags stop the run with an error. It never picks a second action by itself.

### Output

Results in the format of `refs/output-formats.md`. For md, lean JSON goes through the render script.

### Close

It does not report completion while the tests or the oracle check fail. What is left over after the last epoch is reported as `partial`.

## Constraints

- Exactly one main action; `--init` goes with no other
- Defaults: `--scope diff`, `--target auto`, `--output md`, `--max-epochs 3`
- Executor paths: `skills/s-tester/refs/executors/*`; spawn via `generalPurpose` + `refs/agent-index.md`
- Model-invocable: the agent may load it itself, a parent reads it, or you call it

## Notes

Language refs load on demand: `refs/java-test.md`, `python-test.md`, `rust-test.md`, `react-test.md`, `vue-test.md`, `playwright.md`. Fidelity/guard probes: `refs/production-fidelity.md`, `refs/guard-predicates.md` (on-demand). Product events and workbench stories: `refs/emit-tests.md`, `refs/story-tests.md` (on-demand). Helpers under `skills/s-tester/scripts/`.
