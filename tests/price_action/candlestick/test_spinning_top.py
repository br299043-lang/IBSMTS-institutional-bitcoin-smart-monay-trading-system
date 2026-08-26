"""
Tests for SpinningTopDetector.
"""

from price_action.candlestick.spinning_top import (
    SpinningTopDetector,
    detect_spinning_top,
)


def test_spinning_top():
    candles = [
        {
            "open": 100.0,
            "high": 110.0,
            "low": 90.0,
            "close": 103.0,
        }
    ]

    result = SpinningTopDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Spinning Top"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] > 0
    assert result["reason"] == (
        "Small body with meaningful upper and lower wicks."
    )


def test_another_spinning_top():
    candles = [
        {
            "open": 100.0,
            "high": 108.0,
            "low": 92.0,
            "close": 102.0,
        }
    ]

    result = SpinningTopDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Spinning Top"
    assert result["direction"] == "NEUTRAL"


def test_normal_candle_is_not_spinning_top():
    candles = [
        {
            "open": 100.0,
            "high": 105.0,
            "low": 98.0,
            "close": 104.0,
        }
    ]

    result = SpinningTopDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Spinning Top"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["reason"] == (
        "Spinning Top conditions not satisfied."
    )


def test_invalid_candle():
    candles = [
        {
            "open": 100.0,
            "high": 90.0,
            "low": 95.0,
            "close": 98.0,
        }
    ]

    result = SpinningTopDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid OHLC candle."


def test_missing_ohlc_data():
    candles = [
        {
            "open": 100.0,
            "high": 110.0,
            "close": 105.0,
        }
    ]

    result = SpinningTopDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid OHLC candle."


def test_empty_candle_input():
    result = SpinningTopDetector().detect([])

    assert result["detected"] is False
    assert result["reason"] == "Invalid candle input."


def test_convenience_function():
    candles = [
        {
            "open": 100.0,
            "high": 110.0,
            "low": 90.0,
            "close": 103.0,
        }
    ]

    result = detect_spinning_top(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Spinning Top"
    assert result["direction"] == "NEUTRAL"