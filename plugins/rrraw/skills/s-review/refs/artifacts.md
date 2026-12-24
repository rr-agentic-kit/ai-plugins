# Review artifacts

**Purpose:** Sole path + filename + body-template index for **s-review** runs. Nested skills and severity refs **point here**; do not invent a second path table.

**Disk write contract:** Mint **`runId`** once. Every lane uses the same **`REVIEW_DIR`**. `mkdir -p` via Shell; persist markdown with Write. Paths are at the **repository root** of the project under review.

## Run id

**Format:** `yyyymmdd-NN` — local calendar date + zero-padded daily counter starting at `01`. No hour/minute.

**Mint helper (stdout → value only)** — same recipe style as `s-refactor/refs/artifacts.md`; do not list directories into context for the LLM to max-scan:

```bash
TODAY="$(date +%Y%m%d)"
LAST="$(ls -d .ai/review/${TODAY}-* 2>/dev/null | sed 's/.*-//' | sort -n | tail -1)"
NN="$(printf '%02d' $(( ${LAST:-0} + 1 )))"
RUN_ID="${TODAY}-${NN}"
mkdir -p ".ai/review/${RUN_ID}"
printf '%s\n' "${RUN_ID}"   # runId stem only
```

Set **`RUN_ID`** to the printed stem; **`REVIEW_DIR`** = `.ai/review/${RUN_ID}/`.

## Scratch vs terminal

| Layer | Path | Role |
|-------|------|------|
| **Scratch** | `.ai/review/{runId}/` | Brief, assess, challenge, fixing-plan, in-run `report.md` — always |
| **Task terminal** | `docs/rr/tasks/{slice_id}/{NNNN}-{step}.review.md` | Orchestrate review when parent supplies `slice_id` + `{NNNN}` + step cursor — **Write** after endless success (same body skeleton as `report.md`) |
| **Handoff terminal** | `REVIEW_DIR/report.md` | Explicit `--review` **without** task/step cursor — keep scratch report as the announce path |

Optional Steps pointer on `{NNNN}.md`: `→ review: \`{NNNN}-{step}.review.md\``.

## Layout (scratch)

| Rule | Value |
|------|--------|
| Root | `.ai/review/{runId}/` |
| `REVIEW_DIR` | Alias for `.ai/review/{runId}/` |
| Lane dirs | **None** — all files flat under the run dir |
| Filename | Locked type stem only — **do not** embed `runId` or short-branch |
| Multi-chunk | Suffix assess (and its challenge sidecar) with chunk slug (`/` → `--`) |
| Endless | Suffix assess (and challenge) with epoch: `code-assess-e{n}.md` / `code-assess-e{n}-challenge.md` (`n` = 1-based epoch). Multi-chunk + endless: `code-assess-e{n}-<chunk>.md`. Scratch `report.md` overwritten each epoch |

```
.ai/review/{runId}/
  brief.md
  code-assess.md                 # multi-chunk: code-assess-<chunk>.md
  test-assess.md                 # multi-chunk: test-assess-<chunk>.md
  security-audit.md              # multi-chunk: security-audit-<chunk>.md
  ux-assess.md                   # never per chunk
  code-assess-e1.md              # endless epoch stems (e{n}); non-endless uses unsuffixed
  fixing-plan.md                 # when outcome=fix and scope is large
  report.md                      # scratch merge; overwritten each endless epoch
  scope-preflight.json           # ci only; json exception to *.md
  change-context.json            # scope MR; change_context.py review --out (json exception)
  code-assess-challenge.md       # {assess-stem}-challenge.md
  test-assess-challenge.md
  security-audit-challenge.md
  ux-assess-challenge.md
```

## Path + filename matrix

| Artifact | Filename / path | Body template |
|----------|-----------------|---------------|
| Scratch merged report | `REVIEW_DIR/report.md` | Skeleton below |
| Task terminal (orchestrate) | `docs/rr/tasks/{slice_id}/{NNNN}-{step}.review.md` | Same skeleton as `report.md` |
| CI preflight | `scope-preflight.json` | **s-ci** envelope — point only; schema owned by s-ci |
| Brief | `brief.md` | [brief-output.md](brief-output.md) |
| Code assess | `code-assess.md` | Skeleton below — CP emit + [`architecture.md`](../../s-coder/refs/architecture.md) `## Architecture` |
| Test assess | `test-assess.md` | [`s-tester/refs/report-template.md`](../../s-tester/refs/report-template.md) |
| Security | `security-audit.md` | [`s-security/SKILL.md`](../../s-security/SKILL.md) §Output format |
| UX assess | `ux-assess.md` (endless: `ux-assess-e{n}.md`, only for epochs that ran it) | The report of **s-ux**, unchanged: `skills/s-ux/refs/dogfood-bar.md` § Report |
| Fix plan | `fixing-plan.md` | Skeleton in [fix-routing.md](fix-routing.md) |
| Challenge | `{assess-stem}-challenge.md` | Table in [severity-triage.md](severity-triage.md) |

Multi-chunk examples: `code-assess-src--foo.md` + `code-assess-src--foo-challenge.md`.

Endless examples: `code-assess-e2.md` + `code-assess-e2-challenge.md`; multi-chunk: `code-assess-e2-src--foo.md` + `code-assess-e2-src--foo-challenge.md`.

## Body skeletons

### `report.md` / `{NNNN}-{step}.review.md` — lean emit + render

Do **not** paste the markdown skeleton by hand each epoch. Emit lean JSON matching [templates/reports/review-report.schema.json](templates/reports/review-report.schema.json) (Read schema only; never Read `*.md.j2`), then:

```bash
python3 skills/s-review/scripts/render_review_report.py --in <findings.json> --out <report.md>
```

Exit **2** → fix lean JSON from stderr; re-run. Fill `lanes.code|test|security` with keep-row summaries or links to assess stems; a lane that was not selected gets `not selected`. Set `lanes.ux` only when `ux` was in the lanes: the verdict of **s-ux** as it is, the kept rows, the listed Majors, what is outside the diff, and last the `not checked:` line ([ux-lane.md](ux-lane.md) § Result). Set `fix_plan` only when `fixing-plan.md` exists.

### `code-assess.md`

CP finding table first, then mandatory architecture section (full AR rules: [`architecture.md`](../../s-coder/refs/architecture.md)):

```markdown
# Code assess

| # | Severity | Rule ID | Location | Issue | Evidence |
|---|----------|---------|----------|-------|----------|

## Architecture
Result: PASS | ISSUES | NOT_APPLICABLE
| ID | severity | target | issue | evidence | recommendation |
```

### `fixing-plan.md`

See [fix-routing.md](fix-routing.md) — checkbox states `- [ ]` / `- [executed]` / `- [verified]` only. No `trp-*` stems.

### Challenge sidecar

Locked filename: **`{assess-stem}-challenge.md`** in the same `REVIEW_DIR` (e.g. `code-assess-challenge.md`). Body = Challenge table in [severity-triage.md](severity-triage.md).

## `.gitignore` (consumer repos)

Recommended: ignore `.ai/` (or at least `.ai/review/` and `.ai/ci/`) for local-only AI output. Task terminals under `docs/rr/tasks/` are durable — do **not** gitignore them.

## Related

- Params: [params.md](params.md)
- Endless: [endless.md](endless.md)
- Brief: [brief-output.md](brief-output.md)
- Fix routing: [fix-routing.md](fix-routing.md)
- Challenge: [severity-triage.md](severity-triage.md)
- UX lane: [ux-lane.md](ux-lane.md)
