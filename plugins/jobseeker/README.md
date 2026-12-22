# Job Seeker (jobseeker)

**Version:** 0.0.2-beta-4  
**License:** Unlicense (see repo root `LICENSE`)

Find openings, then master and tailor **resumes** and **cover letters** for senior+ Software Engineer, AI Engineer, and ML Engineer roles — with hard-stop integrity gates before every write.

## Skills

| Skill | Path | Role |
|-------|------|------|
| **job-search-expert** | `skills/job-search-expert/SKILL.md` | `--setup` criteria and boards; `--search` EU boards and company pages → one result file per posting; resumable via `search.status.json` |
| **resume-expert** | `skills/resume-expert/SKILL.md` | Orchestrator: intake → workflow → gates → confirm-before-write |
| **cover-letter-expert** | `skills/cover-letter-expert/SKILL.md` | Parallel specialist: generate / evaluate / improve one letter from resume + JD |

### Skill boundary (cover letters)

| Use | Skill |
|-----|-------|
| Master cover components, tailor-cover with coach Gate 6, full application | **resume-expert** |
| Draft, critique, or iteratively fix a standalone letter (150–300 words SoT here) | **cover-letter-expert** |

Both may run in the same application packet; the specialist does not replace coach cover workflows or Gate 6 length (250–350) yet.

**cover-letter-expert** requires the **humanizer** plugin for letter prose (generate + rewrite). Install both from the ai-plugins marketplace.

### Workflows

| Intent | Workflow ref |
|--------|--------------|
| Build or expand master resume | `refs/workflows/master-resume.md` |
| Tailor resume to a JD | `refs/workflows/tailor-resume.md` |
| Build master cover letter components | `refs/workflows/master-cover.md` |
| Tailor cover letter | `refs/workflows/tailor-cover.md` |
| Full application (resume + cover) | `refs/workflows/full-application.md` |

### Shared settings and base directory

All three skills share one settings file, `${XDG_CONFIG_HOME:-~/.config}/jobseeker/settings.json`, with sections `global`, `search`, `resume`, `cover_letter`. Each skill's `--setup` edits its own sections; schema and write protocol live in plugin-root `refs/shared/`.

```
{base_dir}/
  key-artifacts/{master|<variant>}-{resume|cover-letter}.md   # base documents, never sent
  opportunities/{posted}.{company}.{role}.{countries}/        # one folder per posting
    position-details.md  company-details.md                   # from job-search-expert
    resume.{md,pdf}  cover-letter.{md,pdf}                    # tailored; PDFs exported by you
    *.sent-{date}.{md,pdf}                                    # frozen copies made when sent
    preps.md  interviews.md                                   # interview stages (skills come later)
  search.status.json                                          # search progress
```

PDFs are exported by you; the skills write the `.md` source and check the PDF stem. Master documents are never sent to employers; tailored exports are.

Pipeline, statuses, and what is built so far: `refs/shared/lifecycle.md`.

### Integrity contract

- **Never fabricate** metrics, skills, or experience
- All 6 gates in `refs/gates.md` must PASS before write
- User confirms every metric is interview-defensible

## Install

### Cursor

1. Ensure the **ai-plugins** marketplace is added at the repository root.
2. Install plugin **jobseeker** (Job Seeker) from that marketplace.

### Claude Code

1. `/plugin marketplace add <repo-root-url-or-path>`
2. `/plugin install jobseeker@ai-plugins`

### Local plugin dir (Claude Code)

```bash
claude --plugin-dir ./plugins/jobseeker
```

(Run from the **ai-plugins** repo root, or pass an absolute path to `plugins/jobseeker`.)

## Manifests

- Cursor: `.cursor-plugin/plugin.json`
- Claude Code: `.claude-plugin/plugin.json`

Both use `name: jobseeker` matching the directory name under `plugins/`.
