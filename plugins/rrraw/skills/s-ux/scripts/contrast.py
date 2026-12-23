#!/usr/bin/env python3
"""WCAG 2.2 contrast ratio for pairs of opaque hex colors.

  python3 contrast.py --pair <fg> <bg> [--pair <fg> <bg> ...]

Colors: #rgb or #rrggbb, "#" optional. Stdout: JSON envelope.
Exit 0 when every pair was measured, also when a pair fails; 2 = bad color or usage.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from typing import Any, NoReturn

_COMMAND = "contrast"
_HEX_RE = re.compile(r"#?([0-9a-fA-F]+)")

# WCAG 2.2 minimum ratios: SC 1.4.3 (AA text), 1.4.11 (non-text), 1.4.6 (AAA text).
_THRESHOLDS = {
    "aa_text": 4.5,
    "aa_large_text": 3.0,
    "non_text": 3.0,
    "aaa_text": 7.0,
    "aaa_large_text": 4.5,
}


class ContrastError(ValueError):
    """Bad color or bad command line."""


class _Parser(argparse.ArgumentParser):
    """Raises on a usage error, so stdout stays JSON."""

    def error(self, message: str) -> NoReturn:
        raise ContrastError(message)


def _normalize(color: str) -> str:
    """Return the color as lowercase ``#rrggbb``."""
    match = _HEX_RE.fullmatch(color)
    digits = match.group(1).lower() if match else ""
    if len(digits) in (4, 8):
        raise ContrastError(
            f"color with alpha: {color!r}; its contrast depends on what is behind "
            "it, so pass the blended opaque color"
        )
    if len(digits) == 3:
        digits = "".join(digit * 2 for digit in digits)
    if len(digits) != 6:
        raise ContrastError(f"not a hex color (#rgb or #rrggbb): {color!r}")
    return f"#{digits}"


def _linear(channel: int) -> float:
    """One sRGB channel, 0 to 255, as linear light, as WCAG 2.2 defines it."""
    value = channel / 255
    if value <= 0.04045:
        return value / 12.92
    return float(((value + 0.055) / 1.055) ** 2.4)


def _luminance(color: str) -> float:
    """WCAG 2.2 relative luminance of a ``#rrggbb`` color; the constants are its own."""
    red, green, blue = (_linear(int(color[i : i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _ratio(first: str, second: str) -> float:
    """Unrounded WCAG 2.2 contrast ratio, 1 to 21, of two ``#rrggbb`` colors."""
    darker, lighter = sorted((_luminance(first), _luminance(second)))
    return (lighter + 0.05) / (darker + 0.05)


def measure(foreground: str, background: str) -> dict[str, Any]:
    """Ratio and pass flags of one pair.

    The flags use the unrounded ratio. The printed one is cut to two decimals, so it
    never shows a threshold that the pair misses.
    """
    foreground, background = _normalize(foreground), _normalize(background)
    ratio = _ratio(foreground, background)
    return {
        "foreground": foreground,
        "background": background,
        "ratio": math.floor(ratio * 100) / 100,
        "passes": {name: ratio >= minimum for name, minimum in _THRESHOLDS.items()},
    }


def _emit(result: dict[str, Any] | None, error: str | None) -> None:
    envelope = {
        "command": _COMMAND,
        "ok": error is None,
        "result": result,
        "error": error,
    }
    print(json.dumps(envelope))


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(description="WCAG contrast ratio for pairs of opaque hex colors")
    parser.add_argument(
        "--pair",
        nargs=2,
        action="append",
        required=True,
        metavar=("FG", "BG"),
        help="Text or UI color, then the color behind it; repeatable",
    )
    try:
        args = parser.parse_args(argv)
        pairs = [
            measure(foreground, background) for foreground, background in args.pair
        ]
    except ContrastError as exc:
        _emit(None, str(exc))
        return 2
    _emit({"pairs": pairs}, None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
