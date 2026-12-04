"""Branch tests for context_budget_script.walk (exact path-list oracles)."""

from __future__ import annotations

from pathlib import Path

import pytest
from context_budget_script import walk
from context_budget_script.walk import (
    _read_text,
    collect_plan_and_linked,
    collect_plan_markdown,
    extract_linked_paths,
)


def _touch(path: Path, text: str = "x\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# --- _read_text ------------------------------------------------------------


def test_read_text_returns_content(tmp_path: Path) -> None:
    path = _touch(tmp_path / "a.md", "hello\n")
    assert _read_text(path) == "hello\n"


def test_read_text_missing_file_is_none(tmp_path: Path) -> None:
    assert _read_text(tmp_path / "missing.md") is None


def test_read_text_directory_is_none(tmp_path: Path) -> None:
    folder = tmp_path / "dir.md"
    folder.mkdir()
    assert _read_text(folder) is None


# --- collect_plan_markdown -------------------------------------------------


def test_collect_plan_markdown_non_dir_is_empty(tmp_path: Path) -> None:
    file_path = _touch(tmp_path / "plan.md")
    assert collect_plan_markdown(tmp_path / "absent") == []
    assert collect_plan_markdown(file_path) == []


def test_collect_plan_markdown_recursive_sorted_md_only(tmp_path: Path) -> None:
    plan = tmp_path / "plan"
    b = _touch(plan / "b.md")
    a = _touch(plan / "a.md")
    deep = _touch(plan / "deltas" / "d.md")
    _touch(plan / "spec.yaml")
    (plan / "folder.md").mkdir()
    assert collect_plan_markdown(plan) == sorted([a, b, deep])


# --- extract_linked_paths --------------------------------------------------


def test_extract_skips_external_anchor_and_mailto(tmp_path: Path) -> None:
    base = _touch(tmp_path / "base.md")
    _touch(tmp_path / "a.md")
    text = (
        "[ext](https://example.com/a.md) [plain](http://example.com/a.md)\n"
        "[anchor](#a.md) [mail](mailto:a.md)\n"
    )
    assert extract_linked_paths(text, base) == []


def test_extract_skips_blank_and_query_only_hrefs(tmp_path: Path) -> None:
    base = _touch(tmp_path / "base.md")
    text = '[blank]( ) [query](?v=1) [frag](#) [quoted]("")\n'
    assert extract_linked_paths(text, base) == []


def test_extract_strips_query_and_fragment(tmp_path: Path) -> None:
    base = _touch(tmp_path / "base.md")
    one = _touch(tmp_path / "one.md")
    two = _touch(tmp_path / "two.yaml")
    text = "[a](one.md?v=1#sec) [b](two.yaml#key)\n"
    assert extract_linked_paths(text, base) == [one.resolve(), two.resolve()]


def test_extract_bare_paths_and_yaml_targets(tmp_path: Path) -> None:
    base = _touch(tmp_path / "plan" / "base.md")
    md = _touch(tmp_path / "plan" / "deltas" / "PRD-1.md")
    yaml = _touch(tmp_path / "plan" / "sibling.yaml")
    yml = _touch(tmp_path / "up.yml")
    text = "see deltas/PRD-1.md\nand ./sibling.yaml\nplus ../up.yml\n"
    assert extract_linked_paths(text, base) == [
        md.resolve(),
        yaml.resolve(),
        yml.resolve(),
    ]


def test_extract_markdown_links_precede_bare_paths(tmp_path: Path) -> None:
    base = _touch(tmp_path / "base.md")
    linked = _touch(tmp_path / "linked.md")
    bare = _touch(tmp_path / "bare.md")
    text = "bare.md first in text, then [l](linked.md)\n"
    assert extract_linked_paths(text, base) == [linked.resolve(), bare.resolve()]


def test_extract_filters_non_link_extensions(tmp_path: Path) -> None:
    base = _touch(tmp_path / "base.md")
    kept = _touch(tmp_path / "kept.md")
    _touch(tmp_path / "pic.png")
    _touch(tmp_path / "notes.txt")
    _touch(tmp_path / "script.py")
    text = "[i](pic.png) [t](notes.txt) [p](script.py) [k](kept.md)\n"
    assert extract_linked_paths(text, base) == [kept.resolve()]


def test_extract_uppercase_extension_is_accepted(tmp_path: Path) -> None:
    base = _touch(tmp_path / "base.md")
    upper = _touch(tmp_path / "UPPER.MD")
    assert extract_linked_paths("[u](UPPER.MD)\n", base) == [upper.resolve()]


def test_extract_drops_dangling_links(tmp_path: Path) -> None:
    base = _touch(tmp_path / "base.md")
    real = _touch(tmp_path / "real.md")
    (tmp_path / "isdir.md").mkdir()
    text = "[g](gone.md) [d](isdir.md) [r](real.md)\n"
    assert extract_linked_paths(text, base) == [real.resolve()]


def test_extract_dedupes_equivalent_references(tmp_path: Path) -> None:
    base = _touch(tmp_path / "base.md")
    linked = _touch(tmp_path / "linked.md")
    text = "[a](linked.md) [b](./linked.md) [c](linked.md#x)\nlinked.md\n"
    assert extract_linked_paths(text, base) == [linked.resolve()]


# --- collect_plan_and_linked ----------------------------------------------


def _rr_tree(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path.resolve()
    plan = root / "docs" / "rr" / "0.1" / "plan"
    plan.mkdir(parents=True)
    return root, plan


def test_collect_plan_and_linked_without_links_returns_sorted_plan_md(
    tmp_path: Path,
) -> None:
    _, plan = _rr_tree(tmp_path)
    b = _touch(plan / "b.md")
    a = _touch(plan / "a.md")
    assert collect_plan_and_linked(plan) == [a, b]


def test_collect_plan_and_linked_empty_for_non_dir(tmp_path: Path) -> None:
    assert collect_plan_and_linked(tmp_path / "absent") == []


def test_in_tree_yaml_included_but_not_followed(tmp_path: Path) -> None:
    root, plan = _rr_tree(tmp_path)
    discovery_doc = _touch(root / "docs" / "rr" / "0.1" / "discovery" / "extra.md")
    index = _touch(plan / "index.md", "[spec](spec.yaml)\n")
    spec = _touch(plan / "spec.yaml", "ref: ../discovery/extra.md\n")
    result = collect_plan_and_linked(plan)
    assert result == sorted([index, spec])
    assert discovery_doc not in result


def test_outside_tree_plan_markdown_included_via_is_plan_markdown(
    tmp_path: Path,
) -> None:
    root, plan = _rr_tree(tmp_path)
    other_plan = root / "docs" / "rr" / "0.2" / "plan"
    sibling = _touch(other_plan / "sibling.md")
    index = _touch(plan / "index.md", "[s](../../0.2/plan/sibling.md)\n")
    assert collect_plan_and_linked(plan) == sorted([index, sibling])


def test_outside_tree_docs_rr_rule_includes_non_plan_md(tmp_path: Path) -> None:
    root, plan = _rr_tree(tmp_path)
    brd = _touch(root / "docs" / "rr" / "0.1" / "discovery" / "brd.md")
    index = _touch(plan / "index.md", "[brd](../discovery/brd.md)\n")
    assert collect_plan_and_linked(plan) == sorted([index, brd])


def test_outside_tree_non_docs_rr_md_excluded(tmp_path: Path) -> None:
    root, plan = _rr_tree(tmp_path)
    _touch(root / "notes" / "outside.md")
    index = _touch(plan / "index.md", "[o](../../../../notes/outside.md)\n")
    assert collect_plan_and_linked(plan) == [index]


def test_outside_tree_yaml_excluded_even_under_docs_rr(tmp_path: Path) -> None:
    root, plan = _rr_tree(tmp_path)
    _touch(root / "docs" / "rr" / "0.1" / "discovery" / "cfg.yaml")
    index = _touch(plan / "index.md", "[c](../discovery/cfg.yaml)\n")
    assert collect_plan_and_linked(plan) == [index]


def test_transitive_links_across_two_hops(tmp_path: Path) -> None:
    root, plan = _rr_tree(tmp_path)
    discovery = root / "docs" / "rr" / "0.1" / "discovery"
    index = _touch(plan / "index.md", "[b](../discovery/b.md)\n")
    b = _touch(discovery / "b.md", "[c](c.md)\n")
    c = _touch(discovery / "c.md", "[d](d.md)\n")
    d = _touch(discovery / "d.md", "leaf\n")
    assert collect_plan_and_linked(plan) == sorted([index, b, c, d])


def test_link_cycle_terminates_with_each_file_once(tmp_path: Path) -> None:
    _, plan = _rr_tree(tmp_path)
    a = _touch(plan / "a.md", "[b](b.md)\n")
    b = _touch(plan / "b.md", "[a](a.md)\n")
    assert collect_plan_and_linked(plan) == [a, b]


def test_unreadable_file_is_kept_but_its_links_not_followed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, plan = _rr_tree(tmp_path)
    discovery = root / "docs" / "rr" / "0.1" / "discovery"
    index = _touch(plan / "index.md", "[l](../discovery/locked.md)\n")
    locked = _touch(discovery / "locked.md", "[h](hidden.md)\n")
    hidden = _touch(discovery / "hidden.md")
    real_read = Path.read_text

    def fake_read(self: Path, *args: object, **kwargs: object) -> str:
        if self.name == "locked.md":
            raise PermissionError("denied")
        return real_read(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", fake_read)
    result = collect_plan_and_linked(plan)
    assert result == sorted([index, locked])
    assert hidden not in result


def test_read_text_is_used_for_queue_traversal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, plan = _rr_tree(tmp_path)
    only = _touch(plan / "only.md", "[x](other.md)\n")
    _touch(plan / "other.md")
    monkeypatch.setattr(walk, "_read_text", lambda _p: None)
    assert collect_plan_and_linked(plan) == sorted([only, plan / "other.md"])
