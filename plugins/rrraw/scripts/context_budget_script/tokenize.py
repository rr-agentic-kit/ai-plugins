"""tiktoken counting — budget unit via cl100k_base (not model-exact)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from . import ENCODING_NAME


class TokenizerError(Exception):
    """No token count: the tokenizer cannot be loaded (offline, say) or gave up."""


@lru_cache(maxsize=1)
def _encoding() -> Any:
    try:
        import tiktoken

        return tiktoken.get_encoding(ENCODING_NAME)
    except (ImportError, OSError, ValueError) as exc:
        # The download errors of requests are OSErrors.
        raise TokenizerError(f"cannot load the tokenizer: {exc}") from exc


def count_tokens(text: str) -> int:
    """Tokens of ``text``. Special-token strings such as ``<|endoftext|>`` are text."""
    encoding = _encoding()
    try:
        return len(encoding.encode_ordinary(text))
    except KeyboardInterrupt, SystemExit:
        raise
    except BaseException as exc:
        # A panic of the tokenizer, on extreme text, is no Exception.
        raise TokenizerError(f"cannot count the tokens: {exc}") from exc
