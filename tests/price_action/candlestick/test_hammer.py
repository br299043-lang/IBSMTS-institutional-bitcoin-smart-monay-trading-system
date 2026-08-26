from price_action.candlestick.hammer import (
    HammerDetector,
    detect_hammer,
)


def test_standard_hammer():
    candles = [
        {
            "open": 105,
            "high": 106,
            "low": 90,
            "close": 104,
        }
    ]

    result = HammerDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Hammer"
    assert result["direction"] == "BULLISH"
    assert 0 <= result["strength"] <= 100


def test_inverted_hammer():
    candles = [
        {
            "open": 95,
            "high": 110,
            "low": 94,
            "close": 96,
        }
    ]

    result = HammerDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Inverted Hammer"
    assert result["direction"] == "BULLISH"


def test_normal_candle_is_not_hammer():
    candles = [
        {
            "open": 100,
            "high": 105,
            "low": 95,
            "close": 102,
        }
    ]

    result = HammerDetector().detect(candles)

    assert result["detected"] is False
    assert result["direction"] == "NEUTRAL"


def test_invalid_candle():
    candles = [
        {
            "open": 100,
            "high": 90,
            "low": 95,
            "close": 98,
        }
    ]

    result = HammerDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid candle input."

def test_missing_ohlc_data():
    candles = [
        {
            "open": 100,
            "high": 105,
            "close": 103,
        }
    ]

    result = HammerDetector().detect(candles)

    assert result["detected"] is False


def test_convenience_function():
    candles = [
        {
            "open": 105,
            "high": 106,
            "low": 90,
            "close": 104,
        }
    ]

    result = detect_hammer(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Hammer"