"""
Tests for Hanging Man Detector.
"""

from price_action.candlestick.hanging_man import (
    HangingManDetector,
    detect_hanging_man,
)


def test_hanging_man():

    candles = [
        {
            "open": 104.0,
            "high": 105.0,
            "low": 90.0,
            "close": 103.0,
        }
    ]

    result = HangingManDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Hanging Man"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0
    assert result["reason"] == (
        "Small body with dominant lower wick "
        "and limited upper wick."
    )


def test_another_hanging_man():

    candles = [
        {
            "open": 96.0,
            "high": 97.0,
            "low": 80.0,
            "close": 95.0,
        }
    ]

    result = HangingManDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Hanging Man"
    assert result["direction"] == "BEARISH"


def test_normal_candle_is_not_hanging_man():

    candles = [
        {
            "open": 100.0,
            "high": 108.0,
            "low": 94.0,
            "close": 104.0,
        }
    ]

    result = HangingManDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Hanging Man"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["reason"] == (
        "Hanging Man structural conditions "
        "not satisfied."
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

    result = HangingManDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid candle input."


def test_missing_ohlc_data():

    candles = [
        {
            "open": 100.0,
            "high": 110.0,
            "close": 105.0,
        }
    ]

    result = HangingManDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid candle input."


def test_empty_candle_input():

    result = HangingManDetector().detect([])

    assert result["detected"] is False
    assert result["reason"] == "Invalid candle input."


def test_convenience_function():

    candles = [
        {
            "open": 104.0,
            "high": 105.0,
            "low": 90.0,
            "close": 103.0,
        }
    ]

    result = detect_hanging_man(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Hanging Man"
    assert result["direction"] == "BEARISH"