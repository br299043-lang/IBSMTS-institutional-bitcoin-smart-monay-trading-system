"""
IBSMTS - Price Action Candle Utilities
Version: 1.0
"""

from __future__ import annotations

from typing import Any, Dict


def candle_range(candle: Any) -> float:
    """Return total candle range."""
    return float(candle["high"]) - float(candle["low"])


def candle_body(candle: Any) -> float:
    """Return absolute candle body size."""
    return abs(
        float(candle["close"]) - float(candle["open"])
    )


def upper_wick(candle: Any) -> float:
    """Return upper wick size."""
    high = float(candle["high"])
    open_price = float(candle["open"])
    close_price = float(candle["close"])

    return high - max(open_price, close_price)


def lower_wick(candle: Any) -> float:
    """Return lower wick size."""
    low = float(candle["low"])
    open_price = float(candle["open"])
    close_price = float(candle["close"])

    return min(open_price, close_price) - low


def is_bullish(candle: Any) -> bool:
    """Return True when close is above open."""
    return float(candle["close"]) > float(candle["open"])


def is_bearish(candle: Any) -> bool:
    """Return True when close is below open."""
    return float(candle["close"]) < float(candle["open"])


def is_doji(candle: Any, threshold: float = 0.10) -> bool:
    """
    Detect a doji using body/range ratio.

    threshold = maximum body percentage of total range.
    """

    total_range = candle_range(candle)

    if total_range <= 0:
        return False

    body = candle_body(candle)

    return (body / total_range) <= threshold


def body_percentage(candle: Any) -> float:
    """Return candle body as percentage of range."""

    total_range = candle_range(candle)

    if total_range <= 0:
        return 0.0

    return (
        candle_body(candle) / total_range
    ) * 100.0


def upper_wick_percentage(candle: Any) -> float:
    """Return upper wick as percentage of range."""

    total_range = candle_range(candle)

    if total_range <= 0:
        return 0.0

    return (
        upper_wick(candle) / total_range
    ) * 100.0


def lower_wick_percentage(candle: Any) -> float:
    """Return lower wick as percentage of range."""

    total_range = candle_range(candle)

    if total_range <= 0:
        return 0.0

    return (
        lower_wick(candle) / total_range
    ) * 100.0


def candle_direction(candle: Any) -> str:
    """Return BULLISH, BEARISH, or NEUTRAL."""

    if is_bullish(candle):
        return "BULLISH"

    if is_bearish(candle):
        return "BEARISH"

    return "NEUTRAL"


def candle_metrics(candle: Any) -> Dict[str, float | str]:
    """
    Return all basic candle measurements.
    """

    return {
        "range": candle_range(candle),
        "body": candle_body(candle),
        "upper_wick": upper_wick(candle),
        "lower_wick": lower_wick(candle),
        "body_percentage": body_percentage(candle),
        "upper_wick_percentage": upper_wick_percentage(candle),
        "lower_wick_percentage": lower_wick_percentage(candle),
        "direction": candle_direction(candle),
    }