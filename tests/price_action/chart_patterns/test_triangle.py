"""
Tests for IBSMTS Triangle Detector.
"""

from price_action.chart_patterns.triangle import (
    TriangleDetector,
    detect_triangle,
)


def ascending_candles():
    return [
        {"open": 101.0, "high": 103.0, "low": 99.0, "close": 102.0},
        {"open": 103.0, "high": 105.0, "low": 101.0, "close": 104.0},
        {"open": 108.0, "high": 110.0, "low": 104.0, "close": 108.0},
        {"open": 105.0, "high": 108.0, "low": 100.0, "close": 103.0},
        {"open": 108.0, "high": 110.0, "low": 105.0, "close": 108.0},
        {"open": 106.0, "high": 109.0, "low": 102.0, "close": 104.0},
        {"open": 111.0, "high": 113.0, "low": 108.0, "close": 112.0},
        {"open": 112.0, "high": 114.0, "low": 109.0, "close": 113.0},
        {"open": 113.0, "high": 115.0, "low": 110.0, "close": 114.0},
        {"open": 114.0, "high": 116.0, "low": 111.0, "close": 115.0},
    ]


def descending_candles():
    return [
        {"open": 105.0, "high": 107.0, "low": 102.0, "close": 105.0},
        {"open": 106.0, "high": 108.0, "low": 101.0, "close": 107.0},
        {"open": 108.0, "high": 110.0, "low": 104.0, "close": 108.0},
        {"open": 105.0, "high": 107.0, "low": 100.0, "close": 103.0},
        {"open": 106.0, "high": 108.0, "low": 103.0, "close": 106.0},
        {"open": 103.0, "high": 107.0, "low": 100.0, "close": 104.0},
        {"open": 102.0, "high": 106.0, "low": 102.0, "close": 103.0},
        {"open": 99.0, "high": 103.0, "low": 97.0, "close": 98.0},
        {"open": 98.0, "high": 102.0, "low": 96.0, "close": 97.0},
        {"open": 97.0, "high": 101.0, "low": 95.0, "close": 96.0},
        {"open": 96.0, "high": 100.0, "low": 94.0, "close": 95.0},
    ]


def symmetrical_candles():
    return [
        {"open": 101.0, "high": 103.0, "low": 99.0, "close": 102.0},
        {"open": 103.0, "high": 106.0, "low": 101.0, "close": 104.0},
        {"open": 108.0, "high": 110.0, "low": 104.0, "close": 108.0},
        {"open": 105.0, "high": 107.0, "low": 100.0, "close": 103.0},
        {"open": 106.0, "high": 108.0, "low": 105.0, "close": 107.0},
        {"open": 106.0, "high": 107.0, "low": 102.0, "close": 104.0},
        {"open": 108.0, "high": 109.0, "low": 104.0, "close": 107.0},
        {"open": 110.0, "high": 112.0, "low": 108.0, "close": 111.0},
        {"open": 111.0, "high": 113.0, "low": 109.0, "close": 112.0},
        {"open": 112.0, "high": 114.0, "low": 110.0, "close": 113.0},
    ]


def test_ascending_triangle_detection():
    result = TriangleDetector().detect(
        ascending_candles()
    )

    assert result["detected"] is True
    assert result["pattern"] == "Ascending Triangle"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0

    assert result["details"]["confirmed"] is True
    assert (
        result["details"]["confirmation"]["direction"]
        == "BULLISH"
    )


def test_descending_triangle_detection():
    result = TriangleDetector().detect(
        descending_candles()
    )

    assert result["detected"] is True
    assert result["pattern"] == "Descending Triangle"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0

    assert result["details"]["confirmed"] is True
    assert (
        result["details"]["confirmation"]["direction"]
        == "BEARISH"
    )


def test_symmetrical_triangle_detection():
    result = TriangleDetector().detect(
        symmetrical_candles()
    )

    assert result["detected"] is True
    assert result["pattern"] == "Symmetrical Triangle"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] > 0

    assert result["details"]["confirmed"] is True
    assert (
        result["details"]["confirmation"]["direction"]
        == "BULLISH"
    )


def test_confirmation_required():
    detector = TriangleDetector(
        confirmation_required=True,
    )

    result = detector.detect(
        ascending_candles()
    )

    assert result["detected"] is True
    assert result["details"]["confirmed"] is True


def test_none_candles():
    result = TriangleDetector().detect(None)

    assert result["detected"] is False
    assert (
        result["reason"]
        == "At least 10 valid candles are required."
    )


def test_too_few_candles():
    candles = [
        {
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.0,
        }
    ] * 9

    result = TriangleDetector().detect(candles)

    assert result["detected"] is False
    assert (
        result["reason"]
        == "At least 10 valid candles are required."
    )


def test_invalid_ohlc_candle():
    candles = [
        {
            "open": 100.0,
            "high": 99.0,
            "low": 98.0,
            "close": 98.5,
        }
    ] * 9
    
    result = TriangleDetector().detect(candles)

    assert result["detected"] is False
    assert (
        result["reason"]
        == "At least 10 valid candles are required."
    )


def test_non_mapping_candle():
    candles = [
        {
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.0,
        }
    ] * 10
    candles.append("invalid candle")

    result = TriangleDetector().detect(candles)

    assert result["detected"] is False
    assert (
        result["reason"]
        == "At least 10 valid candles are required."
    )


def test_convenience_function():
    result = detect_triangle(
        ascending_candles()
    )

    assert result["detected"] is True
    assert result["pattern"] == "Ascending Triangle"