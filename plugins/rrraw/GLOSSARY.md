# Glossary

| Term | Meaning (this plugin) | Not confused with | Notes |
|------|----------------------|-------------------|-------|
| freeze | Lock a cascade stem or slice as authoritative for handoff | Git freeze / feature freeze ceremony | Discover freeze; Plan slice freeze |
| slice | Buildable Plan kernel (`docs/rr/slices/{slice_id}/slice.yaml`) selected for execute | Arbitrary backlog cut / sprint | Pin-complete; prepare then fused code+test |
| spine | Standing **constitution** INDEX (Bind/Prevent/Rule) across features; not fat architecture | Spinal column metaphor; tech ADR catalog | Prefer “constitution”; architecture = tech ADRs only |
| area | Artifact directory of a track: `business`, `requirements` or `solution` | Workflow phase (Discover, Plan) | Named by artifact, not by the skill that writes it; machine state in its `_state/` |
| constitution | Always-load standing law (brief + invariant INDEX) | Legal constitution metaphor only | `docs/rr/{track}/solution/constitution.md` |
| decision-lite | Shared Context/Decision/Consequences/Rejections shape | Full ADR ceremony | Product deltas use `DEC-n`; tech uses `ADR-n` |
| context budget | tiktoken soft/hard tiers + detect/optimize for Plan docs | Character count / `wc` | [context-budget.md](skills/rr-requirements/refs/context-budget.md); soft≥5k hard≥8k |
| cascade | Ordered ES→MRD→BRD (Discover) or Plan level cycle | Waterfall process | Level todos + compose/humanize |
| challenge | Adversarial review via Task agent — **standard** or **deep** layer | Casual disagreement; smells; auto-reflection; **s-review Challenge gate** | `--challenge` / `--challenge deep`; [challenge-layers.md](refs/planning/challenge-layers.md) |
| Challenge (review) | s-review gate that re-triages assess rows before report/fix/ci; consumers use **keep** only | Discover `--challenge` / challenge-layers | Persist `{assess-stem}-challenge.md` under `.ai/review/<runId>/` (scratch); unchallenged challengeable rows stop the report |
| intake (pipeline) | Shared situate→docs→challenge/impact→select→task create→task detail→code walk | Casual “intake interview”; CI pipeline-fix intake | [intake.md](refs/planning/intake.md); `--intake` on rr-requirements/rr-builder |
| feature (builder) | Planned post-pipeline `--feature`: mint/detail + run to task-validate after stages 2–4 PASS (rr) or collapsed non_rr | Plan-stage feature-branch; product Feature; `--slice`; `--adhoc` urgency | [feature.md](skills/rr-builder/refs/feature.md); SoT for mint/run; hard stop — no slice-validate |
| adhoc (builder) | Urgent/unplanned `--adhoc`: thin wrap over feature runner; same gates; one-session bias | Plan-stage feature-branch; product Feature; `--slice`; planned `--feature` | [adhoc.md](skills/rr-builder/refs/adhoc.md); urgency ≠ skip; hard stop — no slice-validate |
| peer SKILL invoke | Cross-skill work via Task or Read peer `SKILL.md` + purpose; peer Procedure owns its refs | Loading sibling `refs/*` to do the peer’s job; builder thin-Plan absorb | Shared `refs/planning/intake.md` OK for both |
| cohesion / challenge-before-code | Stage 3: new PRD/delta must cohere with Discover parents + constitution/ADR before mint/code | Smell-clean alone; silent skip | Blocks builder code; rr-requirements owns challenge path via peer SKILL |
| lane | rr-builder handoff class: `prepare` \| `coder` \| `tester` \| `security` \| `review` | Git branch lane; review assess pass (`code`/`test`/`security`) | Nested skill under explicit flag; not orchestrate stage; not `--feature`/`--adhoc`/`--intake` |
| prepare | Builder tech plan: execute-slice → `docs/rr/tasks/` + lazy tech ADRs | Product Plan / rr-requirements; implement (s-coder) | Nested under rr-builder; stop after L3; also orchestrate **prepare** stage |
| orchestrate | Builder advances slice pipeline (prepare→…→optional ship→pr-validate→delivered) under drive×scope | Handoff (one nested skill then stop); **feature**/**adhoc** (mint + task-only after gates); **intake** (pipeline walk) | Dual-mode invariant with handoff; default `auto` × `step` |
| scope (builder) | Orchestrate advance bound: `next` \| `step` \| `task` \| `slice` | Git scope / review `--scope MR` | Stop boundaries in [slice-pipeline.md](skills/rr-builder/refs/slice-pipeline.md); `--full` retired → `--slice` |
| handoff | Builder loads one nested skill on `--prepare`/`--coder`/`--tester`/`--security`/`--review` and stops | Orchestrate / drive×scope pipeline advance | No silent re-entry to orchestrate in the same run; drive/scope ignored |
| handoff (main) | rr-main: confirm target skill + purpose, then peer SKILL invoke; rr-main stops owning the turn | Builder lane handoff; silent peer run | AskQuestion (text fallback); never silent-build |
| orient | rr-main: brief plugin pitch + role cheat sheets | Ambient exploration without invoke; Discover “explore” | Bare invoke / `--help` / “what is this” |
| task-step | Ordered implementer step inside a prepare task’s **Steps** | Full capability atom / prepare task; **isolated step run** (the outer spawn loop) | Pipeline: plan→build→refactor→review→validate⇄ship → pr-validate (when tip pushed) per step |
| isolated step run | `auto` × `task`\|`slice` orchestrate cell for step-granularity tasks: one sequential `generalPurpose` Task per remaining task-step; parent owns prepare/gate/ship/pr-validate/validate | Parent-inline stages (`--step`, `--manual`, `--intake`, `--feature`, `--adhoc`); parallel worktrees | Context isolation only — same tree; [slice-pipeline.md](skills/rr-builder/refs/slice-pipeline.md) |
| task run | `auto` × `task`\|`slice` orchestrate cell for task-granularity tasks (default): one sequential phase Task at a time (plan, build per unit, refactor, review, validate, pr-validate); parent owns prepare/gate/ship/slice-validate | Isolated step run (step-granularity tasks); parallel worktrees | Context isolation only — same tree; [task-run.md](skills/rr-builder/refs/task-run.md) |
| dirty-tree gate | After each isolated step Task (and post-ship commit), parent requires empty `git status --porcelain` before the next spawn | Carry-to-next (other cells may leave validate docs dirty) | Isolation cell: dirty → hard-stop; no silent-commit |
| plan (builder) | Task-step stage: enrich step plan + assessment (incl. **Ship** + Verify **checkboxes**); **plan-knowledge allowlist only**; no app source edits | rr-requirements **plan** phase / product Plan | Sidecar `{NNNN}-{step}.plan.md`; [plan-schema.md](skills/rr-builder/refs/plan-schema.md) |
| build (builder) | Task-step stage: implement code + tests via full s-coder + s-tester | Generic “build the app”; CI build job | Executes source; after plan done-when |
| refactor (builder) | Task-step / handoff: s-refactor on MR ∩ build-touched; after build, before review | Casual cleanup; Sonar-only | Orchestrate durable: lean `{NNNN}-{step}.refactor.md`; `.ai/refactor/` = scratch (no required `report.md`); skips when intersection empty |
| review (builder) | Task-step / handoff review: s-review; orchestrate review forces `--fix --all --endless` | Casual code glance; Challenge (Discover) | Orchestrate terminal: `{NNNN}-{step}.review.md`; scratch `.ai/review/`; handoff without cursor keeps `REVIEW_DIR/report.md` |
| endless review | s-review loop: assess→Challenge→fix→re-assess until code+test zero-keep (or security-only `warnings`) or `--max-epochs` | s-test-endless coverage loop | Default max-epochs 5; [endless.md](skills/s-review/refs/endless.md) |
| step-validate | Per-step Goal/Verify (+ Forge when shippable) assessment; marks plan Verify checkboxes | Full task-validate; CI job; **pr-validation** | Report `{NNNN}-{step}.validate.md`; [task-validate.md](skills/rr-builder/refs/task-validate.md) |
| task-validate | After all steps: task Verify/Goal/Obligations assessment | Slice validate; step-validate; **pr-validation** | Report `{NNNN}.task-validate.md`; flips task Verify `- [x]` on item PASS |
| pr-validation | After forge landing **pushed**: poll PR/MR CI → PASS or fix→re-push→re-poll | Goal/Verify assessment; review `--ci`; forge open (**ship**) | Stage `pr_validate`; report `{NNNN}-{step}.pr-validate.md` / `{NNNN}.pr-validate.md`; [pr-validate.md](skills/rr-builder/refs/pr-validate.md); skip when `never`/carry-to-next |
| slice-validate | After all tasks PASS: kernel AC / coverage assessment | Per-task validate | Report `docs/rr/tasks/{slice_id}/slice-validate.md` |
| delivered | Slice validate PASS — residual ship boundary → **s-ci** for unshipped work | Mid-slice **ship** stage; “done” chat without AC | Builder does not open PR/MR; planned ships already handed off |
| ship (builder) | Orchestrate stage: resolve plan **Ship** branch/base → hand off **s-ci**; then re-enter validate | Forge CLI inside builder; slice **delivered** only; **pr-validation** | Entered when shippable validate hits Forge/PR miss (`ship_after` ≠ `never`) — not after PASS |
| ship_after | Plan Ship field: `step_validate` \| `task_validate` \| `never` | Always-ship / CI `after_script` | Required on every step plan; `never` = non-shippable (no Forge/PR gate) |
| shippable | Step/task with `ship_after` of `step_validate` or `task_validate` | Feature branch alone; `never` | Validate PASS requires open PR/MR for `Ship.branch`; tip push then **pr-validation** |
| prior_open_pr | Plan Ship `base`: tip of latest still-open PR in same `pr_group` chain | Always base = default branch | Stacked PRs; fall back to default if none open |
| capability atom | Smallest prepare task that delivers observable value (or unlocks it) | Full PRD leaf; pure rename | Grain rubric in s-prepare |
| Sonar fix | s-ci `--fix --sonar`: scripted issue list + agent remediations; no human issue dump | Cursor sonar-list/fix slash skills; CI `code-quality-reports` | Envelope via `sonar-list-issues` |
| pull-dependabot | s-ci CLI/skill path: merge `origin/dependabot/**` → verify → delete remotes | Renovate onboarding; ad-hoc chat merge loops; Dependabot security alerts | Invoke `--pull-dependabot`; agent only on exit 2 |
| INTENT | Plugin-level Spec (Why/What/When/Philosophy/UX/Constraints) | Plugin README overview | [INTENT.md](INTENT.md); UX owns process-ownership |
| posture | Prepare sequencing stance vs code/docs: `greenfield` \| `brownfield` \| `docs_ahead` \| `conflict` | Soft “tone” / team culture posture | Classified in s-prepare; Conflict → stop or AskQuestion |
| doc_drift | Mark on task-summary when brownfield code ahead of Plan/ADRs | Generic docs debt / stale README | Reverse-derive mechanism; do not invent parallel greenfield |
| keep | Challenge disposition: row survives for report/fix/POST | Soft demote without Challenge | Consumers must ignore non-keep rows |
| auto-reflection | Continuous phase-transition goal-serve check (no formal report) | User `--challenge`; smells | Standing self-challenge; challenge-layers |
| smells | Always-on fast checkers (req-smell + Discover equivalents) | Challenge attestation / freeze-ready | Smell-clean ≠ freeze-suggest |
| risk-accept | Explicit AskQuestion close of open challenge debt for this digest | Silent skip / “move on” | Stamps `dirty-accepted` |
| solid subset | Cited load-bearing parent facts judged stable enough for work advance | Full parent freeze / pin mint | Work advance OK; mint still needs frozen parent |
| freeze-suggest | Skill may offer freeze as Next Up | User freeze-by-say-so | Requires standard-clear or risk-accept |
| nature | Expectation pack / document nature for compose standards | Natural language / personality | Nature-expectation packs |
| discover | `rr-discovery` phase: ES→MRD→BRD → business-case | General research / exploration | Before PRD |
| plan | `rr-requirements` phase: requirements, constitution, slice from frozen case | Project planning ceremony | After Discover freeze |
| beachhead | Narrow market/entry wedge chosen for focus | Military metaphor only | Market framing |
| acceptance | WWAS-shaped AC for a requirement/slice | Generic stakeholder sign-off | Not mere “LGTM” |
| goal-likelihood | Odds that Plan/Build reaches frozen Discover objective / OMTM | Fake percentage / ceremony-complete score | Plan success north-star; freeze is a gate |
| standing self-challenge | Phase-transition auto-reflection: does this step still serve the real goal? | One-shot Gate 2 only / user `--challenge` only | goal-anchor; maps to auto-reflection layer |
| standing red flag | Goal-likelihood risk that resurfaces until founder closes it | Accepted residual / parked note | session_state; Fail freeze if open |
| Discover reopen | Ranked Plan→Discover obligation challenge (wrong Musts / metric drift) | Silent unfreeze / Plan-only HOLD | Route `ask-discover`; backward-chain |
| Sonar fix | s-ci `--fix --sonar`: scripted issue list + agent remediations; no human issue dump | Cursor sonar-list/fix slash skills; CI `code-quality-reports` | Envelope via `sonar-list-issues` |
| INTENT | Plugin-level Spec (Why/What/When/Philosophy/UX/Constraints) | Plugin README overview | [INTENT.md](INTENT.md); UX owns process-ownership |
| tip_class | s-git preflight class of HEAD: `trunk` (`main`/`master`) \| `release` (`release/*`) \| `other` | Generic “tip of branch” | [commit.md](skills/s-git/refs/commit.md); drives `divert_required` |
| protected tip divert | Preflight `divert_required=yes`: before commit, leave trunk/release tip via **Commit tip branch** (`<type>/<slug>`) then commit | Hook-only deny; human manual commit on release | Trunk = skill + `git_branch_guard`; release = skill-only; shares naming with `--new-branch` |
| `new_branch` | Commit **sub-parameter**: `--new-branch` with effective commit, or `--commit-new-branch` (= `--commit --new-branch`); tip-branch create before commit on any `tip_class` | Standalone top-level flag; branch create without commit | [commit.md](skills/s-git/refs/commit.md); default **false**; invalid without commit (`new_branch_requires_commit`) |
