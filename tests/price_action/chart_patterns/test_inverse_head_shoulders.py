from price_action.chart_patterns.inverse_head_shoulders import (
    InverseHeadShouldersDetector,
    detect_inverse_head_shoulders,
)


def inverse_head_shoulders_candles():
    """
    Valid Inverse Head and Shoulders pattern.

    Swing lows:
        candle 1 -> Left Shoulder
        candle 4 -> Head
        candle 7 -> Right Shoulder

    Swing highs:
        candle 2 -> First Neckline Peak
        candle 5 -> Second Neckline Peak

    candle 8:
        Post-shoulder candle, but no breakout yet.

    candle 9:
        Neckline breakout confirmation.
    """

    return [
        # 0 - pre-pattern
        {
            "open": 105.0,
            "high": 107.0,
            "low": 102.0,
            "close": 104.0,
        },

        # 1 - Left Shoulder
        {
            "open": 103.0,
            "high": 105.0,
            "low": 100.0,
            "close": 102.0,
        },

        # 2 - First Neckline Peak
        {
            "open": 104.0,
            "high": 110.0,
            "low": 103.0,
            "close": 108.0,
        },

        # 3 - Move toward Head
        {
            "open": 104.0,
            "high": 106.0,
            "low": 101.0,
            "close": 103.0,
        },

        # 4 - Head
        {
            "open": 96.0,
            "high": 99.0,
            "low": 90.0,
            "close": 94.0,
        },

        # 5 - Second Neckline Peak
        {
            "open": 104.0,
            "high": 109.0,
            "low": 102.0,
            "close": 107.0,
        },

        # 6 - Move toward Right Shoulder
        {
            "open": 104.0,
            "high": 106.0,
            "low": 101.0,
            "close": 103.0,
        },

        # 7 - Right Shoulder
        {
            "open": 103.0,
            "high": 105.0,
            "low": 100.0,
            "close": 102.0,
        },

        # 8 - After Right Shoulder
        # Still below neckline.
        {
            "open": 103.0,
            "high": 106.0,
            "low": 99.0,
            "close": 104.0,
        },

        # 9 - Neckline breakout confirmation
        {
            "open": 106.0,
            "high": 113.0,
            "low": 104.0,
            "close": 112.0,
        },
    ]


def test_inverse_head_shoulders():
    candles = inverse_head_shoulders_candles()

    result = InverseHeadShouldersDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0
    assert result["details"]

    assert result["details"]["left_shoulder_index"] == 1
    assert result["details"]["first_peak_index"] == 2
    assert result["details"]["head_index"] == 4
    assert result["details"]["second_peak_index"] == 5
    assert result["details"]["right_shoulder_index"] == 8

    assert result["details"]["confirmed"] is True
    assert result["details"]["confirmation_index"] == 9
    assert result["details"]["neckline"] == 109.5


def test_inverse_head_shoulders_is_confirmed():
    candles = inverse_head_shoulders_candles()

    detector = InverseHeadShouldersDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0

    assert result["details"]["confirmed"] is True
    assert result["details"]["confirmation_index"] == 9


def test_inverse_head_shoulders_without_confirmation():
    candles = inverse_head_shoulders_candles()

    # Keep all 10 candles.
    # Disable only the actual breakout candle.
    candles[9] = {
        "open": 106.0,
        "high": 108.0,
        "low": 103.0,
        "close": 107.0,
    }

    detector = InverseHeadShouldersDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0

    assert result["reason"] == (
        "No valid Inverse Head and Shoulders "
        "structure found."
    )


def test_shoulders_not_similar():
    candles = inverse_head_shoulders_candles()

    # Right shoulder becomes much higher.
    # Keep it a swing low.
    candles[7] = {
        "open": 117.0,
        "high": 120.0,
        "low": 115.0,
        "close": 118.0,
    }

    candles[6] = {
        "open": 121.0,
        "high": 123.0,
        "low": 119.0,
        "close": 121.0,
    }

    candles[8] = {
        "open": 118.0,
        "high": 121.0,
        "low": 117.0,
        "close": 119.0,
    }

    result = InverseHeadShouldersDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["reason"] == (
        "No valid Inverse Head and Shoulders "
        "structure found."
    )


def test_head_not_low_enough():
    candles = inverse_head_shoulders_candles()

    # Head is no longer sufficiently below shoulders.
    candles[4] = {
        "open": 101.0,
        "high": 104.0,
        "low": 100.0,
        "close": 102.0,
    }

    result = InverseHeadShouldersDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0


def test_not_enough_candles():
    candles = inverse_head_shoulders_candles()[:8]

    result = InverseHeadShouldersDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["reason"] == (
        "At least nine valid candles are required."
    )


def test_invalid_candle():
    candles = inverse_head_shoulders_candles()

    candles[2] = {
        "open": 100.0,
        "high": 90.0,
        "low": 95.0,
        "close": 98.0,
    }

    result = InverseHeadShouldersDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["details"] == {}
    assert result["reason"] == (
        "At least nine valid candles are required."
    )


def test_empty_candle_input():
    result = InverseHeadShouldersDetector().detect([])

    assert result["detected"] is False
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["details"] == {}
    assert result["reason"] == (
        "At least nine valid candles are required."
    )


def test_convenience_function():
    candles = inverse_head_shoulders_candles()

    result = detect_inverse_head_shoulders(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Inverse Head and Shoulders"
    assert result["direction"] == "BULLISH"
    assert result["strength"] > 0
    assert result["details"]["confirmed"] is True
    assert result["details"]["confirmation_index"] == 9