from price_action.candlestick.doji import (
    DojiDetector,
    detect_doji,
)

def test_standard_doji():
    candles = [
        {
            "open": 100.0,
            "high": 102.0,
            "low": 99.0,
            "close": 100.1,
        }
    ]

    result = DojiDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Standard Doji"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] > 0



def test_dragonfly_doji():
    candles = [
        {
            "open": 100.0,
            "high": 101.0,
            "low": 85.0,
            "close": 100.5,
        }
    ]

    result = DojiDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Dragonfly Doji"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0


def test_gravestone_doji():
    candles = [
        {
            "open": 100.0,
            "high": 115.0,
            "low": 99.0,
            "close": 100.5,
        }
    ]

    result = DojiDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Gravestone Doji"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0


def test_long_legged_doji():
    candles = [
        {
            "open": 100.0,
            "high": 112.0,
            "low": 88.0,
            "close": 100.5,
        }
    ]

    result = DojiDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Long-Legged Doji"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] > 0


def test_normal_candle_is_not_doji():
    candles = [
        {
            "open": 95.0,
            "high": 110.0,
            "low": 94.0,
            "close": 108.0,
        }
    ]

    result = DojiDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Doji"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0


def test_invalid_candle():
    candles = [
        {
            "open": 100.0,
            "high": 90.0,
            "low": 95.0,
            "close": 98.0,
        }
    ]

    result = DojiDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid candle input."


def test_convenience_function():
    candles = [
        {
            "open": 100.0,
            "high": 101.0,
            "low": 85.0,
            "close": 100.5,
        }
    ]

    result = detect_doji(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Dragonfly Doji"
    assert result["direction"] == "BULLISH"