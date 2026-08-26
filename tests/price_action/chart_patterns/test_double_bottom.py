"""
Tests for Double Bottom Detector.
"""

from price_action.chart_patterns.double_bottom import (
    DoubleBottomDetector,
    detect_double_bottom,
)


def valid_double_bottom_candles():
    return [
        {
            "open": 100.0,
            "high": 102.0,
            "low": 95.0,
            "close": 97.0,
        },
        {
            "open": 97.0,
            "high": 99.0,
            "low": 90.0,
            "close": 92.0,
        },
        {
            "open": 92.0,
            "high": 105.0,
            "low": 91.0,
            "close": 103.0,
        },
        {
            "open": 103.0,
            "high": 104.0,
            "low": 96.0,
            "close": 98.0,
        },
        {
            "open": 98.0,
            "high": 100.0,
            "low": 91.0,
            "close": 93.0,
        },
        {
            "open": 93.0,
            "high": 101.0,
            "low": 92.0,
            "close": 100.0,
        },
        {
            "open": 100.0,
            "high": 108.0,
            "low": 99.0,
            "close": 106.0,
        },
    ]


def test_double_bottom():
    candles = valid_double_bottom_candles()

    result = DoubleBottomDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Double Bottom"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0

    assert result["details"]["first_trough_index"] == 1
    assert result["details"]["second_trough_index"] == 4
    assert result["details"]["peak_index"] == 2

    assert result["details"]["first_trough"] == 90.0
    assert result["details"]["second_trough"] == 91.0
    assert result["details"]["neckline"] == 105.0


def test_double_bottom_is_confirmed():
    candles = valid_double_bottom_candles()

    detector = DoubleBottomDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is True
    assert result["direction"] == "BULLISH"
    assert result["details"]["confirmed"] is True
    assert result["details"]["confirmation_index"] == 6


def test_troughs_not_similar():
    candles = valid_double_bottom_candles()

    candles[4]["low"] = 75.0
    candles[4]["open"] = 80.0
    candles[4]["close"] = 78.0

    result = DoubleBottomDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Double Bottom"


def test_not_enough_candles():
    candles = valid_double_bottom_candles()[:6]

    result = DoubleBottomDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == (
        "At least seven valid candles are required."
    )


def test_invalid_candle():
    candles = valid_double_bottom_candles()

    candles[3] = {
        "open": 100.0,
        "high": 90.0,
        "low": 95.0,
        "close": 98.0,
    }

    result = DoubleBottomDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == (
        "At least seven valid candles are required."
    )


def test_empty_candle_input():
    result = DoubleBottomDetector().detect([])

    assert result["detected"] is False
    assert result["reason"] == (
        "At least seven valid candles are required."
    )


def test_convenience_function():
    candles = valid_double_bottom_candles()

    result = detect_double_bottom(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Double Bottom"
    assert result["direction"] == "BULLISH"