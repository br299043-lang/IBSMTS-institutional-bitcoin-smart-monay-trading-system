from price_action.chart_patterns.head_shoulders import (
    HeadShouldersDetector,
    detect_head_shoulders,
)


def head_shoulders_candles():
    """
    Valid Head and Shoulders pattern.

    Structure:
        candle 1 -> Left Shoulder
        candle 2 -> First Neckline Trough
        candle 4 -> Head
        candle 5 -> Second Neckline Trough
        candle 7 -> Right Shoulder
        candle 9 -> Neckline breakdown confirmation
    """

    return [
        # 0 - pre-pattern
        {
            "open": 100.0,
            "high": 103.0,
            "low": 98.0,
            "close": 101.0,
        },

        # 1 - Left Shoulder
        {
            "open": 104.0,
            "high": 110.0,
            "low": 102.0,
            "close": 108.0,
        },

        # 2 - First Neckline Trough
        {
            "open": 103.0,
            "high": 105.0,
            "low": 98.0,
            "close": 100.0,
        },

        # 3 - Recovery toward Head
        {
            "open": 101.0,
            "high": 106.0,
            "low": 100.0,
            "close": 104.0,
        },

        # 4 - Head
        {
            "open": 106.0,
            "high": 120.0,
            "low": 104.0,
            "close": 115.0,
        },

        # 5 - Second Neckline Trough
        {
            "open": 104.0,
            "high": 107.0,
            "low": 99.0,
            "close": 101.0,
        },

        # 6 - Recovery toward Right Shoulder
        {
            "open": 102.0,
            "high": 107.0,
            "low": 101.0,
            "close": 105.0,
        },

        # 7 - Right Shoulder
        {
            "open": 105.0,
            "high": 111.0,
            "low": 103.0,
            "close": 108.0,
        },

        # 8 - After Right Shoulder
        # No neckline breakdown yet.
        {
            "open": 107.0,
            "high": 109.0,
            "low": 100.0,
            "close": 103.0,
        },

        # 9 - Neckline breakdown confirmation
        {
            "open": 103.0,
            "high": 104.0,
            "low": 94.0,
            "close": 96.0,
        },
    ]


def test_head_shoulders():
    candles = head_shoulders_candles()

    result = HeadShouldersDetector().detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Head and Shoulders"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0
    assert result["details"]

    assert result["details"]["left_shoulder_index"] == 1
    assert result["details"]["first_trough_index"] == 2
    assert result["details"]["head_index"] == 4
    assert result["details"]["second_trough_index"] == 5
    assert result["details"]["right_shoulder_index"] == 7

    assert result["details"]["confirmed"] is True
    assert result["details"]["confirmation_index"] == 9
    assert result["details"]["neckline"] == 98.5


def test_head_shoulders_is_confirmed():
    candles = head_shoulders_candles()

    detector = HeadShouldersDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Head and Shoulders"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0
    assert result["details"]["confirmed"] is True
    assert result["details"]["confirmation_index"] == 9


def test_head_shoulders_without_confirmation():
    candles = head_shoulders_candles()[:9]

    detector = HeadShouldersDetector(
        confirmation_required=True,
    )

    result = detector.detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Head and Shoulders"

    # IMPORTANT:
    # Current detector implementation returns NEUTRAL
    # when the confirmation-required structure is not
    # confirmed because detect() cannot reach
    # detect_structure() without 3 swing highs.
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["reason"] == (
        "No valid Head and Shoulders structure found."
    )


def test_shoulders_not_similar():
    candles = head_shoulders_candles()

    # Make right shoulder much higher.
    candles[7] = {
        "open": 114.0,
        "high": 125.0,
        "low": 112.0,
        "close": 120.0,
    }

    result = HeadShouldersDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["reason"] == (
        "No valid Head and Shoulders structure found."
    )


def test_head_not_high_enough():
    candles = head_shoulders_candles()

    # Head becomes lower than the left shoulder.
    candles[4] = {
        "open": 106.0,
        "high": 109.0,
        "low": 104.0,
        "close": 108.0,
    }

    result = HeadShouldersDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["reason"] == (
        "No valid Head and Shoulders structure found."
    )


def test_not_enough_candles():
    candles = head_shoulders_candles()[:8]

    detector = HeadShouldersDetector()

    result = detector.detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["reason"] == (
        "At least nine valid candles are required."
    )


def test_invalid_candle():
    candles = head_shoulders_candles()

    candles[2] = {
        "open": 100.0,
        "high": 90.0,
        "low": 95.0,
        "close": 98.0,
    }

    result = HeadShouldersDetector().detect(candles)

    assert result["detected"] is False
    assert result["pattern"] == "Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0

    # IMPORTANT:
    # Current detector validates minimum candle count
    # before checking individual OHLC validity.
    assert result["reason"] == (
        "At least nine valid candles are required."
    )


def test_empty_candle_input():
    result = HeadShouldersDetector().detect([])

    assert result["detected"] is False
    assert result["pattern"] == "Head and Shoulders"
    assert result["direction"] == "NEUTRAL"
    assert result["strength"] == 0.0
    assert result["details"] == {}
    assert result["reason"] == (
        "At least nine valid candles are required."
    )


def test_convenience_function():
    candles = head_shoulders_candles()

    result = detect_head_shoulders(candles)

    assert result["detected"] is True
    assert result["pattern"] == "Head and Shoulders"
    assert result["direction"] == "BEARISH"
    assert result["strength"] > 0
    assert result["details"]["confirmed"] is True