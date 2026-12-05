"""Gate/exit-code contracts of endless_test_helpers.cli (packing, dispatch, COUNTS)."""

from __future__ import annotations

import argparse
import json
import re
import signal
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from endless_test_helpers import cli

LOOP_GUARD_SECONDS = 5


def _run_guarded(fn: Callable[[], int]) -> int:
    """Run ``fn`` under SIGALRM so a starvation regression fails instead of hanging."""

    def _on_alarm(signum, frame):
        raise TimeoutError(f"loop guard: no progress within {LOOP_GUARD_SECONDS}s")

    previous = signal.signal(signal.SIGALRM, _on_alarm)
    signal.alarm(LOOP_GUARD_SECONDS)
    try:
        return fn()
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


def _plan(
    plans_dir: Path,
    name: str,
    *,
    units: int | None = 100,
    seq: int | None = None,
    after: str | None = None,
    group: str | None = None,
    files: list[str] | None = None,
    steps: int = 0,
) -> Path:
    lines = ["---"]
    if units is not None:
        lines.append(f"estimated_context_units: {units}")
    if seq is not None:
        lines.append(f"pack_sequence: {seq}")
    if after is not None:
        lines.append(f"sequential_after: {after}")
    if group is not None:
        lines.append(f"parallel_group: {group}")
    if files is not None:
        lines.append(f"target_files: [{', '.join(files)}]")
    lines.append(f"branch: br-{name}")
    lines.append("---")
    lines.extend(f"- [ ] **Step {i}** | create" for i in range(1, steps + 1))
    path = plans_dir / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def plans(tmp_path) -> Path:
    d = tmp_path / "plans"
    d.mkdir()
    return d


# --- cmd_packing_probes ------------------------------------------------------


def _probe(plans_dir: Path, chunk: str | None = None) -> int:
    return cli.cmd_packing_probes(
        argparse.Namespace(plans_dir=str(plans_dir), chunk=chunk)
    )


def test_packing_probes_no_plans_exits_0(plans, capsys):
    assert _probe(plans) == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "ok: no plans\n"


def test_packing_probes_missing_estimated_units_skips_with_0(plans, capsys):
    _plan(plans, "trp-a.md", units=100, files=["a.py"])
    _plan(plans, "trp-b.md", units=None, files=["b.py"])

    assert _probe(plans) == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "skip: missing estimated_context_units\n"


def test_packing_probes_clean_plans_pass_with_0(plans, capsys):
    _plan(plans, "trp-a.md", group="g", files=["a.py"])
    _plan(plans, "trp-b.md", group="g", files=["b.py"])

    assert _probe(plans) == 0
    assert capsys.readouterr().out == "ok: all probes pass\n"


def test_packing_probes_parallel_collision_exits_2(plans, capsys):
    _plan(plans, "trp-a.md", group="g1", files=["shared.py", "a.py"])
    _plan(plans, "trp-b.md", group="g1", files=["shared.py", "b.py"])

    assert _probe(plans) == 2
    assert capsys.readouterr().out == "probe: parallel_collision group=g1\n"


def test_packing_probes_overlap_in_different_groups_is_not_a_collision(plans, capsys):
    _plan(plans, "trp-a.md", group="g1", files=["shared.py"])
    _plan(plans, "trp-b.md", group="g2", files=["shared.py"])

    assert _probe(plans) == 0
    assert capsys.readouterr().out == "ok: all probes pass\n"


def test_packing_probes_overlap_without_group_is_not_a_collision(plans, capsys):
    _plan(plans, "trp-a.md", files=["shared.py"])
    _plan(plans, "trp-b.md", files=["shared.py"])

    assert _probe(plans) == 0
    assert capsys.readouterr().out == "ok: all probes pass\n"


def test_packing_probes_chunk_filter_excludes_colliding_plan(plans, capsys):
    _plan(plans, "trp-alpha-01.md", group="g", files=["shared.py"])
    _plan(plans, "trp-beta-02.md", group="g", files=["shared.py"])

    assert _probe(plans, chunk="alpha") == 0
    assert capsys.readouterr().out == "ok: all probes pass\n"


@pytest.fixture
def multiline_step_regex(monkeypatch):
    """Count step lines anywhere in the file (the module regex is not MULTILINE)."""
    monkeypatch.setattr(
        cli, "STEP_LINE_RE", re.compile(r"^\- \[ \] \*\*Step", re.MULTILINE)
    )


@pytest.mark.usefixtures("multiline_step_regex")
def test_packing_probes_micro_packs_retry_exits_1(plans, capsys):
    _plan(plans, "trp-a.md", steps=1, files=["a.py"])
    _plan(plans, "trp-b.md", steps=1, files=["b.py"])

    assert _probe(plans) == 1
    assert capsys.readouterr().out == (
        "probe: micro_packs\n"
        "PACKING_RETRY: bin-pack toward HARD_MAX; mixed fill small "
        "steps into remaining headroom\n"
    )


@pytest.mark.usefixtures("multiline_step_regex")
def test_packing_probes_micro_packs_threshold_is_half_of_packs(plans, capsys):
    _plan(plans, "trp-a.md", steps=1, files=["a.py"])
    _plan(plans, "trp-b.md", steps=3, files=["b.py"])
    _plan(plans, "trp-c.md", steps=3, files=["c.py"])
    _plan(plans, "trp-d.md", steps=3, files=["d.py"])

    # 1 one-step pack out of 4 < max(1, 4 // 2) -> no retry
    assert _probe(plans) == 0
    assert capsys.readouterr().out == "ok: all probes pass\n"


@pytest.mark.usefixtures("multiline_step_regex")
def test_packing_probes_single_one_step_pack_is_not_micro(plans, capsys):
    _plan(plans, "trp-a.md", steps=1, files=["a.py"])

    assert _probe(plans) == 0
    assert capsys.readouterr().out == "ok: all probes pass\n"


@pytest.mark.usefixtures("multiline_step_regex")
def test_packing_probes_micro_retry_takes_precedence_over_collision(plans, capsys):
    _plan(plans, "trp-a.md", steps=1, group="g", files=["shared.py"])
    _plan(plans, "trp-b.md", steps=1, group="g", files=["shared.py"])

    assert _probe(plans) == 1
    assert capsys.readouterr().out.splitlines()[0] == "probe: micro_packs"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "defect: STEP_LINE_RE is anchored with ^ without re.MULTILINE, so a plan "
        "that starts with frontmatter never counts any step and micro_packs is "
        "unreachable for real plans"
    ),
)
def test_packing_probes_micro_packs_detected_on_real_plan_files(plans):
    _plan(plans, "trp-a.md", steps=1, files=["a.py"])
    _plan(plans, "trp-b.md", steps=1, files=["b.py"])

    assert _probe(plans) == 1


# --- cmd_dispatch_queue ------------------------------------------------------


def _dispatch(plans_dir: Path, max_parallel: int = 0) -> int:
    args = argparse.Namespace(plans_dir=str(plans_dir), max_parallel=max_parallel)
    return _run_guarded(lambda: cli.cmd_dispatch_queue(args))


def _layers(capsys) -> list[list[str]]:
    payload = json.loads(capsys.readouterr().out)
    return [[Path(n["plan_path"]).name for n in layer] for layer in payload["layers"]]


def test_dispatch_queue_empty_dir_prints_empty_layers(plans, capsys):
    assert _dispatch(plans) == 0
    assert capsys.readouterr().out == '{\n  "layers": []\n}\n'


def test_dispatch_queue_node_payload_fields(plans, capsys):
    path = _plan(plans, "trp-a.md", seq=7, group="g", files=["z.py", "a.py"])

    assert _dispatch(plans) == 0

    assert json.loads(capsys.readouterr().out) == {
        "layers": [
            [
                {
                    "plan_path": str(path),
                    "pack_sequence": 7,
                    "sequential_after": None,
                    "parallel_group": "g",
                    "branch_name": "br-trp-a.md",
                    "files": ["a.py", "z.py"],
                }
            ]
        ]
    }


def test_dispatch_queue_disjoint_independent_packs_share_one_layer(plans, capsys):
    _plan(plans, "trp-b.md", seq=2, files=["b.py"])
    _plan(plans, "trp-a.md", seq=1, files=["a.py"])

    assert _dispatch(plans) == 0
    assert _layers(capsys) == [["trp-a.md", "trp-b.md"]]


def test_dispatch_queue_sequential_after_defers_pack_to_later_layer(plans, capsys):
    first = _plan(plans, "trp-a.md", seq=1, files=["a.py"])
    _plan(plans, "trp-b.md", seq=2, after=str(first), files=["b.py"])
    _plan(plans, "trp-c.md", seq=3, files=["c.py"])

    assert _dispatch(plans) == 0
    assert _layers(capsys) == [["trp-a.md", "trp-c.md"], ["trp-b.md"]]


def test_dispatch_queue_file_collision_splits_into_layers_by_sequence(plans, capsys):
    _plan(plans, "trp-a.md", seq=2, files=["shared.py"])
    _plan(plans, "trp-b.md", seq=1, files=["shared.py"])
    _plan(plans, "trp-c.md", seq=3, files=["other.py"])

    assert _dispatch(plans) == 0
    assert _layers(capsys) == [["trp-b.md", "trp-c.md"], ["trp-a.md"]]


def test_dispatch_queue_fully_colliding_packs_drain_one_per_layer(plans, capsys):
    for i in range(1, 5):
        _plan(plans, f"trp-{i}.md", seq=i, files=["shared.py"])

    assert _dispatch(plans) == 0
    assert _layers(capsys) == [
        ["trp-1.md"],
        ["trp-2.md"],
        ["trp-3.md"],
        ["trp-4.md"],
    ]


@pytest.mark.parametrize(
    ("max_parallel", "expected"),
    [
        (0, [["trp-1.md", "trp-2.md", "trp-3.md"]]),
        (-1, [["trp-1.md", "trp-2.md", "trp-3.md"]]),
        (1, [["trp-1.md"], ["trp-2.md"], ["trp-3.md"]]),
        (2, [["trp-1.md", "trp-2.md"], ["trp-3.md"]]),
        (3, [["trp-1.md", "trp-2.md", "trp-3.md"]]),
    ],
)
def test_dispatch_queue_max_parallel_caps_layer_size(
    plans, capsys, max_parallel, expected
):
    for i in range(1, 4):
        _plan(plans, f"trp-{i}.md", seq=i, files=[f"f{i}.py"])

    assert _dispatch(plans, max_parallel=max_parallel) == 0
    assert _layers(capsys) == expected


def test_dispatch_queue_unknown_sequential_after_exits_1(plans, capsys):
    _plan(plans, "trp-a.md", seq=1, after="no-such-plan.md", files=["a.py"])

    assert _dispatch(plans) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "error: unknown sequential_after\n"


def test_dispatch_queue_sequential_after_cycle_exits_1_instead_of_hanging(
    plans, capsys
):
    a = plans / "trp-a.md"
    b = plans / "trp-b.md"
    _plan(plans, "trp-a.md", seq=1, after=str(b), files=["a.py"])
    _plan(plans, "trp-b.md", seq=2, after=str(a), files=["b.py"])

    assert _dispatch(plans) == 1
    assert capsys.readouterr().err == "error: unknown sequential_after\n"


def test_loop_guard_converts_a_hang_into_a_failure():
    def _spin() -> int:
        while True:
            pass

    with pytest.raises(TimeoutError, match="loop guard: no progress within 5s"):
        _run_guarded(_spin)


# --- _parse_counts / cmd_aggregate_counts ------------------------------------

COUNTS_LINE = (
    "COUNTS: MISSING={} | NON-COMPLIANT={} | OVER-TESTED={} | UNCLEAR={} | ADEQUATE={}"
)


def test_parse_counts_extracts_five_integers():
    text = "preamble\n" + COUNTS_LINE.format(1, 2, 3, 4, 5) + "\ntrailer\n"

    assert cli._parse_counts(text) == (1, 2, 3, 4, 5)


def test_parse_counts_tolerates_irregular_spacing():
    text = (
        "COUNTS:MISSING=10|NON-COMPLIANT=20  |  OVER-TESTED=0|UNCLEAR=7 | ADEQUATE=99"
    )

    assert cli._parse_counts(text) == (10, 20, 0, 7, 99)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "no counts here",
        "COUNTS: MISSING=1 | NON-COMPLIANT=2 | OVER-TESTED=3 | UNCLEAR=4",
        "COUNTS: MISSING=x | NON-COMPLIANT=2 | OVER-TESTED=3 | UNCLEAR=4 | ADEQUATE=5",
    ],
)
def test_parse_counts_returns_none_without_full_line(text):
    assert cli._parse_counts(text) is None


def _assess(tmp_path: Path, name: str, counts: tuple[int, ...], rows: list[str]):
    body = COUNTS_LINE.format(*counts) + "\n"
    if rows:
        body += "\n".join(["| Target | Verdict |", "| --- | --- |", *rows]) + "\n"
    path = tmp_path / name
    path.write_text(body, encoding="utf-8")
    return str(path)


def test_aggregate_counts_sums_each_of_five_columns(tmp_path, capsys):
    one = _assess(tmp_path, "one.md", (1, 2, 3, 4, 5), [])
    two = _assess(tmp_path, "two.md", (10, 20, 30, 40, 50), [])

    assert cli.cmd_aggregate_counts(argparse.Namespace(assess=[one, two])) == 0

    assert capsys.readouterr().out == (
        "COUNTS: MISSING=11 | NON-COMPLIANT=22 | OVER-TESTED=33 | "
        "UNCLEAR=44 | ADEQUATE=55\n"
    )


def test_aggregate_counts_merges_data_rows_and_drops_header_and_separator(
    tmp_path, capsys
):
    one = _assess(tmp_path, "one.md", (1, 0, 0, 0, 0), ["| `a#f` | MISSING |"])
    two = _assess(tmp_path, "two.md", (0, 1, 0, 0, 0), ["| `b#g` | UNCLEAR |"])

    assert cli.cmd_aggregate_counts(argparse.Namespace(assess=[one, two])) == 0

    assert capsys.readouterr().out.splitlines() == [
        "COUNTS: MISSING=1 | NON-COMPLIANT=1 | OVER-TESTED=0 | UNCLEAR=0 | ADEQUATE=0",
        "| Target | Verdict | Evidence |",
        "| --- | --- | --- |",
        "| `a#f` | MISSING |",
        "| `b#g` | UNCLEAR |",
    ]


def test_aggregate_counts_row_filter_drops_any_row_containing_target(tmp_path, capsys):
    # Characterization: the header filter is a substring test, so a legitimate
    # row whose text contains "Target" is dropped with the header.
    one = _assess(
        tmp_path,
        "one.md",
        (1, 0, 0, 0, 0),
        ["| `x#Target` | MISSING |", "| `x#keep` | MISSING |"],
    )

    assert cli.cmd_aggregate_counts(argparse.Namespace(assess=[one])) == 0

    assert capsys.readouterr().out.splitlines()[3:] == ["| `x#keep` | MISSING |"]


def test_aggregate_counts_parse_error_exits_1_and_prints_no_totals(tmp_path, capsys):
    good = _assess(tmp_path, "good.md", (1, 1, 1, 1, 1), [])
    bad = tmp_path / "bad.md"
    bad.write_text("no counts line\n", encoding="utf-8")

    rc = cli.cmd_aggregate_counts(argparse.Namespace(assess=[good, str(bad)]))

    assert rc == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"parse error: {bad}\n"


# --- main --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("argv", "handler", "expected_args"),
    [
        (
            ["packing-probes", "--plans-dir", "d"],
            "cmd_packing_probes",
            {"cmd": "packing-probes", "plans_dir": "d", "chunk": None},
        ),
        (
            ["packing-probes", "--plans-dir", "d", "--chunk", "c1"],
            "cmd_packing_probes",
            {"cmd": "packing-probes", "plans_dir": "d", "chunk": "c1"},
        ),
        (
            ["dispatch-queue", "--plans-dir", "d", "--max-parallel", "3"],
            "cmd_dispatch_queue",
            {"cmd": "dispatch-queue", "plans_dir": "d", "max_parallel": 3},
        ),
        (
            ["dispatch-queue", "--plans-dir", "d"],
            "cmd_dispatch_queue",
            {"cmd": "dispatch-queue", "plans_dir": "d", "max_parallel": 0},
        ),
        (
            ["aggregate-counts", "--assess", "a.md", "--assess", "b.md"],
            "cmd_aggregate_counts",
            {"cmd": "aggregate-counts", "assess": ["a.md", "b.md"]},
        ),
        (
            ["manifest-table", "--plans-dir", "d", "--iteration", "2"],
            "cmd_manifest_table",
            {"cmd": "manifest-table", "plans_dir": "d", "iteration": "2"},
        ),
    ],
)
def test_main_dispatches_subcommand_to_matching_handler(
    monkeypatch, argv, handler, expected_args
):
    calls: list[tuple[str, dict]] = []
    for name in (
        "cmd_packing_probes",
        "cmd_dispatch_queue",
        "cmd_aggregate_counts",
        "cmd_manifest_table",
    ):
        monkeypatch.setattr(
            cli,
            name,
            lambda args, _n=name: calls.append((_n, vars(args))) or 42,
        )
    monkeypatch.setattr(sys, "argv", ["endless_test_helpers", *argv])

    assert cli.main() == 42
    assert calls == [(handler, expected_args)]


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["unknown-cmd"],
        ["packing-probes"],
        ["dispatch-queue"],
        ["aggregate-counts"],
        ["manifest-table", "--plans-dir", "d"],
        ["manifest-table", "--iteration", "1"],
        ["dispatch-queue", "--plans-dir", "d", "--max-parallel", "many"],
    ],
)
def test_main_rejects_missing_or_invalid_args_with_exit_2(monkeypatch, argv):
    monkeypatch.setattr(sys, "argv", ["endless_test_helpers", *argv])

    with pytest.raises(SystemExit) as excinfo:
        cli.main()

    assert excinfo.value.code == 2


def test_main_end_to_end_returns_handler_exit_code(monkeypatch, plans, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["endless_test_helpers", "packing-probes", "--plans-dir", str(plans)],
    )

    assert cli.main() == 0
    assert capsys.readouterr().err == "ok: no plans\n"
