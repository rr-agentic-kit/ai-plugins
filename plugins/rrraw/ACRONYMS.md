# Acronyms

| Acronym | Expansion | Notes |
|---------|-----------|-------|
| ES | Executive Summary | Discover cascade stem |
| MRD | Market Requirements Document | Discover cascade stem |
| BRD | Business Requirements Document | Discover cascade stem; freeze → Plan handoff |
| PRD | Product Requirements Document | Composed by `rr-requirements`; after Discover freeze |
| RICE | Reach, Impact, Confidence, Effort | Scoring; Effort is `S`/`M`/`L`/`XL` with stated assumptions |
| RIC | Reach, Impact, Confidence | RICE without Effort; used for stories |
| WWAS | When / Who / Action / Success | Acceptance criteria shape |
| AC | Acceptance Criteria | Often WWAS-shaped |
| EAC | Experience Acceptance Criterion | Walkthrough script, anchor `eac-…`. Skills write "Experience AC" |
| DUB | Dogfood Usability Bar | Skills write "the bar" (`skills/s-ux/refs/dogfood-bar.md`) |
| WCAG | Web Content Accessibility Guidelines | Accessibility floor of `s-ux`; `SC` = success criterion |
| MoSCoW | Must / Should / Could / Won't | Priority method |
| NFR | Non-Functional Requirement | Standing / spine constraints |
| GTM | Go-To-Market | Market framing |
| ICP | Ideal Customer Profile | Market framing |
| JTBD | Jobs To Be Done | Market framing |
| TAM | Total Addressable Market | Market sizing |
| SAM | Serviceable Addressable Market | Market sizing |
| SOM | Serviceable Obtainable Market | Market sizing |
| SoT | Source of Truth | Version / freeze law |
| ADR | Architecture Decision Record | **Tech only** under architecture/`adrs/` — ids `ADR-n`; not product deltas |
| DEC | Decision (product / feature-delta) | decision-lite ids `DEC-n` on `deltas/`; not `ADR-*`. Lowercase `dec-NNN` is an entry of the decision backlog |
| OMTM | One Metric That Matters | Discover north-star metric for goal-likelihood |
| KPI | Key Performance Indicator | `kpi-…` in `metrics.yaml`; one metric for one feature and segment |
| INTENT | Plugin Spec file (`INTENT.md`) | Process-ownership UX SoT — not README overview |
| PR | Pull Request | GitHub forge ship unit; pair with MR |
| MR | Merge Request | GitLab forge ship unit; pair with PR |
| CPNNN | Coder Principles rule ID (`CP` + 3 digits) | Builder code-lane findings; e.g. `CP013` — not `CP-13`. `CP035`: a task's product event is not sent as planned |
| OWASP | Open Worldwide Application Security Project | Builder security lane Top 10 patterns |
| ARNNN | Architecture review rule ID (`AR` + digits) | Builder code-lane architecture section; e.g. `AR004` |
| L1 | Prepare layer 1 — ordered `task-summary` | s-prepare; capability atoms + depends_on |
| L2 | Prepare layer 2 — detailed `{NNNN}.md` task | s-prepare; one atom at a time |
| L3 | Prepare layer 3 — PR division map | s-prepare; no forge open |
| WBS | Work Breakdown Structure | s-prepare ordered task tree under `docs/rr/tasks/` |
| NL | Natural Language | Parent/user invoke without an explicit path or flag |
| TBD | To Be Defined | Reserved for unspecified future builder stages — **refactor** is implemented via **s-refactor** |
| Sonar | SonarQube / SonarCloud analysis | s-ci `--fix --sonar` + `sonar-list-issues` |
| DRY | Don't Repeat Yourself | Residual probe / consolidation scan (s-review endless) |
| MSW | Mock Service Worker | Frontend HTTP mocking in React/Vue test refs (s-tester) |
| E2E | End-to-End | Full-stack / browser path tests (s-tester playwright / test-types) |
| SOLID | Single responsibility, Open/closed, Liskov substitution, Interface segregation, Dependency inversion | Design principles behind the CPNNN rules (s-coder) |
| SRP | Single Responsibility Principle | `CP022`; `skills/s-coder/refs/srp-cohesion.md` |
| KISS | Keep It Simple, Stupid | Simplest solution that works (s-coder) |
| YAGNI | You Aren't Gonna Need It | No code for hypothetical futures (s-coder) |
| CWE | Common Weakness Enumeration | Rule ids of security findings, e.g. `CWE-532` |
| MDC | Mapped Diagnostic Context | Per-request log fields such as a trace id |
| OTEL | OpenTelemetry | Traces, metrics and logs standard |
| SPI | Service Provider Interface | Extension point that others implement |
| LCEL | LangChain Expression Language | `skills/s-coder/refs/langchain.md` |
