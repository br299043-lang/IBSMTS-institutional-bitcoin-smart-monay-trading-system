"""
IBSMTS - Candle Utilities
Version: 1.0

Reusable OHLC candle geometry calculations.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def _ohlc(candle: Mapping[str, Any]) -> tuple[float, float, float, float]:
    """Extract and validate OHLC values from a candle."""

    try:
        open_price = float(candle["open"])
        high = float(candle["high"])
        low = float(candle["low"])
        close = float(candle["close"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            "Candle must contain valid open, high, low and close values."
        ) from exc

    if high <= low:
        raise ValueError("Candle high must be greater than low.")

    if high < max(open_price, close):
        raise ValueError("Candle high cannot be below open or close.")

    if low > min(open_price, close):
        raise ValueError("Candle low cannot be above open or close.")

    return open_price, high, low, close


def candle_range(candle: Mapping[str, Any]) -> float:
    """Return the total candle range."""

    _, high, low, _ = _ohlc(candle)
    return high - low


def candle_body(candle: Mapping[str, Any]) -> float:
    """Return the absolute candle body size."""

    open_price, _, _, close = _ohlc(candle)
    return abs(close - open_price)


def upper_wick(candle: Mapping[str, Any]) -> float:
    """Return the upper wick size."""

    open_price, high, _, close = _ohlc(candle)
    return high - max(open_price, close)


def lower_wick(candle: Mapping[str, Any]) -> float:
    """Return the lower wick size."""

    open_price, _, low, close = _ohlc(candle)
    return min(open_price, close) - low


def body_percentage(candle: Mapping[str, Any]) -> float:
    """Return candle body as a percentage of total range."""

    total_range = candle_range(candle)

    return round(
        (candle_body(candle) / total_range) * 100.0,
        4,
    )


def upper_wick_percentage(candle: Mapping[str, Any]) -> float:
    """Return upper wick as a percentage of total range."""

    total_range = candle_range(candle)

    return round(
        (upper_wick(candle) / total_range) * 100.0,
        4,
    )


def lower_wick_percentage(candle: Mapping[str, Any]) -> float:
    """Return lower wick as a percentage of total range."""

    total_range = candle_range(candle)

    return round(
        (lower_wick(candle) / total_range) * 100.0,
        4,
    )


def is_bullish(candle: Mapping[str, Any]) -> bool:
    """Return True when close is above open."""

    open_price, _, _, close = _ohlc(candle)
    return close > open_price


def is_bearish(candle: Mapping[str, Any]) -> bool:
    """Return True when close is below open."""

    open_price, _, _, close = _ohlc(candle)
    return close < open_price


def is_doji(candle: Mapping[str, Any], threshold: float = 10.0) -> bool:
    """
    Return True when body percentage is at or below threshold.

    Parameters
    ----------
    candle:
        OHLC candle mapping.

    threshold:
        Maximum body percentage considered a doji.
    """

    if not 0 <= threshold <= 100:
        raise ValueError("threshold must be between 0 and 100.")

    return body_percentage(candle) <= threshold