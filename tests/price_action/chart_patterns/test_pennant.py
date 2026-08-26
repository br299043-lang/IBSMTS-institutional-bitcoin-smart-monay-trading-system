"""
Tests for IBSMTS Pennant Detector.
"""

from price_action.chart_patterns.pennant import PennantDetector


def bullish_candles():
    return [
        {"open": 100.0, "high": 101.0, "low": 99.0, "close": 101.0},
        {"open": 102.0, "high": 104.0, "low": 101.0, "close": 103.0},
        {"open": 104.0, "high": 106.0, "low": 103.0, "close": 105.0},
        {"open": 106.0, "high": 108.0, "low": 105.0, "close": 107.0},
        {"open": 108.0, "high": 110.0, "low": 107.0, "close": 109.0},
        {"open": 110.0, "high": 114.0, "low": 109.0, "close": 112.0},

        # Pennant
        {"open": 112.0, "high": 115.0, "low": 111.0, "close": 113.0},
        {"open": 113.0, "high": 114.0, "low": 109.0, "close": 112.0},
        {"open": 112.0, "high": 114.5, "low": 112.0, "close": 112.5},
        {"open": 112.0, "high": 112.0, "low": 110.0, "close": 111.5},
        {"open": 110.9, "high": 111.0, "low": 110.5, "close": 110.8},

        # Bullish breakout
        {"open": 110.8, "high": 116.0, "low": 110.0, "close": 115.0},
        {"open": 115.0, "high": 117.0, "low": 114.0, "close": 116.0},
    ]


def bearish_candles():
    return [
        {"open": 120.0, "high": 121.0, "low": 119.0, "close": 119.0},
        {"open": 118.0, "high": 119.0, "low": 116.0, "close": 117.0},
        {"open": 116.0, "high": 117.0, "low": 114.0, "close": 115.0},
        {"open": 114.0, "high": 115.0, "low": 112.0, "close": 113.0},
        {"open": 112.0, "high": 113.0, "low": 110.0, "close": 111.0},
        {"open": 110.0, "high": 111.0, "low": 106.0, "close": 108.0},

        # Pennant
        {"open": 108.0, "high": 109.0, "low": 105.0, "close": 107.0},
        {"open": 107.0, "high": 111.0, "low": 106.0, "close": 108.0},
        {"open": 108.0, "high": 108.0, "low": 105.5, "close": 107.5},
        {"open": 108.0, "high": 110.0, "low": 108.0, "close": 108.5},
        {"open": 109.1, "high": 109.5, "low": 109.0, "close": 109.2},

        # Bearish breakout
        {"open": 109.2, "high": 110.0, "low": 104.0, "close": 105.0},
        {"open": 105.0, "high": 106.0, "low": 103.0, "close": 104.0},
    ]


def test_bullish_pennant_detection():
    result = PennantDetector().detect(
        bullish_candles()
    )

    assert result["detected"] is True
    assert result["pattern"] == "Bullish Pennant"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0

    assert result["details"]["pole_direction"] == "BULLISH"


def test_bearish_pennant_detection():
    result = PennantDetector().detect(
        bearish_candles()
    )

    assert result["detected"] is True
    assert result["pattern"] == "Bearish Pennant"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0

    assert result["details"]["pole_direction"] == "BEARISH"


def test_none_candles():
    result = PennantDetector().detect(None)

    assert result["detected"] is False
    assert result["reason"] == (
        "At least 12 valid candles are required."
    )


def test_too_few_candles():
    candles = [
        {
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.0,
        }
    ] * 11

    result = PennantDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == (
        "At least 12 valid candles are required."
    )


def test_invalid_ohlc_candle():
    candles = [
        {
            "open": 100.0,
            "high": 99.0,
            "low": 98.0,
            "close": 98.5,
        }
    ] * 12

    result = PennantDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == (
        "Invalid OHLC candle detected."
    )


def test_non_mapping_candle():
    candles = [
        {
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.0,
        }
    ] * 11

    candles.append("invalid candle")

    result = PennantDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == (
        "Invalid OHLC candle detected."
    )


def test_pole_movement_too_small():
    candles = [
        {
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.5,
        }
    ] * 12

    result = PennantDetector().detect(candles)

    assert result["detected"] is False