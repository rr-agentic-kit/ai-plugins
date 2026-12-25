from __future__ import annotations

import re
from typing import Final, Literal, TypedDict

Voice = Literal["you", "keep", "active"]
Tone = Literal["plain", "firm", "warm"]


class RegisterSignals(TypedDict):
    you_rate: float
    we_rate: float
    i_rate: float
    hedge_rate: float
    contraction_rate: float
    word_count: int


class RegisterSuggestion(TypedDict):
    voice: Voice
    tone: Tone
    confidence: float
    signals: RegisterSignals


_VOICE_DOMINANT_RATE: Final[float] = 0.02
_VOICE_YOU_BASE_CONF: Final[float] = 0.6
_VOICE_YOU_RATE_WEIGHT: Final[float] = 10.0
_VOICE_YOU_MAX_CONF: Final[float] = 0.95
_VOICE_WE_CONF: Final[float] = 0.75
_VOICE_LOW_PRONOUN_RATE: Final[float] = 0.005
_VOICE_ACTIVE_HIGH_CONF: Final[float] = 0.65
_VOICE_ACTIVE_LOW_CONF: Final[float] = 0.55

_TONE_HIGH_HEDGE_RATE: Final[float] = 0.03
_TONE_HIGH_HEDGE_CONF: Final[float] = 0.6
_TONE_FIRM_MAX_HEDGE: Final[float] = 0.008
_TONE_FIRM_MAX_CONTRACTION: Final[float] = 0.01
_TONE_FIRM_BASE_CONF: Final[float] = 0.7
_TONE_FIRM_HEDGE_WEIGHT: Final[float] = 20.0
_TONE_WARM_MIN_CONTRACTION: Final[float] = 0.015
_TONE_WARM_BASE_CONF: Final[float] = 0.65
_TONE_WARM_CONTRACTION_WEIGHT: Final[float] = 8.0
_TONE_MAX_CONF: Final[float] = 0.9
_TONE_PLAIN_CONF: Final[float] = 0.7

_HEDGE_PATTERN = re.compile(
    r"\b(?:perhaps|maybe|might|could|seems?|appears?|likely|somewhat|relatively|"
    r"it is important to note that|kindly|as discussed)\b",
    re.IGNORECASE,
)
_CONTRACTION_PATTERN = re.compile(
    r"\b(?:don't|won't|can't|isn't|aren't|wasn't|weren't|hasn't|haven't|hadn't|"
    r"wouldn't|shouldn't|couldn't|mustn't|it's|that's|there's|we're|you're|I'm|"
    r"they're|we've|you've|I've|they've|we'll|you'll|I'll|they'll)\b",
    re.IGNORECASE,
)
_YOU_PATTERN = re.compile(r"\byou\b", re.IGNORECASE)
_WE_PATTERN = re.compile(r"\bwe\b", re.IGNORECASE)
_I_PATTERN = re.compile(r"\bI\b")


def _rate(count: int, words: int) -> float:
    if words == 0:
        return 0.0
    return count / words


def _classify_voice(
    you_rate: float, we_rate: float, i_rate: float
) -> tuple[Voice, float]:
    if you_rate >= _VOICE_DOMINANT_RATE and you_rate >= max(we_rate, i_rate):
        conf = min(
            _VOICE_YOU_MAX_CONF,
            _VOICE_YOU_BASE_CONF + you_rate * _VOICE_YOU_RATE_WEIGHT,
        )
        return "you", conf
    if we_rate >= _VOICE_DOMINANT_RATE and we_rate > i_rate:
        return "keep", _VOICE_WE_CONF
    is_low_pronoun = (
        you_rate < _VOICE_LOW_PRONOUN_RATE and we_rate < _VOICE_LOW_PRONOUN_RATE
    )
    return "active", (
        _VOICE_ACTIVE_HIGH_CONF if is_low_pronoun else _VOICE_ACTIVE_LOW_CONF
    )


def _classify_tone(hedge_rate: float, contraction_rate: float) -> tuple[Tone, float]:
    if hedge_rate >= _TONE_HIGH_HEDGE_RATE:
        return "plain", _TONE_HIGH_HEDGE_CONF
    if (
        hedge_rate <= _TONE_FIRM_MAX_HEDGE
        and contraction_rate < _TONE_FIRM_MAX_CONTRACTION
    ):
        conf = min(
            _TONE_MAX_CONF,
            _TONE_FIRM_BASE_CONF
            + (_TONE_FIRM_MAX_CONTRACTION - hedge_rate) * _TONE_FIRM_HEDGE_WEIGHT,
        )
        return "firm", conf
    if contraction_rate >= _TONE_WARM_MIN_CONTRACTION:
        conf = min(
            _TONE_MAX_CONF,
            _TONE_WARM_BASE_CONF + contraction_rate * _TONE_WARM_CONTRACTION_WEIGHT,
        )
        return "warm", conf
    return "plain", _TONE_PLAIN_CONF


def suggest_register_text(text: str) -> RegisterSuggestion:
    words = len(text.split())
    you_count = len(_YOU_PATTERN.findall(text))
    we_count = len(_WE_PATTERN.findall(text))
    i_count = len(_I_PATTERN.findall(text))
    hedge_count = len(_HEDGE_PATTERN.findall(text))
    contraction_count = len(_CONTRACTION_PATTERN.findall(text))

    you_rate = _rate(you_count, words)
    we_rate = _rate(we_count, words)
    i_rate = _rate(i_count, words)
    hedge_rate = _rate(hedge_count, words)
    contraction_rate = _rate(contraction_count, words)

    voice, voice_confidence = _classify_voice(you_rate, we_rate, i_rate)
    tone, tone_confidence = _classify_tone(hedge_rate, contraction_rate)

    confidence = round(min(voice_confidence, tone_confidence), 2)

    return {
        "voice": voice,
        "tone": tone,
        "confidence": confidence,
        "signals": {
            "you_rate": round(you_rate, 4),
            "we_rate": round(we_rate, 4),
            "i_rate": round(i_rate, 4),
            "hedge_rate": round(hedge_rate, 4),
            "contraction_rate": round(contraction_rate, 4),
            "word_count": words,
        },
    }
