from price_action.candlestick.shooting_star import (
    ShootingStarDetector,
    detect_shooting_star,
)


def test_valid_shooting_star():
    candles = [
        {
            "open": 95,
            "high": 110,
            "low": 94,
            "close": 96,
        }
    ]

    result = ShootingStarDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Shooting Star"
    assert result["direction"] == "BEARISH"
    assert 0 <= result["strength"] <= 100


def test_shooting_star_with_strong_upper_wick():
    candles = [
        {
            "open": 100,
            "high": 120,
            "low": 99,
            "close": 101,
        }
    ]

    result = ShootingStarDetector().detect(candles)

    assert result["detected"] is True
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0


def test_normal_candle_is_not_shooting_star():
    candles = [
        {
            "open": 100,
            "high": 105,
            "low": 95,
            "close": 102,
        }
    ]

    result = ShootingStarDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Shooting Star"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0


def test_invalid_candle():
    candles = [
        {
            "open": 100,
            "high": 90,
            "low": 95,
            "close": 98,
        }
    ]

    result = ShootingStarDetector().detect(candles)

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

    result = ShootingStarDetector().detect(candles)

    assert result["detected"] is False
    assert result["reason"] == "Invalid candle input."


def test_convenience_function():
    candles = [
        {
            "open": 95,
            "high": 110,
            "low": 94,
            "close": 96,
        }
    ]

    result = detect_shooting_star(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Shooting Star"
    assert result["direction"] == "BEARISH"