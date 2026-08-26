"""
IBSMTS - Wedge Detector Tests
"""

from price_action.chart_patterns.wedge import WedgeDetector


def candle(open_price, high, low, close):
    return {
        "open": open_price,
        "high": high,
        "low": low,
        "close": close,
    }


def rising_wedge_candles():
    """
    Swing highs:

        index 3 = 110
        index 6 = 112

    Upper slope:
        (112 - 110) / (6 - 3)
        = 0.666...

    Swing lows:

        index 4 = 95
        index 7 = 100

    Lower slope:
        (100 - 95) / (7 - 4)
        = 1.666...

    Therefore:

        upper slope > 0
        lower slope > 0
        lower slope > upper slope

    Initial range:
        110 - 95 = 15

    Final range:
        112 - 100 = 12

    Convergence:
        20%

    Expected:
        Rising Wedge
    """

    return [
        candle(98, 100, 96, 99),    # 0
        candle(99, 105, 98, 104),   # 1
        candle(104, 106, 100, 101), # 2

        candle(101, 110, 100, 108), # 3 swing high
        candle(108, 108, 95, 97),   # 4 swing low

        candle(97, 109, 96, 106),   # 5

        candle(106, 112, 101, 110), # 6 swing high
        candle(110, 111, 100, 101), # 7 swing low

        candle(103, 109, 102, 108), # 8
        candle(108, 110, 103, 109), # 9
    ]


def falling_wedge_candles():
    """
    Swing highs:

        index 3 = 110
        index 6 = 102

    Upper slope:
        (102 - 110) / (6 - 3)
        = -2.666...

    Swing lows:

        index 4 = 98
        index 7 = 96

    Lower slope:
        (96 - 98) / (7 - 4)
        = -0.666...

    Therefore:

        upper slope < 0
        lower slope < 0
        upper slope < lower slope

    Initial range:
        110 - 98 = 12

    Final range:
        102 - 96 = 6

    Convergence:
        50%

    Expected:
        Falling Wedge
    """

    return [
        candle(112, 120, 108, 115), # 0
        candle(115, 115, 106, 108), # 1
        candle(108, 109, 103, 105), # 2

        candle(105, 110, 102, 108), # 3 swing high
        candle(108, 108, 98, 100),  # 4 swing low

        candle(100, 101, 99, 100), # 5

        candle(101, 102, 97, 100),  # 6 swing high
        candle(100, 100, 96, 97),   # 7 swing low

        candle(97, 99, 97, 98),   # 8
        candle(98, 99, 95, 97),   # 9
    ]


class TestWedgeDetector:

    def test_rising_wedge(self):
        detector = WedgeDetector()

        result = detector.detect(
            rising_wedge_candles()
        )

        assert result["detected"] is True
        assert result["pattern"] == "Rising Wedge"
        assert result["direction"] == "BEARISH"

        assert (
            result["details"]["upper_slope"] > 0
        )

        assert (
            result["details"]["lower_slope"] > 0
        )

        assert (
            result["details"]["lower_slope"]
            > result["details"]["upper_slope"]
        )

        assert (
            result["details"]["convergence_percentage"]
            >= 5.0
        )

    def test_falling_wedge(self):
        detector = WedgeDetector()

        result = detector.detect(
            falling_wedge_candles()
        )

        assert result["detected"] is True
        assert result["pattern"] == "Falling Wedge"
        assert result["direction"] == "BULLISH"

        assert (
            result["details"]["upper_slope"] < 0
        )

        assert (
            result["details"]["lower_slope"] < 0
        )

        assert (
            result["details"]["upper_slope"]
            < result["details"]["lower_slope"]
        )

        assert (
            result["details"]["convergence_percentage"]
            >= 5.0
        )

    def test_insufficient_candles(self):
        detector = WedgeDetector(
            minimum_candles=10
        )

        candles = rising_wedge_candles()[:5]

        result = detector.detect(candles)

        assert result["detected"] is False

        assert (
            result["reason"]
            == "At least 10 valid candles are required."
        )

    def test_invalid_ohlc(self):
        candles = rising_wedge_candles()

        candles[3] = {
            "open": 100,
            "high": 90,
            "low": 95,
            "close": 98,
        }

        detector = WedgeDetector()

        result = detector.detect(candles)

        assert result["detected"] is False

        # validate_pattern_input() runs before
        # WedgeDetector._valid_candle().
        assert (
            result["reason"]
            == "At least 10 valid candles are required."
        )

    def test_missing_ohlc_field(self):
        candles = rising_wedge_candles()

        del candles[3]["close"]

        detector = WedgeDetector()

        result = detector.detect(candles)

        assert result["detected"] is False

        # The shared validator rejects the complete sequence
        # before the detector's internal candle validation.
        assert (
            result["reason"]
            == "At least 10 valid candles are required."
        )

    def test_rising_wedge_classification(self):
        detector = WedgeDetector()

        result = detector._classify_wedge(
            upper_slope=1.0,
            lower_slope=2.0,
        )

        assert result == "Rising Wedge"

    def test_falling_wedge_classification(self):
        detector = WedgeDetector()

        result = detector._classify_wedge(
            upper_slope=-2.0,
            lower_slope=-1.0,
        )

        assert result == "Falling Wedge"

    def test_parallel_lines_are_not_wedge(self):
        detector = WedgeDetector()

        result = detector._classify_wedge(
            upper_slope=1.0,
            lower_slope=1.0,
        )

        assert result is None

    def test_rising_wedge_is_converging(self):
        result = WedgeDetector._is_converging(
            upper_slope=1.0,
            lower_slope=2.0,
        )

        assert result is True

    def test_falling_wedge_is_converging(self):
        result = WedgeDetector._is_converging(
            upper_slope=-2.0,
            lower_slope=-1.0,
        )

        assert result is True

    def test_non_converging_lines(self):
        result = WedgeDetector._is_converging(
            upper_slope=2.0,
            lower_slope=1.0,
        )

        assert result is False

    def test_rising_wedge_direction(self):
        result = WedgeDetector._direction_for_pattern(
            "Rising Wedge"
        )

        assert result == "BEARISH"

    def test_falling_wedge_direction(self):
        result = WedgeDetector._direction_for_pattern(
            "Falling Wedge"
        )

        assert result == "BULLISH"

    def test_strength_range(self):
        result = WedgeDetector._calculate_strength(
            convergence_percentage=20.0,
            upper_slope=1.0,
            lower_slope=2.0,
            confirmed=False,
        )

        assert 0.0 <= result <= 100.0