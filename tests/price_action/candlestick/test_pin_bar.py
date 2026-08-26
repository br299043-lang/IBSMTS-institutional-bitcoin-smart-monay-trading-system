from price_action.candlestick.pin_bar import (
    PinBarDetector,
    detect_pin_bar,
)


def test_bullish_pin_bar():
    candles = [
        {
            "open": 104.0,
            "high": 105.0,
            "low": 90.0,
            "close": 103.0,
        }
    ]

    result = PinBarDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bullish Pin Bar"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0


def test_bearish_pin_bar():
    candles = [
        {
            "open": 96.0,
            "high": 110.0,
            "low": 95.0,
            "close": 97.0,
        }
    ]

    result = PinBarDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bearish Pin Bar"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0


def test_normal_candle_is_not_pin_bar():
    candles = [
        {
            "open": 100.0,
            "high": 105.0,
            "low": 95.0,
            "close": 102.0,
        }
    ]

    result = PinBarDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Pin Bar"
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

    result = PinBarDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid candle input."


def test_missing_ohlc_data():
    candles = [
        {
            "open": 100.0,
            "high": 105.0,
            "close": 103.0,
        }
    ]

    result = PinBarDetector().detect(candles)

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

    result = detect_pin_bar(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bullish Pin Bar"
    assert result["direction"] == "BULLISH"