from price_action.chart_patterns.flag import (
    FlagDetector,
    detect_flag,
)


def bullish_flag_candles():
    """
    Valid bullish flag:

    Strong bullish pole:
        candles 0-3

    Downward/sideways correction:
        candles 4-8

    Bullish breakout:
        candle 9
    """
    return [
        {
            "open": 100.0,
            "high": 103.0,
            "low": 99.0,
            "close": 102.0,
        },
        {
            "open": 102.0,
            "high": 106.0,
            "low": 101.0,
            "close": 105.0,
        },
        {
            "open": 105.0,
            "high": 109.0,
            "low": 104.0,
            "close": 108.0,
        },
        {
            "open": 108.0,
            "high": 113.0,
            "low": 107.0,
            "close": 112.0,
        },
        {
            "open": 112.0,
            "high": 113.0,
            "low": 110.0,
            "close": 111.0,
        },
        {
            "open": 111.0,
            "high": 112.0,
            "low": 108.0,
            "close": 109.0,
        },
        {
            "open": 109.0,
            "high": 111.0,
            "low": 107.0,
            "close": 108.0,
        },
        {
            "open": 108.0,
            "high": 110.0,
            "low": 106.0,
            "close": 107.0,
        },
        {
            "open": 107.0,
            "high": 109.0,
            "low": 106.0,
            "close": 107.0,
        },
        {
            "open": 107.0,
            "high": 115.0,
            "low": 106.0,
            "close": 114.0,
        },
    ]


def bearish_flag_candles():
    """
    Valid bearish flag:

    Strong bearish pole:
        candles 0-3

    Upward/sideways correction:
        candles 4-8

    Bearish breakout:
        candle 9
    """
    return [
        {
            "open": 112.0,
            "high": 113.0,
            "low": 107.0,
            "close": 108.0,
        },
        {
            "open": 108.0,
            "high": 109.0,
            "low": 103.0,
            "close": 104.0,
        },
        {
            "open": 104.0,
            "high": 105.0,
            "low": 99.0,
            "close": 100.0,
        },
        {
            "open": 100.0,
            "high": 101.0,
            "low": 94.0,
            "close": 95.0,
        },
        {
            "open": 95.0,
            "high": 98.0,
            "low": 94.0,
            "close": 97.0,
        },
        {
            "open": 97.0,
            "high": 100.0,
            "low": 96.0,
            "close": 99.0,
        },
        {
            "open": 99.0,
            "high": 102.0,
            "low": 98.0,
            "close": 101.0,
        },
        {
            "open": 101.0,
            "high": 103.0,
            "low": 99.0,
            "close": 102.0,
        },
        {
            "open": 102.0,
            "high": 104.0,
            "low": 100.0,
            "close": 103.0,
        },
        {
            "open": 103.0,
            "high": 104.0,
            "low": 90.0,
            "close": 91.0,
        },
    ]


def test_bullish_flag():
    candles = bullish_flag_candles()

    result = FlagDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bullish Flag"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0
    assert result["details"]

    assert result["details"]["pole_direction"] == "BULLISH"
    assert result["details"]["confirmed"] is True
    assert result["details"]["breakout"] is not None


def test_bearish_flag():
    candles = bearish_flag_candles()

    result = FlagDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bearish Flag"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0
    assert result["details"]

    assert result["details"]["pole_direction"] == "BEARISH"
    assert result["details"]["confirmed"] is True
    assert result["details"]["breakout"] is not None


def test_bullish_flag_confirmation_required():
    candles = bullish_flag_candles()

    detector = FlagDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bullish Flag"
    assert result["direction"] == "BULLISH"
    assert result["details"]["confirmed"] is True


def test_flag_without_breakout_confirmation():
    candles = bullish_flag_candles()[:-1]

    detector = FlagDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Flag"
    assert result["direction"] == "NEUTRAL"


def test_not_enough_candles():
    candles = bullish_flag_candles()[:11]

    detector = FlagDetector(
        minimum_candles=12,
    )

    result = detector.detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Flag"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["reason"] == (
        "At least 12 valid candles are required."
    )


def test_invalid_candle():
    candles = bullish_flag_candles()

    candles[4] = {
        "open": 100.0,
        "high": 90.0,
        "low": 95.0,
        "close": 98.0,
    }

    result = FlagDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == (
        "Invalid OHLC candle detected."
    )


def test_empty_candle_input():
    result = FlagDetector().detect([])

    assert result["detected"] is False
    assert result["pattern"] == "Flag"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["details"] == {}


def test_convenience_function():
    candles = bullish_flag_candles()

    result = detect_flag(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Bullish Flag"
    assert result["direction"] == "BULLISH"