"""Regression: real context-eng-hero plugin artifacts pass static audit."""

from __future__ import annotations

import audit_static as m
import pytest

from conftest import all_pass


def test_recipe_context_engineer_skill(plugin_root):
    results = m.run_checks(plugin_root, "skills/recipe-context-engineer/SKILL.md")
    assert all_pass(results), [r for r in results if r["result"] == "FAIL"]


def test_recipe_static_memory_skill(plugin_root):
    results = m.run_checks(plugin_root, "skills/recipe-static-memory/SKILL.md")
    assert all_pass(results), [r for r in results if r["result"] == "FAIL"]


# jobseeker recipe-resume-coach: audit_static is run against a sibling plugin.
# Known genuine failures are strict-xfail (skill is out of scope for this pack);
# remove the marker when the skill is fixed — strict mode then forces the cleanup.
JOBSEEKER_SKILL = "skills/recipe-resume-coach/SKILL.md"
JOBSEEKER_KNOWN_FAILS = {
    "static.description.recommended-length": (
        "description length 237 exceeds recommended 160"
    ),
    "static.paths.no-absolute": "absolute path pattern found in skill",
    "static.sections.required": "missing required section: Procedure",
}


@pytest.fixture
def jobseeker_root(repo_root):
    return repo_root / "plugins" / "jobseeker"


def _jobseeker_results(jobseeker_root):
    return m.run_checks(jobseeker_root, JOBSEEKER_SKILL)


def test_jobseeker_resume_coach_lexicon_companions_present(jobseeker_root):
    by_id = {r["id"]: r for r in _jobseeker_results(jobseeker_root)}
    assert by_id["static.acronyms.present"]["result"] == "PASS"
    assert by_id["static.glossary.present"]["result"] == "PASS"
    assert (jobseeker_root / "ACRONYMS.md").is_file()
    assert (jobseeker_root / "GLOSSARY.md").is_file()


def test_jobseeker_resume_coach_only_known_audit_failures(jobseeker_root):
    failing = {
        r["id"] for r in _jobseeker_results(jobseeker_root) if r["result"] != "PASS"
    }
    assert failing <= set(JOBSEEKER_KNOWN_FAILS), failing - set(JOBSEEKER_KNOWN_FAILS)


@pytest.mark.parametrize(
    "check_id",
    [
        pytest.param(
            cid,
            marks=pytest.mark.xfail(strict=True, reason=reason),
        )
        for cid, reason in JOBSEEKER_KNOWN_FAILS.items()
    ],
)
def test_jobseeker_resume_coach_known_failing_check(jobseeker_root, check_id):
    by_id = {r["id"]: r for r in _jobseeker_results(jobseeker_root)}
    assert by_id[check_id]["result"] == "PASS"
