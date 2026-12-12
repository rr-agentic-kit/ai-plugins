# Glossary

| Term | Meaning (this plugin) | Not confused with | Notes |
|------|----------------------|-------------------|-------|
| freeze | Lock a cascade stem or slice as authoritative for handoff | Git freeze / feature-freeze ceremony | Discover freeze; Plan slice freeze |
| slice | Selected subset of PRD items frozen as a **product slice brief** for engineering | Sprint / task list / engineering kernel | `docs/pm/{track}/plan/slice-brief.md` + `slice-brief.yaml` |
| slice brief | Five-field handoff (Why / Capabilities / Constraints / Non-goals / Success signal) + selected items + WWAS AC + Effort sources | Tech plan / ticket breakdown | Tool-agnostic; engineering picks the how |
| constitution | Always-load standing product law: product principles, global UX baseline, product non-goals (Bind/Prevent/Rule INDEX) | Legal constitution; architecture spine | `docs/pm/{track}/plan/constitution.md`; no tech rows |
| feature brief | Per-feature product/UX decision record with **UX-shape** | Feature delta with mechanism / ADR | `docs/pm/{track}/plan/features/<id>.md`; `DEC-n` ids |
| UX-shape | Interaction pattern, flow, and cost-relevant states (empty / denied / error / expired) a feature must honor | Visual design spec / wireframe fidelity | PM states it; UX designs it; engineering builds it |
| decision-lite | Context / Decision / Consequences / Rejections record | Full ADR ceremony | Product decisions only (`DEC-n`) |
| Effort (eng-sourced) | RICE Effort value supplied by engineering with provenance `eng:<who>/<YYYY-MM-DD>` | PM T-shirt guess | Required for every selected item before slice freeze (`EFFORT_UNSOURCED`) |
| effort request | Short brief asking engineering to size a feature | Estimation meeting / sprint planning | `skills/pm-planner/refs/effort-request.md` |
| Effort pending (eng) | Display marker while a feature ranks on R×I×C | Effort = 0 | Cleared when engineering answers |
| eng handoff | Parking file for technical questions/constraints the PM surfaced but must not answer | `tech.md` decisions | `docs/pm/eng-handoff.md`; not validator input |
| from-product | Brownfield Discover extraction from product evidence only (docs, help, UI copy, release notes, support themes) | Reading source code | `pm-discovery --from-product` |
| import | Read-only intake of an engineer's rrraw output into `docs/pm/` as extraction drafts, tech stripped | Sync / shared docs tree | `pm-discovery --import <path>`; [import-rrraw.md](skills/pm-discovery/refs/import-rrraw.md) |
| extraction draft | Cascade stem with `maturity: code-extraction` awaiting PM confirmation | Frozen stem | Value name kept for validator compatibility |
| cascade | Ordered ES→MRD→BRD (Discover) or Plan level cycle | Waterfall process | Level todos + compose/humanize |
| challenge | Adversarial review via Task agent — **standard** or **deep** layer | Casual disagreement; smells; auto-reflection | `--challenge` / `--challenge deep`; product pre-mortem + red-team |
| intake (pipeline) | situate → docs absorb → challenge/impact → select | Ticket intake / build pipeline | [intake.md](refs/planning/intake.md); stops at selection |
| auto-reflection | Continuous phase-transition goal-serve check (no formal report) | User `--challenge`; smells | Standing self-challenge |
| smells | Always-on fast checkers (req-smell + Discover equivalents) | Challenge attestation | Smell-clean ≠ freeze-suggest |
| risk-accept | Explicit AskQuestion close of open challenge debt for this digest | Silent skip / "move on" | Stamps `dirty-accepted` |
| solid subset | Cited load-bearing parent facts stable enough for work advance | Full parent freeze | Mint still needs frozen parent |
| freeze-suggest | Skill may offer freeze as Next Up | User freeze-by-say-so | Requires standard-clear or risk-accept |
| posture | Project existence × commitment stance confirmed in Discover | Team culture "tone" | `project_posture` |
| nature | Expectation pack for a product's nature (e.g. access/identity journeys) | Natural language | Reflect → derive → elicit |
| discover | `pm-discovery` phase: ES→MRD→BRD → business-case | General research | Before PRD |
| plan | `pm-planner` phase: requirements, constitution, slice brief from frozen case | Project scheduling | After Discover freeze |
| beachhead | Narrow market/entry wedge chosen for focus | Military metaphor only | Market framing |
| acceptance | WWAS-shaped AC for a requirement/slice | Stakeholder sign-off | Not "LGTM" |
| goal-likelihood | Odds the plan reaches the frozen Discover objective / OMTM | Ceremony-complete score | Plan success north-star |
| standing red flag | Goal-likelihood risk that resurfaces until the PM closes it | Parked note | Blocks freeze while open |
| Discover reopen | Ranked Plan→Discover obligation challenge | Silent unfreeze | Route back to `pm-discovery` |
| track | Shared `major.minor` version humans talk about ("0.1") | Product release version | Docs patch only; no product patch |
| INTENT | Plugin-level spec (Why/What/When/Philosophy/UX/Constraints) | Plugin README | [INTENT.md](INTENT.md) |
