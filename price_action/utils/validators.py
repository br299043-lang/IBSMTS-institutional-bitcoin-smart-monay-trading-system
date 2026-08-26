"""
IBSMTS - Pattern Input Validators
Version: 1.0

Validation helpers shared by Price Action detectors.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


REQUIRED_OHLC_FIELDS = (
    "open",
    "high",
    "low",
    "close",
)


def validate_candle(candle: Mapping[str, Any]) -> bool:
    """
    Validate one OHLC candle.

    Returns
    -------
    bool
        True when the candle contains valid OHLC data.
    """

    if not isinstance(candle, Mapping):
        return False

    if any(field not in candle for field in REQUIRED_OHLC_FIELDS):
        return False

    try:
        open_price = float(candle["open"])
        high = float(candle["high"])
        low = float(candle["low"])
        close = float(candle["close"])
    except (TypeError, ValueError):
        return False

    values = (
        open_price,
        high,
        low,
        close,
    )

    for value in values:
        if not _is_finite(value):
            return False

    if high <= low:
        return False

    if high < max(open_price, close):
        return False

    if low > min(open_price, close):
        return False

    return True


def validate_pattern_input(
    candles: Sequence[Mapping[str, Any]],
    required_candles: int = 1,
) -> bool:
    """
    Validate candle sequence used by a pattern detector.

    Parameters
    ----------
    candles:
        Sequence of OHLC candle mappings.

    required_candles:
        Minimum number of candles required.

    Returns
    -------
    bool
        True when input is valid.
    """

    if required_candles < 1:
        return False

    if candles is None:
        return False

    if not isinstance(candles, Sequence):
        return False

    if isinstance(candles, (str, bytes)):
        return False

    if len(candles) < required_candles:
        return False

    for candle in candles:
        if not validate_candle(candle):
            return False

    return True


def _is_finite(value: float) -> bool:
    """Return True when a number is finite."""

    return value == value and abs(value) != float("inf")