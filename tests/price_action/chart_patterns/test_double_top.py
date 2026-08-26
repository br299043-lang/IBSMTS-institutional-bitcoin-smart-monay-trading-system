from price_action.chart_patterns.double_top import (
    DoubleTopDetector,
    detect_double_top,
)


def valid_double_top_candles():
    return [
        {
            "open": 99.0,
            "high": 101.0,
            "low": 98.0,
            "close": 100.0,
        },
        {
            "open": 100.0,
            "high": 110.0,
            "low": 99.0,
            "close": 108.0,
        },
        {
            "open": 108.0,
            "high": 109.0,
            "low": 102.0,
            "close": 103.0,
        },
        {
            "open": 103.0,
            "high": 104.0,
            "low": 100.0,
            "close": 101.0,
        },
        {
            "open": 101.0,
            "high": 106.0,
            "low": 100.5,
            "close": 105.0,
        },
        {
            "open": 105.0,
            "high": 109.5,
            "low": 104.0,
            "close": 108.0,
        },
        {
            "open": 108.0,
            "high": 108.5,
            "low": 103.0,
            "close": 104.0,
        },
        {
            "open": 104.0,
            "high": 104.5,
            "low": 98.0,
            "close": 99.0,
        },
    ]


def test_double_top():
    candles = valid_double_top_candles()

    result = DoubleTopDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Double Top"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0

    assert result["details"]["first_peak_index"] == 1
    assert result["details"]["second_peak_index"] == 5
    assert result["details"]["trough_index"] == 3
    assert result["details"]["confirmed"] is True


def test_double_top_is_confirmed():
    candles = valid_double_top_candles()

    detector = DoubleTopDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Double Top"
    assert result["direction"] == "BEARISH"
    assert result["details"]["confirmed"] is True


def test_double_top_without_confirmation():
    candles = valid_double_top_candles()[:-1]

    # Remove the breakdown candle.
    candles = candles[:-1]

    detector = DoubleTopDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Double Top"
    assert result["direction"] == "NEUTRAL"
    assert result["reason"] == (
        "At least seven valid candles are required."
    )


def test_peaks_not_similar():
    candles = valid_double_top_candles()

    candles[5] = {
        "open": 105.0,
        "high": 120.0,
        "low": 104.0,
        "close": 118.0,
    }

    result = DoubleTopDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Double Top"


def test_not_enough_candles():
    candles = valid_double_top_candles()[:6]

    result = DoubleTopDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == (
        "At least seven valid candles are required."
    )


def test_invalid_candle():
    candles = valid_double_top_candles()

    candles[3] = {
        "open": 100.0,
        "high": 90.0,
        "low": 95.0,
        "close": 98.0,
    }

    result = DoubleTopDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == (
        "Invalid OHLC candle detected."
    )


def test_empty_candle_input():
    result = DoubleTopDetector().detect([])

    assert result["detected"] is False
    assert result["reason"] == (
        "At least seven valid candles are required."
    )


def test_convenience_function():
    candles = valid_double_top_candles()

    result = detect_double_top(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Double Top"
    assert result["direction"] == "BEARISH"