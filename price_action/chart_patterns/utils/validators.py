"""
IBSMTS - Price Action Validators
Version: 1.0

Validation helpers for OHLC / candlestick price-action data.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import isfinite
from typing import Any


REQUIRED_OHLC_FIELDS = (
    "open",
    "high",
    "low",
    "close",
)


def _to_number(value: Any) -> float | None:
    """Convert a value to a finite float."""

    try:
        number = float(value)
    except (TypeError, ValueError):
        return None

    if not isfinite(number):
        return None

    return number


def validate_candle(
    candle: Mapping[str, Any],
) -> bool:
    """
    Validate a single OHLC candle.

    Required:
        open, high, low, close

    Returns:
        True when the candle is structurally valid.
    """

    if not isinstance(candle, Mapping):
        return False

    values: dict[str, float] = {}

    for field in REQUIRED_OHLC_FIELDS:

        if field not in candle:
            return False

        number = _to_number(candle[field])

        if number is None:
            return False

        values[field] = number

    open_price = values["open"]
    high = values["high"]
    low = values["low"]
    close = values["close"]

    # High must be the highest price.
    if high < max(open_price, close):
        return False

    # Low must be the lowest price.
    if low > min(open_price, close):
        return False

    # A candle must have a positive range.
    if high <= low:
        return False

    return True


def validate_candles(
    candles: Sequence[Mapping[str, Any]],
    minimum: int = 1,
) -> bool:
    """
    Validate a sequence of OHLC candles.

    minimum:
        Minimum number of candles required.
    """

    if not isinstance(minimum, int) or minimum < 1:
        return False

    if not isinstance(candles, Sequence):
        return False

    if len(candles) < minimum:
        return False

    return all(
        validate_candle(candle)
        for candle in candles
    )


def validate_pattern_input(
    candles: Sequence[Mapping[str, Any]],
    required_candles: int = 1,
) -> bool:
    """
    Validate input before running a pattern detector.
    """

    return validate_candles(
        candles,
        minimum=required_candles,
    )


def validate_threshold(
    value: float,
    minimum: float = 0.0,
    maximum: float | None = None,
) -> bool:
    """
    Validate a numeric threshold.
    """

    number = _to_number(value)

    if number is None:
        return False

    if number < minimum:
        return False

    if maximum is not None and number > maximum:
        return False

    return True


def validate_ratio(
    value: float,
    minimum: float = 0.0,
) -> bool:
    """
    Validate a positive ratio used by pattern detectors.
    """

    return validate_threshold(
        value,
        minimum=minimum,
    )


def validate_ohlc_relationship(
    candle: Mapping[str, Any],
) -> bool:
    """
    Validate the fundamental OHLC relationship.

    high >= open/close >= low
    """

    if not validate_candle(candle):
        return False

    open_price = float(candle["open"])
    high = float(candle["high"])
    low = float(candle["low"])
    close = float(candle["close"])

    return (
        high >= open_price
        and high >= close
        and low <= open_price
        and low <= close
    )


def validate_pattern_name(
    pattern_name: str,
) -> bool:
    """
    Validate a pattern name.
    """

    if not isinstance(pattern_name, str):
        return False

    return bool(pattern_name.strip())


def validate_direction(
    direction: str,
) -> bool:
    """
    Validate a pattern direction.
    """

    if not isinstance(direction, str):
        return False

    return direction.upper() in {
        "BULLISH",
        "BEARISH",
        "NEUTRAL",
    }