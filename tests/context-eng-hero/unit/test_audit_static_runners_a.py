"""Boundary / alternative-arm tests for audit_static runners (description,
frontmatter, keys, links, naming)."""

from __future__ import annotations

from pathlib import Path

import pytest
from audit_static.models import AuditContext
from audit_static.runners.description import run_description
from audit_static.runners.frontmatter import run_frontmatter
from audit_static.runners.keys import run_keys
from audit_static.runners.links import run_links
from audit_static.runners.naming import NAME_RE, run_naming

from conftest import result_by_id


def _ctx(root: Path, rel: str, text: str) -> AuditContext:
    """Write ``text`` to ``root/rel`` and load an AuditContext for it."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    loaded = AuditContext.load(root, rel)
    assert isinstance(loaded, AuditContext), loaded
    return loaded


def _doc(fm: str, body: str = "# T\n") -> str:
    return f"---\n{fm}\n---\n\n{body}"


SKILL = "skills/s/SKILL.md"
COMMAND = "commands/c.md"
AGENT = "agents/a.md"
RULE = "rules/r.mdc"
SKIPPED = [
    "docs/my-workflow.md",
    "skills/s/README.md",
    "skills/s/refs/x.md",
    "skills/s/refs/executors/e.md",
    "ACRONYMS.md",
    "GLOSSARY.md",
    "random/other.md",
]


# --- run_description ------------------------------------------------------------


@pytest.mark.parametrize(
    ("length", "rec_result"),
    [(159, "PASS"), (160, "PASS"), (161, "FAIL")],
)
@pytest.mark.parametrize(("rel", "name"), [(SKILL, "s"), (COMMAND, "c"), (AGENT, "a")])
def test_description_recommended_length_boundary(
    tmp_path: Path, rel: str, name: str, length: int, rec_result: str
) -> None:
    ctx = _ctx(tmp_path, rel, _doc(f"name: {name}\ndescription: {'d' * length}"))
    results = run_description(ctx)
    rec = result_by_id(results, "static.description.recommended-length")
    assert rec["result"] == rec_result
    assert rec["severity"] == "minor"
    assert rec["evidence"] == f"length={length} (recommended ≤160)"


@pytest.mark.parametrize(
    ("length", "max_result"),
    [(1023, "PASS"), (1024, "PASS"), (1025, "FAIL")],
)
def test_description_skill_max_length_boundary(
    tmp_path: Path, length: int, max_result: str
) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc(f"name: s\ndescription: {'d' * length}"))
    row = result_by_id(run_description(ctx), "static.description.max-length")
    assert row["result"] == max_result
    assert row["severity"] == "major"
    assert row["evidence"] == f"length={length} (max 1024)"


@pytest.mark.parametrize(("rel", "name"), [(COMMAND, "c"), (AGENT, "a")])
def test_description_non_skill_has_no_max_length_check(
    tmp_path: Path, rel: str, name: str
) -> None:
    ctx = _ctx(tmp_path, rel, _doc(f"name: {name}\ndescription: {'d' * 2000}"))
    ids = [r["id"] for r in run_description(ctx)]
    assert ids == [
        "static.description.present",
        "static.description.recommended-length",
    ]


def test_description_rule_only_checks_presence(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, RULE, _doc(f"description: {'d' * 2000}"))
    results = run_description(ctx)
    assert [r["id"] for r in results] == ["static.description.present"]
    assert results[0]["result"] == "PASS"
    assert results[0]["evidence"] == "description set"


@pytest.mark.parametrize(
    "fm",
    ['name: s\ndescription: "   "', 'name: s\ndescription: ""'],
)
def test_description_blank_values_fail_presence_and_skip_length(
    tmp_path: Path, fm: str
) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc(fm))
    results = run_description(ctx)
    assert results == [
        {
            "id": "static.description.present",
            "severity": "critical",
            "result": "FAIL",
            "evidence": "description missing or empty",
        }
    ]


@pytest.mark.xfail(
    strict=True,
    reason=(
        "defect: a YAML-null description ('description:') is stringified to "
        "'None' by run_description and counted as present"
    ),
)
def test_description_null_value_fails_presence(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc("name: s\ndescription:"))
    present = result_by_id(run_description(ctx), "static.description.present")
    assert present["result"] == "FAIL"


def test_description_without_frontmatter_fails_presence(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, "# no frontmatter\n")
    results = run_description(ctx)
    assert [(r["id"], r["result"]) for r in results] == [
        ("static.description.present", "FAIL")
    ]


@pytest.mark.parametrize("rel", SKIPPED)
def test_description_skipped_types_return_nothing(tmp_path: Path, rel: str) -> None:
    ctx = _ctx(tmp_path, rel, _doc("name: x\ndescription: y"))
    assert run_description(ctx) == []


# --- run_frontmatter ------------------------------------------------------------


def test_frontmatter_missing_opening_delimiter_fails_delimiters_row(
    tmp_path: Path,
) -> None:
    ctx = _ctx(tmp_path, SKILL, "name: s\ndescription: d\n---\n# T\n")
    results = run_frontmatter(ctx)
    delim = result_by_id(results, "static.frontmatter.delimiters")
    parse = result_by_id(results, "static.frontmatter.parseable")
    assert delim["result"] == "FAIL"
    assert delim["severity"] == "critical"
    assert delim["evidence"] == "missing opening --- delimiter"
    assert parse["result"] == "FAIL"
    assert parse["evidence"] == "missing opening --- delimiter"


def test_frontmatter_missing_closing_delimiter_fails_delimiters_row(
    tmp_path: Path,
) -> None:
    ctx = _ctx(tmp_path, SKILL, "---\nname: s\ndescription: d\n# T\n")
    results = run_frontmatter(ctx)
    delim = result_by_id(results, "static.frontmatter.delimiters")
    parse = result_by_id(results, "static.frontmatter.parseable")
    assert delim["result"] == "FAIL"
    assert delim["evidence"] == "missing closing --- delimiter"
    assert parse["result"] == "FAIL"
    assert parse["evidence"] == "missing closing --- delimiter"


def test_frontmatter_bad_yaml_passes_delimiters_but_fails_parse(
    tmp_path: Path,
) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc("name: [unclosed"))
    results = run_frontmatter(ctx)
    delim = result_by_id(results, "static.frontmatter.delimiters")
    parse = result_by_id(results, "static.frontmatter.parseable")
    assert (delim["result"], delim["evidence"]) == ("PASS", "bounded by --- lines")
    assert parse["result"] == "FAIL"
    assert parse["evidence"].startswith("YAML parse error:")


def test_frontmatter_non_mapping_passes_delimiters_but_fails_parse(
    tmp_path: Path,
) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc("- a\n- b"))
    results = run_frontmatter(ctx)
    assert result_by_id(results, "static.frontmatter.delimiters")["result"] == "PASS"
    parse = result_by_id(results, "static.frontmatter.parseable")
    assert (parse["result"], parse["evidence"]) == (
        "FAIL",
        "frontmatter must be a YAML mapping",
    )


def test_frontmatter_valid_passes_both(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc("name: s\ndescription: d"))
    results = run_frontmatter(ctx)
    assert [(r["id"], r["result"], r["evidence"]) for r in results] == [
        ("static.frontmatter.delimiters", "PASS", "bounded by --- lines"),
        ("static.frontmatter.parseable", "PASS", "YAML parsed"),
    ]


def test_frontmatter_optional_type_without_fm_passes_with_label(
    tmp_path: Path,
) -> None:
    ctx = _ctx(tmp_path, "docs/my-workflow.md", "# plain\n")
    results = run_frontmatter(ctx)
    assert [(r["id"], r["result"], r["evidence"]) for r in results] == [
        ("static.frontmatter.delimiters", "PASS", "workflow: frontmatter optional"),
        ("static.frontmatter.parseable", "PASS", "workflow: no frontmatter required"),
    ]


def test_frontmatter_optional_type_with_broken_fm_still_checked(
    tmp_path: Path,
) -> None:
    ctx = _ctx(tmp_path, "docs/my-workflow.md", "---\nk: v\n# never closed\n")
    results = run_frontmatter(ctx)
    delim = result_by_id(results, "static.frontmatter.delimiters")
    assert delim["result"] == "FAIL"
    assert delim["evidence"] == "missing closing --- delimiter"


def test_frontmatter_required_type_without_fm_is_not_optional(
    tmp_path: Path,
) -> None:
    # command is not an optional type, so lack of frontmatter must FAIL
    ctx = _ctx(tmp_path, COMMAND, "# no fm\n")
    delim = result_by_id(run_frontmatter(ctx), "static.frontmatter.delimiters")
    assert delim["result"] == "FAIL"


# --- run_keys -------------------------------------------------------------------


def test_keys_no_frontmatter_reports_all_required_missing(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, "# no fm\n")
    assert ctx.fm is None
    (row,) = run_keys(ctx)
    assert row == {
        "id": "static.keys.required",
        "severity": "critical",
        "result": "FAIL",
        "evidence": "missing: name, description",
    }


def test_keys_empty_frontmatter_mapping_reports_all_missing(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, "---\n---\n# T\n")
    assert ctx.fm == {}
    (row,) = run_keys(ctx)
    assert row["result"] == "FAIL"
    assert row["evidence"] == "missing: name, description"


@pytest.mark.parametrize(
    ("fm", "evidence"),
    [
        ('name: ""\ndescription: d', "missing: name"),
        ('name: s\ndescription: ""', "missing: description"),
        ("name: s\ndescription:", "missing: description"),
        ("name:\ndescription:", "missing: name, description"),
        ("description: d", "missing: name"),
    ],
)
def test_keys_skill_empty_or_absent_values_listed_in_evidence(
    tmp_path: Path, fm: str, evidence: str
) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc(fm))
    (row,) = run_keys(ctx)
    assert (row["result"], row["evidence"]) == ("FAIL", evidence)


def test_keys_falsy_but_non_empty_values_count_as_present(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc("name: 0\ndescription: false"))
    (row,) = run_keys(ctx)
    assert (row["result"], row["evidence"]) == ("PASS", "all present")


@pytest.mark.parametrize(
    ("rel", "fm", "result", "evidence"),
    [
        (RULE, "description: d", "PASS", "all present"),
        (RULE, "globs: x", "FAIL", "missing: description"),
        (COMMAND, "name: c\ndescription: d", "PASS", "all present"),
        (COMMAND, "description: d", "FAIL", "missing: name"),
        (AGENT, "name: a\ndescription: d", "PASS", "all present"),
        (AGENT, "name: a", "FAIL", "missing: description"),
    ],
)
def test_keys_required_sets_per_artifact_type(
    tmp_path: Path, rel: str, fm: str, result: str, evidence: str
) -> None:
    ctx = _ctx(tmp_path, rel, _doc(fm))
    (row,) = run_keys(ctx)
    assert (row["result"], row["evidence"]) == (result, evidence)


def test_keys_rule_does_not_require_name(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, RULE, _doc("description: d"))
    (row,) = run_keys(ctx)
    assert row["result"] == "PASS"


@pytest.mark.parametrize("rel", SKIPPED)
def test_keys_skipped_types_return_nothing(tmp_path: Path, rel: str) -> None:
    ctx = _ctx(tmp_path, rel, "# nothing\n")
    assert run_keys(ctx) == []


# --- run_links ------------------------------------------------------------------


def _links_ctx(tmp_path: Path, hrefs: list[str]) -> AuditContext:
    body = "# T\n\n" + "\n".join(f"[l{i}]({h})" for i, h in enumerate(hrefs)) + "\n"
    return _ctx(tmp_path, SKILL, _doc("name: s\ndescription: d", body))


def test_links_six_broken_truncates_to_five_with_ellipsis(tmp_path: Path) -> None:
    hrefs = [f"missing{i}.md" for i in range(6)]
    results = run_links(_links_ctx(tmp_path, hrefs))
    resolve = result_by_id(results, "static.links.internal-resolve")
    assert resolve["result"] == "FAIL"
    assert resolve["severity"] == "major"
    assert resolve["evidence"] == (
        "broken: missing0.md, missing1.md, missing2.md, missing3.md, missing4.md ..."
    )
    assert "missing5.md" not in resolve["evidence"]
    https = result_by_id(results, "static.links.https-only")
    assert (https["result"], https["evidence"]) == ("PASS", "no insecure http links")


def test_links_exactly_five_broken_has_no_ellipsis(tmp_path: Path) -> None:
    hrefs = [f"missing{i}.md" for i in range(5)]
    resolve = result_by_id(
        run_links(_links_ctx(tmp_path, hrefs)), "static.links.internal-resolve"
    )
    assert resolve["evidence"] == (
        "broken: missing0.md, missing1.md, missing2.md, missing3.md, missing4.md"
    )


def test_links_six_insecure_truncates_to_five_with_ellipsis(tmp_path: Path) -> None:
    hrefs = [f"http://h{i}.example" for i in range(6)]
    results = run_links(_links_ctx(tmp_path, hrefs))
    https = result_by_id(results, "static.links.https-only")
    assert https["result"] == "FAIL"
    assert https["severity"] == "critical"
    assert https["evidence"] == (
        "insecure http: http://h0.example, http://h1.example, http://h2.example, "
        "http://h3.example, http://h4.example ..."
    )
    # insecure links are excluded from the broken list
    resolve = result_by_id(results, "static.links.internal-resolve")
    assert (resolve["result"], resolve["evidence"]) == (
        "PASS",
        "all relative links resolve",
    )


def test_links_exactly_five_insecure_has_no_ellipsis(tmp_path: Path) -> None:
    hrefs = [f"http://h{i}.example" for i in range(5)]
    https = result_by_id(
        run_links(_links_ctx(tmp_path, hrefs)), "static.links.https-only"
    )
    assert not https["evidence"].endswith("...")


def test_links_clean_document_passes_both(tmp_path: Path) -> None:
    (tmp_path / "skills" / "s").mkdir(parents=True)
    (tmp_path / "skills" / "s" / "peer.md").write_text("x", encoding="utf-8")
    ctx = _links_ctx(tmp_path, ["peer.md#frag", "https://ok.example", "#local"])
    results = run_links(ctx)
    assert [(r["id"], r["result"]) for r in results] == [
        ("static.links.internal-resolve", "PASS"),
        ("static.links.https-only", "PASS"),
    ]


def test_links_mixed_broken_and_insecure_reported_separately(tmp_path: Path) -> None:
    results = run_links(_links_ctx(tmp_path, ["gone.md", "http://x.example"]))
    assert result_by_id(results, "static.links.internal-resolve")["evidence"] == (
        "broken: gone.md"
    )
    assert result_by_id(results, "static.links.https-only")["evidence"] == (
        "insecure http: http://x.example"
    )


# --- run_naming -----------------------------------------------------------------


@pytest.mark.parametrize(("length", "result"), [(64, "PASS"), (65, "FAIL")])
def test_naming_length_boundary(tmp_path: Path, length: int, result: str) -> None:
    name = "a" * length
    ctx = _ctx(
        tmp_path, f"skills/{name}/SKILL.md", _doc(f"name: {name}\ndescription: d")
    )
    fmt = result_by_id(run_naming(ctx), "static.name.format")
    assert fmt["result"] == result
    expected = f"name={name!r}" + (
        "" if result == "PASS" else " (expected [a-z0-9-]{1,64})"
    )
    assert fmt["evidence"] == expected


@pytest.mark.parametrize(
    "name", ["Upper", "under_score", "has space", "dot.name", "ünï"]
)
def test_naming_invalid_characters_fail_format(tmp_path: Path, name: str) -> None:
    ctx = _ctx(
        tmp_path,
        f"commands/{name}.md",
        _doc(f'name: "{name}"\ndescription: d'),
    )
    fmt = result_by_id(run_naming(ctx), "static.name.format")
    assert fmt["result"] == "FAIL"


def test_naming_missing_name_value_fails_format(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc("description: d"))
    fmt = result_by_id(run_naming(ctx), "static.name.format")
    assert fmt["result"] == "FAIL"
    assert fmt["evidence"] == "name='' (expected [a-z0-9-]{1,64})"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "defect: NAME_RE uses '$', which also matches before a trailing newline, "
        "so 'abc\\n' passes name validation"
    ),
)
def test_naming_trailing_newline_is_rejected() -> None:
    assert NAME_RE.match("abc\n") is None


def test_naming_command_stem_mismatch_fails_path_match(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "commands/foo.md", _doc("name: bar\ndescription: d"))
    results = run_naming(ctx)
    assert result_by_id(results, "static.name.format")["result"] == "PASS"
    row = result_by_id(results, "static.name.path-match")
    assert row == {
        "id": "static.name.path-match",
        "severity": "critical",
        "result": "FAIL",
        "evidence": "name='bar' stem='foo'",
    }


def test_naming_command_stem_match_passes(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "commands/foo.md", _doc("name: foo\ndescription: d"))
    row = result_by_id(run_naming(ctx), "static.name.path-match")
    assert (row["result"], row["evidence"]) == ("PASS", "name='foo' stem='foo'")


def test_naming_agent_stem_mismatch_fails_path_match(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, "agents/foo.md", _doc("name: bar\ndescription: d"))
    row = result_by_id(run_naming(ctx), "static.name.path-match")
    assert (row["result"], row["evidence"]) == ("FAIL", "name='bar' stem='foo'")


def test_naming_skill_uses_leaf_folder_for_nested_skills(tmp_path: Path) -> None:
    ctx = _ctx(
        tmp_path,
        "skills/parent/child/SKILL.md",
        _doc("name: child\ndescription: d"),
    )
    row = result_by_id(run_naming(ctx), "static.name.path-match")
    assert (row["result"], row["evidence"]) == ("PASS", "name='child' folder='child'")


def test_naming_skill_folder_mismatch_fails(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, _doc("name: other\ndescription: d"))
    row = result_by_id(run_naming(ctx), "static.name.path-match")
    assert (row["result"], row["evidence"]) == ("FAIL", "name='other' folder='s'")


@pytest.mark.parametrize("rel", [SKILL, COMMAND, AGENT])
def test_naming_without_frontmatter_returns_early(tmp_path: Path, rel: str) -> None:
    ctx = _ctx(tmp_path, rel, "# no fm\n")
    assert run_naming(ctx) == []


def test_naming_empty_frontmatter_mapping_returns_early(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SKILL, "---\n---\n# T\n")
    assert ctx.fm == {}
    assert run_naming(ctx) == []


@pytest.mark.parametrize("rel", [RULE, "docs/my-workflow.md", "skills/s/refs/x.md"])
def test_naming_other_types_return_nothing(tmp_path: Path, rel: str) -> None:
    ctx = _ctx(tmp_path, rel, _doc("name: whatever\ndescription: d"))
    assert run_naming(ctx) == []
