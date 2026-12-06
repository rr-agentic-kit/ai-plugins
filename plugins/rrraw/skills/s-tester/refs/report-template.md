# report-template

**Owner:** Human layout notes for `--output md` (and deprecated `--output report` alias). **Scaffolding SoT** is [templates/reports/tester-report.schema.json](templates/reports/tester-report.schema.json) + `scripts/render_tester_report.py` — agents must not paste tables by hand. Never Read `*.md.j2`.

Used via [output-formats.md](output-formats.md). Data from phase `PhaseOutput` and chain metadata → lean JSON → render.

## Rendered shape

- Header: Action / Scope / Verdict / Epoch / Status / Residuals
- Findings table columns: ID | Path | Kind | Severity | Status | Evidence | Action
- Optional Residuals section when lean `residuals[]` is non-empty

Status semantics: [determinism.md](determinism.md) § Finding status lifecycle. List **all** findings in lean JSON — no truncation; the render script prints every row.

## Lean field mapping (for envelope authors)

| Column / field | Source |
|----------------|--------|
| `findings[].id` | `F{n}` / `M{n}` / `X{n}` / `P{n}` / `E{n}` — stable within run (see [output-formats.md](output-formats.md)) |
| `findings[].path` | test file, production file, or `file::method` |
| `findings[].kind` | standardized `signals[].kind` or phase-specific |
| `findings[].severity` | `low` \| `medium` \| `high` |
| `findings[].status` | `flagged` \| `solved` \| `fixed` \| `excluded` \| `wontfix` |
| `findings[].evidence` | concrete pattern from assess signal or agent rationale |
| `findings[].action` | recommended fix or plan step summary |

Optional phase detail (assess counts, plan tracks, write changes) stays in PhaseOutput / chain JSON for `--output json` — do not hand-author extra markdown section tables when using the render path.
