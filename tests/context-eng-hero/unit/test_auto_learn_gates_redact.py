"""Security-control tests for auto_learn_script gates (path boundary) and redact."""

from __future__ import annotations

from pathlib import Path

import pytest
from auto_learn_script import gates
from auto_learn_script.gates import is_local_source_skill, under_roots
from auto_learn_script.redact import redact_secrets

SKILL_REL = Path("plugins") / "demo" / "skills" / "demo-skill" / "SKILL.md"


# --- gates._norm -----------------------------------------------------------


def test_norm_converts_backslashes_to_forward_slashes(tmp_path: Path) -> None:
    base = tmp_path.resolve().as_posix()
    # Windows-style separators in a posix path string must be normalized.
    raw = f"{base}\\sub\\file.txt"

    assert gates._norm(raw) == f"{base}/sub/file.txt"


def test_norm_falls_back_when_resolve_raises_oserror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(self: Path, *args: object, **kwargs: object) -> Path:
        raise OSError("resolve failed")

    monkeypatch.setattr(Path, "resolve", boom)

    result = gates._norm(f"{tmp_path.as_posix()}\\a\\b")

    # Fallback keeps the (backslash-normalized) unresolved path.
    assert result == f"{tmp_path.as_posix()}/a/b"


# --- gates.under_roots -----------------------------------------------------


def test_under_roots_sibling_sharing_prefix_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    evil = tmp_path / "ws-evil" / "x"

    assert under_roots(evil, [root]) is False


def test_under_roots_child_and_exact_root_are_accepted(tmp_path: Path) -> None:
    root = tmp_path / "ws"

    assert under_roots(root / "x" / "y", [root]) is True
    assert under_roots(root, [root]) is True


def test_under_roots_trailing_slash_root_keeps_boundary(tmp_path: Path) -> None:
    root_with_slash = f"{tmp_path.as_posix()}/ws/"

    assert under_roots(tmp_path / "ws" / "x", [root_with_slash]) is True
    assert under_roots(tmp_path / "ws-evil" / "x", [root_with_slash]) is False


def test_under_roots_empty_roots_is_false(tmp_path: Path) -> None:
    assert under_roots(tmp_path / "x", []) is False


def test_under_roots_matches_any_of_multiple_roots(tmp_path: Path) -> None:
    roots = [tmp_path / "a", tmp_path / "b"]

    assert under_roots(tmp_path / "b" / "f", roots) is True
    assert under_roots(tmp_path / "c" / "f", roots) is False


# --- gates.is_local_source_skill -------------------------------------------


def test_local_source_skill_accepts_skill_md_under_root(tmp_path: Path) -> None:
    assert is_local_source_skill(tmp_path / SKILL_REL, [tmp_path]) is True


@pytest.mark.parametrize(
    "rel",
    [
        Path("plugins") / "demo" / "skills" / "demo-skill" / "README.md",
        Path("plugins") / "demo" / "skills" / "demo-skill" / "SKILL.md.bak",
        Path("notes") / "SKILL.md",
    ],
    ids=["not-skill-md-readme", "skill-md-suffix", "skill-md-outside-skills-dir"],
)
def test_local_source_skill_rejects_non_skill_md(tmp_path: Path, rel: Path) -> None:
    assert is_local_source_skill(tmp_path / rel, [tmp_path]) is False


def test_local_source_skill_rejects_cache_path_under_root(tmp_path: Path) -> None:
    cached = (
        tmp_path / ".claude" / "plugins" / "cache" / "x" / "skills" / "s" / "SKILL.md"
    )

    assert is_local_source_skill(cached, [tmp_path]) is False


def test_local_source_skill_rejects_prefix_sibling_root(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    sibling_skill = tmp_path / "ws-evil" / SKILL_REL

    assert is_local_source_skill(sibling_skill, [root]) is False


# --- redact.redact_secrets -------------------------------------------------

# (id, text, secret literal that must not survive)
_REDACT_CASES = [
    (
        "authorization-bearer",
        "Authorization: Bearer abc123SECRETvalue",
        "abc123SECRETvalue",
    ),
    (
        "authorization-equals",
        "authorization=bearer abc123SECRETvalue",
        "abc123SECRETvalue",
    ),
    ("bare-bearer", "curl -H bearer tokenSECRET99 https://x", "tokenSECRET99"),
    ("api_key-equals", "api_key=SECRETVALUE123", "SECRETVALUE123"),
    ("api-key-colon", "api-key: SECRETVALUE123", "SECRETVALUE123"),
    ("password-colon", "password: hunter2hunter2", "hunter2hunter2"),
    ("access_token-equals", "access_token=SECRETVALUE123", "SECRETVALUE123"),
    ("flag-api-key", "run --api-key SECRETVALUE123 now", "SECRETVALUE123"),
    ("flag-token", "run --token SECRETVALUE123 now", "SECRETVALUE123"),
    ("flag-password", "run --password SECRETVALUE123 now", "SECRETVALUE123"),
    ("flag-secret", "run --secret SECRETVALUE123 now", "SECRETVALUE123"),
    ("flag-single-dash", "run -token SECRETVALUE123 now", "SECRETVALUE123"),
    ("sk-key", "key sk-abcdefghijklmnop1234", "sk-abcdefghijklmnop1234"),
    ("ghp-token", "gh ghp_abcdefghijklmnopqrstu1234", "ghp_abcdefghijklmnopqrstu1234"),
    ("slack-xoxb", "slack xoxb-1234567890-abcdefghij", "xoxb-1234567890-abcdefghij"),
    ("slack-xoxp", "slack xoxp-1234567890-abcdefghij", "xoxp-1234567890-abcdefghij"),
    ("google-aiza", "g AIzaSyA1234567890abcdefghij", "AIzaSyA1234567890abcdefghij"),
]


@pytest.mark.parametrize(
    ("text", "secret"),
    [pytest.param(t, s, id=i) for i, t, s in _REDACT_CASES],
)
def test_redact_secrets_scrubs_each_pattern(text: str, secret: str) -> None:
    out = redact_secrets(text)

    assert secret not in out
    assert "[REDACTED]" in out


def test_redact_secrets_keeps_label_and_scrubs_value() -> None:
    assert redact_secrets("api_key=SECRETVALUE123") == "api_key=[REDACTED]"
    assert redact_secrets("--token SECRETVALUE123") == "--token [REDACTED]"
    assert redact_secrets("xoxb-1234567890-abcdefghij") == "[REDACTED]"


def test_redact_secrets_scrubs_every_secret_in_mixed_text() -> None:
    text = "a=1 token=AAAA1111 then --password BBBB2222 and sk-abcdefghijklmnop1234"

    out = redact_secrets(text)

    for secret in ("AAAA1111", "BBBB2222", "sk-abcdefghijklmnop1234"):
        assert secret not in out
    assert out.startswith("a=1 token=[REDACTED]")


@pytest.mark.parametrize("empty", [None, ""], ids=["none", "empty"])
def test_redact_secrets_empty_input_returns_empty_string(empty: str | None) -> None:
    assert redact_secrets(empty) == ""


@pytest.mark.parametrize(
    "benign",
    [
        "hello world",
        "tokenization of text is fine",
        "see src/app/main.py line 42",
        "sk-short",
    ],
    ids=["plain", "token-prefix-word", "path", "short-sk"],
)
def test_redact_secrets_leaves_benign_text_unchanged(benign: str) -> None:
    assert redact_secrets(benign) == benign


def test_redact_secrets_sk_length_boundary() -> None:
    fifteen = "sk-" + "a" * 15
    sixteen = "sk-" + "a" * 16

    assert redact_secrets(fifteen) == fifteen
    assert redact_secrets(sixteen) == "[REDACTED]"
