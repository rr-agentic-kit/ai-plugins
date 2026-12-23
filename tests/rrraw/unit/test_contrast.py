"""Unit tests for s-ux contrast."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[3]
    / "plugins"
    / "rrraw"
    / "skills"
    / "s-ux"
    / "scripts"
)
sys.path.insert(0, str(SCRIPTS))

import contrast  # noqa: E402


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = contrast.main(list(argv))
    return code, json.loads(capsys.readouterr().out)


def test_passing_pair(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = _run(capsys, "--pair", "#000000", "#FFFFFF")
    assert code == 0
    assert payload == {
        "command": "contrast",
        "ok": True,
        "result": {
            "pairs": [
                {
                    "foreground": "#000000",
                    "background": "#ffffff",
                    "ratio": 21.0,
                    "passes": {
                        "aa_text": True,
                        "aa_large_text": True,
                        "non_text": True,
                        "aaa_text": True,
                        "aaa_large_text": True,
                    },
                }
            ]
        },
        "error": None,
    }


def test_failing_pair_is_still_a_completed_measurement(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, payload = _run(capsys, "--pair", "#cccccc", "#ffffff")
    assert code == 0
    assert payload["ok"] is True
    pair = payload["result"]["pairs"][0]
    assert pair["ratio"] == 1.6
    assert not any(pair["passes"].values())


def test_shorthand_and_optional_hash_match_the_long_form() -> None:
    short = contrast.measure("#1aF", "fff")
    assert short["foreground"] == "#11aaff"
    assert short == contrast.measure("#11aaff", "#ffffff")


def test_order_of_the_colors_does_not_change_the_ratio() -> None:
    assert contrast.contrast_ratio("#123", "#fed") == contrast.contrast_ratio(
        "#fed", "#123"
    )


@pytest.mark.parametrize(
    ("foreground", "shown", "aa_text"),
    [
        ("#767676", 4.54, True),
        ("#777777", 4.47, False),
        # 4.4999996: rounding would print 4.5 next to a failing flag.
        ("#6c7b67", 4.49, False),
    ],
)
def test_boundary_near_aa_text(foreground: str, shown: float, aa_text: bool) -> None:
    pair = contrast.measure(foreground, "#ffffff")
    assert pair["ratio"] == shown
    assert pair["passes"]["aa_text"] is aa_text
    assert pair["passes"]["aaa_large_text"] is aa_text
    assert pair["passes"]["aa_large_text"] is True
    assert pair["passes"]["aaa_text"] is False


def test_several_pairs_keep_their_order(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = _run(capsys, "--pair", "#000", "#fff", "--pair", "#fff", "#fff")
    assert code == 0
    assert [pair["ratio"] for pair in payload["result"]["pairs"]] == [21.0, 1.0]


@pytest.mark.parametrize(
    "color", ["#ggg", "#12345", "red", "", "#", "##fff", "#fff\n", "rgb(0,0,0)"]
)
def test_bad_color_exits_2(color: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = _run(capsys, "--pair", "#000", "#fff", "--pair", "#000", color)
    assert code == 2
    assert payload["ok"] is False
    assert payload["result"] is None
    assert "not a hex color" in payload["error"]


@pytest.mark.parametrize("color", ["#0008", "#00000080"])
def test_alpha_is_rejected(color: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = _run(capsys, "--pair", color, "#fff")
    assert code == 2
    assert "alpha" in payload["error"]


@pytest.mark.parametrize("argv", [[], ["--pair", "#000"], ["--nope"]])
def test_usage_error_is_json(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    code, payload = _run(capsys, *argv)
    assert code == 2
    assert payload["command"] == "contrast"
    assert payload["ok"] is False
    assert payload["error"]


def test_exit_code_reaches_the_shell() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "contrast.py"), "--pair", "#000", "nope"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2
    assert json.loads(done.stdout)["ok"] is False
    assert done.stderr == ""
