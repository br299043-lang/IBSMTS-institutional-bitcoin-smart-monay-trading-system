from price_action.candlestick.marubozu import MarubozuDetector


def test_bullish_marubozu():
    candles = [
        {
            "open": 100.0,
            "high": 110.0,
            "low": 100.0,
            "close": 110.0,
        }
    ]

    result = MarubozuDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bullish Marubozu"
    assert result["direction"] == "BULLISH"
    assert result["strength"] == 100.0


def test_bearish_marubozu():
    candles = [
        {
            "open": 110.0,
            "high": 110.0,
            "low": 100.0,
            "close": 100.0,
        }
    ]

    result = MarubozuDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bearish Marubozu"
    assert result["direction"] == "BEARISH"
    assert result["strength"] == 100.0


def test_normal_candle_is_not_marubozu():
    candles = [
        {
            "open": 100.0,
            "high": 108.0,
            "low": 98.0,
            "close": 104.0,
        }
    ]

    result = MarubozuDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Marubozu"
    assert result["direction"] == "NEUTRAL"


def test_invalid_candle():
    candles = [
        {
            "open": 100.0,
            "high": 90.0,
            "low": 95.0,
            "close": 98.0,
        }
    ]

    result = MarubozuDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid OHLC candle."


def test_missing_ohlc_data():
    candles = [
        {
            "open": 100.0,
            "high": 110.0,
            "close": 110.0,
        }
    ]

    result = MarubozuDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid OHLC candle."


def test_convenience_function():
    from price_action.candlestick.marubozu import detect_marubozu

    candles = [
        {
            "open": 100.0,
            "high": 110.0,
            "low": 100.0,
            "close": 110.0,
        }
    ]

    result = detect_marubozu(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bullish Marubozu"