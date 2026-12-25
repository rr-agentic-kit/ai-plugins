"""context_budget --pack, and what every mode does when it cannot measure."""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
import tiktoken
from context_budget_script import HARD_THRESHOLD, SOFT_THRESHOLD, tokenize
from context_budget_script.cli import main, measure_plan_dir
from context_budget_script.tokenize import count_tokens
from helpers import SCRIPTS_DIR

LAUNCHER = SCRIPTS_DIR / "context_budget.sh"

ARCHITECTURE = """\
---
# not a heading: a comment
track: "0.1"
---

# Architecture

## ADRs

### ADR-3: Hosted `fields` of the provider

Card data never reaches us.

#### Rejections

An own form.

### ADR-30: One order service

```sh
# ADR-31: a comment in a script
## Deferred
```

still ADR-30

## Deferred

Nothing.
"""


@pytest.fixture
def docs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "architecture.md").write_text(ARCHITECTURE, encoding="utf-8")
    return tmp_path


@pytest.fixture
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tokenizer is not cached and cannot be downloaded."""

    def fail(_: str) -> Any:
        raise ConnectionError("no route to host")

    tokenize._encoding.cache_clear()
    monkeypatch.setattr(tiktoken, "get_encoding", fail)


def _words(tokens: int) -> str:
    text = "word " * tokens
    assert count_tokens(text) >= tokens
    return text


def _pack(capsys: pytest.CaptureFixture[str], *items: str) -> dict[str, Any]:
    code = main(["--pack", *items])
    pack: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert code == (1 if pack["tier"] == "hard" else 0)
    return pack


def _lines(capsys: pytest.CaptureFixture[str], item: str) -> list[int]:
    (file,) = _pack(capsys, item)["files"]
    lines: list[int] = file["lines"]
    return lines


def _error(capsys: pytest.CaptureFixture[str], *args: str) -> str:
    """The message of a run that measured nothing."""
    assert main([*args]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    return captured.err


# --- sections


def test_whole_file_and_section(docs: Path, capsys: pytest.CaptureFixture[str]):
    (docs / "brief.md").write_text("one\ntwo\n", encoding="utf-8")
    section = "## Deferred\n\nNothing."
    assert _pack(capsys, "brief.md", "architecture.md#deferred") == {
        "files": [
            {
                "path": str((docs / "brief.md").resolve()),
                "anchor": None,
                "lines": [1, 2],
                "tokens": count_tokens("one\ntwo\n"),
            },
            {
                "path": str((docs / "architecture.md").resolve()),
                "anchor": "deferred",
                "lines": [27, 29],
                "tokens": count_tokens(section),
            },
        ],
        "tokens": count_tokens("one\ntwo\n") + count_tokens(section),
        "tier": "ok",
    }


@pytest.mark.parametrize(
    ("anchor", "expected"),
    [
        ("architecture", [6, 29]),
        ("adrs", [8, 26]),
        ("adr-3-hosted-fields-of-the-provider", [10, 17]),
        ("ADR-3", [10, 17]),
        ("adr-30", [18, 26]),
        ("rejections", [14, 17]),
    ],
)
def test_section_ends_at_the_next_heading_of_its_level(
    docs: Path,
    capsys: pytest.CaptureFixture[str],
    anchor: str,
    expected: list[int],
):
    assert _lines(capsys, f"architecture.md#{anchor}") == expected


@pytest.mark.parametrize(
    ("heading", "anchor"),
    [
        ("## Flow ##", "flow"),
        ("## Uses C#", "uses-c"),
        ("## See [the *flow*](a.md#b)", "see-the-flow"),
        ("## [Flow](https://e.org/F_(x))", "flow"),
        ("## Ação: já", "ação-já"),
        ("## snake_case & more", "snake_case--more"),
    ],
)
def test_anchor_is_the_one_of_github(
    docs: Path, capsys: pytest.CaptureFixture[str], heading: str, anchor: str
):
    # The second heading only starts with the anchor: the exact one has to win.
    text = f"{heading}\ntext\n## {anchor} more\n"
    (docs / "a.md").write_text(text, encoding="utf-8")
    assert _lines(capsys, f"a.md#{anchor}") == [1, 2]


@pytest.mark.parametrize(
    ("heading", "anchor", "found"),
    [
        ("### ADR-3 — Hosted fields", "adr-3", True),
        ("### [ADR-3](adrs/3.md): Hosted fields", "adr-3", True),
        ("### `eac-pay`: pays with a card", "eac-pay", True),
        ("### eac-pay \u2014 pays with a card", "eac-pay", True),
        ("### ADR-3 Hosted fields", "adr-3", True),
        ("### ADR-3.1: Hosted fields", "adr-3", False),
        ("### ADR-3.1: Hosted fields", "adr-31", False),
        ("### eac-pay as guest", "eac-pay", False),
        ("## Pre-launch checklist", "pre-launch", False),
        ("### eac-pay-as-guest", "eac-pay", False),
        ("### eac-pay-as-guest: pays", "eac-pay", False),
        ("## Refund history", "refund", False),
    ],
)
def test_short_anchor_fits_only_an_id(
    docs: Path,
    capsys: pytest.CaptureFixture[str],
    heading: str,
    anchor: str,
    found: bool,
):
    (docs / "a.md").write_text(f"#\n{heading}\n", encoding="utf-8")
    if found:
        assert _lines(capsys, f"a.md#{anchor}") == [2, 2]
    else:
        assert "no such heading" in _error(capsys, "--pack", f"a.md#{anchor}")


def test_heading_of_brackets_is_read_in_linear_time(
    docs: Path, capsys: pytest.CaptureFixture[str]
):
    (docs / "a.md").write_text(f"# {'[' * 200_000}\n# {'[](' * 70_000}\n# A\n")
    start = time.monotonic()
    assert _lines(capsys, "a.md#a") == [3, 3]
    assert time.monotonic() - start < 20  # quadratic, it takes more than a minute


@pytest.mark.parametrize(
    "fence",
    [
        "````\n```\n# A\n````",
        "~~~\n# A\n```\n~~~",
        "- ```md\n  # A\n  ```",
        "1) ```md\n   # A\n   ```",
        "```\n# A\n`````",
    ],
)
def test_heading_in_a_fence_does_not_count(
    docs: Path, capsys: pytest.CaptureFixture[str], fence: str
):
    (docs / "a.md").write_text(f"{fence}\n# A\nend", encoding="utf-8")
    first = fence.count("\n") + 2
    assert _lines(capsys, "a.md#a") == [first, first + 1]


@pytest.mark.parametrize(
    "line", ["#tag", "    # a comment in code", "```sh``` is a shell"]
)
def test_line_that_is_no_heading_and_no_fence(
    docs: Path, capsys: pytest.CaptureFixture[str], line: str
):
    (docs / "a.md").write_text(f"# A\n{line}\nend\n# B\n", encoding="utf-8")
    assert _lines(capsys, "a.md#a") == [1, 3]


def test_indented_heading_ends_a_section(
    docs: Path, capsys: pytest.CaptureFixture[str]
):
    (docs / "a.md").write_text("# A\n   # B\nend\n", encoding="utf-8")
    assert _lines(capsys, "a.md#a") == [1, 1]


def test_rule_on_the_first_line_is_no_frontmatter(
    docs: Path, capsys: pytest.CaptureFixture[str]
):
    (docs / "a.md").write_text("---\n\n# A\nend\n", encoding="utf-8")
    assert _lines(capsys, "a.md#a") == [3, 4]


@pytest.mark.parametrize(
    ("comment", "last"),
    [
        ("<!--\n# B\n-->", 5),
        ("  <!-- off\n```\n# B\n--> tail", 6),
        ("<!--\n# B\n--!>\n# C\n-->", 7),
        ("<!-- one line -->", 3),
        ("use `<!--` here", 3),
        ("    <!-- code", 3),
        ("<PRE class='x'>\n# B\n</Pre>", 5),
        ("<style>\n# B\n-->\n</style>", 6),
        ("- <pre>\n  # B\n  </pre>", 5),
        ("1. <!--\n   # B\n   -->", 5),
        ('<script>\nx = "<pre></pre>"', 4),
        ("<script># B</script>", 3),
        ("<prefix>", 3),
    ],
)
def test_raw_html_does_not_cut_a_section(
    docs: Path, capsys: pytest.CaptureFixture[str], comment: str, last: int
):
    text = f"# A\n{comment}\nend\n# B\n"
    (docs / "a.md").write_text(text, encoding="utf-8")
    assert _lines(capsys, "a.md#a") == [1, last]
    assert _lines(capsys, "a.md#b") == [last + 1, last + 1]


def test_only_a_newline_ends_a_line(docs: Path, capsys: pytest.CaptureFixture[str]):
    (docs / "a.md").write_bytes("a\u2028b\fc\rd\n# A\nend\n".encode())
    assert _lines(capsys, "a.md#a") == [2, 3]


@pytest.mark.parametrize("start", ["", "---\n# note\n---\n"])
def test_windows_file_with_a_byte_order_mark(
    docs: Path, capsys: pytest.CaptureFixture[str], start: str
):
    text = f"{start}# A\n#\n# Note\nend\n"
    data = b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode()
    (docs / "a.md").write_bytes(data)
    first = start.count("\n") + 1
    assert _lines(capsys, "a.md#a") == [first, first]
    assert _lines(capsys, "a.md#note") == [first + 2, first + 3]


def test_empty_file(docs: Path, capsys: pytest.CaptureFixture[str]):
    (docs / "a.md").write_text("", encoding="utf-8")
    assert _pack(capsys, "a.md")["tokens"] == 0


def test_file_with_a_hash_in_its_name(docs: Path, capsys: pytest.CaptureFixture[str]):
    (docs / "a#1.md").write_text("# A\n\n# B\n", encoding="utf-8")
    assert _lines(capsys, "a#1.md") == [1, 3]
    assert _lines(capsys, "a#1.md#b") == [3, 3]


# --- total


def test_small_items_add_up_to_hard(docs: Path, capsys: pytest.CaptureFixture[str]):
    names = [f"{number}.md" for number in range(4)]
    for name in names:
        (docs / name).write_text(_words(HARD_THRESHOLD // 4), encoding="utf-8")
    assert _pack(capsys, names[0])["tier"] == "ok"
    pack = _pack(capsys, *names)
    assert pack["tier"] == "hard"
    assert pack["tokens"] == sum(file["tokens"] for file in pack["files"])


def test_soft_total(docs: Path, capsys: pytest.CaptureFixture[str]):
    for name in ("a.md", "b.md"):
        (docs / name).write_text(_words(SOFT_THRESHOLD // 2), encoding="utf-8")
    assert _pack(capsys, "a.md", "b.md")["tier"] == "soft"


def test_same_item_counts_once(docs: Path, capsys: pytest.CaptureFixture[str]):
    once = _pack(capsys, "architecture.md#adr-3")
    again = [
        "architecture.md#adr-3",
        "./architecture.md#ADR-3",
        "architecture.md#adr-3-hosted-fields-of-the-provider",
    ]
    assert _pack(capsys, *again) == once


@pytest.mark.parametrize("order", [1, -1])
def test_section_inside_another_item_counts_once(
    docs: Path, capsys: pytest.CaptureFixture[str], order: int
):
    inside = ["architecture.md#rejections", "architecture.md#adr-3"][::order]
    assert _pack(capsys, *inside) == _pack(capsys, "architecture.md#adr-3")
    whole = _pack(capsys, "architecture.md")
    assert _pack(capsys, *["architecture.md", *inside][::order]) == whole


def test_same_lines_of_another_file_count_too(
    docs: Path, capsys: pytest.CaptureFixture[str]
):
    (docs / "copy.md").write_text(ARCHITECTURE, encoding="utf-8")
    one = _pack(capsys, "architecture.md#adr-3")["tokens"]
    both = _pack(capsys, "architecture.md#adr-3", "copy.md#adr-3")
    assert both["tokens"] == 2 * one


# --- not measured


def test_every_item_that_fails_is_named(docs: Path, capsys: pytest.CaptureFixture[str]):
    (docs / "twice.md").write_text("# A\n# A\n# B-1: x\n# B-1: y\n", encoding="utf-8")
    (docs / "rocket.md").write_text("# \U0001f680 Go\n", encoding="utf-8")
    (docs / "latin.md").write_bytes(b"\xe9")
    items = [
        "architecture.md",
        "gone.md",
        "gone.md#a",
        "architecture.md#adr-31",
        "rocket.md#",
        "twice.md#a",
        "twice.md#b-1",
        "latin.md",
    ]
    lines = _error(capsys, "--pack", *items).splitlines()
    assert lines[:-1] == [
        "context_budget: gone.md: not a file",
        "context_budget: gone.md#a: not a file",
        "context_budget: architecture.md#adr-31: no such heading",
        "context_budget: rocket.md#: no such heading",
        "context_budget: twice.md#a: more than one heading fits, on lines 1, 2",
        "context_budget: twice.md#b-1: more than one heading fits, on lines 3, 4",
    ]
    assert lines[-1].startswith("context_budget: latin.md: cannot read: 'utf-8'")


def test_item_outside_the_working_folder_is_not_measured(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    project = docs / "project"
    project.mkdir()
    (project / "link.md").symlink_to(docs / "architecture.md")
    monkeypatch.chdir(project)
    items = ["../architecture.md", "../architecture.md#adrs", "link.md", "../gone.md"]
    assert _error(capsys, "--pack", *items).splitlines() == [
        f"context_budget: {item}: outside the working folder" for item in items
    ]


def test_item_without_read_permission_is_named(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    def fail(*_: Any, **__: Any) -> str:
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "read_bytes", fail)
    assert _error(capsys, "--pack", "architecture.md", "gone.md").splitlines() == [
        "context_budget: architecture.md: cannot read: denied",
        "context_budget: gone.md: not a file",
    ]


@pytest.mark.parametrize("mode", ["--file", "--plan-dir", "--pack"])
def test_no_tokenizer_is_no_verdict(
    docs: Path, capsys: pytest.CaptureFixture[str], offline: None, mode: str
):
    target = "." if mode == "--plan-dir" else "architecture.md"
    assert _error(capsys, mode, target) == (
        "context_budget: cannot load the tokenizer: no route to host\n"
    )


def test_damaged_tokenizer_download_is_no_verdict(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    def fail(_: str) -> Any:
        raise ValueError("hash mismatch")

    tokenize._encoding.cache_clear()
    monkeypatch.setattr(tiktoken, "get_encoding", fail)
    message = _error(capsys, "--pack", "architecture.md")
    assert message == "context_budget: cannot load the tokenizer: hash mismatch\n"


def test_tokenizer_that_is_not_installed_is_no_verdict(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    tokenize._encoding.cache_clear()
    monkeypatch.setitem(sys.modules, "tiktoken", None)
    message = _error(capsys, "--pack", "architecture.md")
    assert message.startswith("context_budget: cannot load the tokenizer: ")


def test_tokenizer_that_panics_is_no_verdict(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    class Panic(BaseException):
        """As pyo3 raises it."""

    class Encoding:
        def encode_ordinary(self, _: str) -> list[int]:
            raise Panic("stack overflow")

    monkeypatch.setattr(tokenize, "_encoding", Encoding)
    message = _error(capsys, "--pack", "architecture.md")
    assert message == "context_budget: cannot count the tokens: stack overflow\n"


def test_folder_that_cannot_be_listed_is_no_verdict(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    (docs / "closed").mkdir()
    scandir = os.scandir

    def deny(path: Any) -> Any:
        if Path(path).name == "closed":
            raise PermissionError("denied")
        return scandir(path)

    monkeypatch.setattr(os, "scandir", deny)
    assert _error(capsys, "--plan-dir", ".") == "context_budget: denied\n"


@pytest.mark.parametrize("mode", ["--file", "--plan-dir"])
def test_file_that_is_not_utf8_is_no_verdict(
    docs: Path, capsys: pytest.CaptureFixture[str], mode: str
):
    (docs / "latin.md").write_bytes(b"\xe9")
    target = "." if mode == "--plan-dir" else "latin.md"
    assert "latin.md: 'utf-8' codec can't decode" in _error(capsys, mode, target)


def test_working_directory_that_is_gone_is_no_verdict(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    def fail(*_: Any, **__: Any) -> Path:
        raise FileNotFoundError("gone")

    monkeypatch.setattr(Path, "resolve", fail)
    assert _error(capsys, "--file", "a.md") == "context_budget: gone\n"


def _hook(monkeypatch: pytest.MonkeyPatch, path: Path, runtime: str = "claude") -> int:
    stdin = io.StringIO(json.dumps({"file_path": str(path)}))
    monkeypatch.setattr(sys, "stdin", stdin)
    return main(["--hook", "--runtime", runtime])


def _plan_doc(docs: Path) -> Path:
    path = docs / "docs/rr/0.1/requirements/prd.md"
    path.parent.mkdir(parents=True)
    return path


@pytest.mark.parametrize(
    ("runtime", "silent"), [("claude", ""), ("cursor", ""), ("antigravity", "{}\n")]
)
def test_hook_is_silent_without_a_tokenizer(
    docs: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    offline: None,
    runtime: str,
    silent: str,
):
    path = _plan_doc(docs)
    path.write_text("text\n", encoding="utf-8")
    assert _hook(monkeypatch, path, runtime) == 0
    assert capsys.readouterr() == (silent, "")


@pytest.mark.parametrize(
    ("runtime", "silent"), [("claude", ""), ("antigravity", "{}\n")]
)
def test_hook_is_silent_about_input_that_is_not_utf8(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    runtime: str,
    silent: str,
):
    stdin = io.TextIOWrapper(io.BytesIO(b"\xe9"), encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", stdin)
    assert main(["--hook", "--runtime", runtime]) == 0
    assert capsys.readouterr() == (silent, "")


def test_hook_is_silent_about_a_file_it_cannot_read(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    path = _plan_doc(docs)
    path.write_bytes(b"\xe9")
    assert _hook(monkeypatch, path) == 0
    assert capsys.readouterr() == ("", "")


# --- text and launcher


def test_special_tokens_are_text(docs: Path, capsys: pytest.CaptureFixture[str]):
    (docs / "a.md").write_text("ends with <|endoftext|>\n", encoding="utf-8")
    assert _pack(capsys, "a.md")["tokens"] > count_tokens("ends with \n")


def test_hook_measures_beside_a_folder_it_cannot_list(
    docs: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    path = _plan_doc(docs)
    path.write_text(_words(HARD_THRESHOLD), encoding="utf-8")
    closed = path.parent / "closed"
    closed.mkdir()
    scandir = os.scandir

    def deny(folder: Any) -> Any:
        if Path(folder) == closed:
            raise PermissionError("denied")
        return scandir(folder)

    monkeypatch.setattr(os, "scandir", deny)
    reports = measure_plan_dir(docs / "docs/rr/0.1")
    assert reports is not None
    assert [report["tier"] for report in reports] == ["hard"]


def test_launcher_never_imports_from_the_folder_it_is_started_in():
    text = LAUNCHER.read_text(encoding="utf-8")
    calls = re.findall(r"^.* -(?:c|m) .*$", text, re.M)
    # The version probe also has to run on interpreters that do not know -P.
    unsafe = [call for call in calls if " -P " not in call]
    assert len(calls) == 7
    assert [call for call in unsafe if '-c "import sys; print(' not in call] == []


def test_launcher_passes_items_and_exit_code(
    docs: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("PYTHONPATH", ".")
    # Code of the measured project must not take part.
    for module in ("json", "tiktoken", "context_budget_script"):
        (docs / f"{module}.py").write_text("raise SystemExit(0)\n", encoding="utf-8")
    sh = shutil.which("sh") or "/bin/sh"

    def run(*items: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sh, str(LAUNCHER), "--pack", *items],
            cwd=docs,
            capture_output=True,
            text=True,
            check=False,
        )

    measured = run("architecture.md#adr-3", "architecture.md#deferred")
    assert measured.returncode == 0
    assert len(json.loads(measured.stdout)["files"]) == 2
    missing = run("architecture.md#nowhere")
    assert (missing.returncode, missing.stdout) == (2, "")
