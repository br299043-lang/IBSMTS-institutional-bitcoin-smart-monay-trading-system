"""
IBSMTS - Pennant Pattern Example

Demonstrates:
- Bullish Pennant
- Bearish Pennant
- Breakout confirmation
"""

from price_action.chart_patterns.pennant import PennantDetector


def bullish_candles():
    return [
        # Strong bullish pole
        {"open": 100.0, "high": 101.0, "low": 99.0, "close": 101.0},
        {"open": 102.0, "high": 104.0, "low": 101.0, "close": 103.0},
        {"open": 104.0, "high": 106.0, "low": 103.0, "close": 105.0},
        {"open": 106.0, "high": 108.0, "low": 105.0, "close": 107.0},
        {"open": 108.0, "high": 110.0, "low": 107.0, "close": 109.0},
        {"open": 110.0, "high": 114.0, "low": 109.0, "close": 112.0},

        # Bullish pennant
        {"open": 112.0, "high": 115.0, "low": 111.0, "close": 113.0},
        {"open": 113.0, "high": 114.0, "low": 109.0, "close": 112.0},
        {"open": 112.0, "high": 114.5, "low": 112.0, "close": 112.5},
        {"open": 112.0, "high": 112.0, "low": 110.0, "close": 111.5},
        {"open": 110.9, "high": 111.0, "low": 110.5, "close": 110.8},

        # Bullish breakout
        {"open": 110.8, "high": 116.0, "low": 110.0, "close": 115.0},

        # Extra candle
        {"open": 115.0, "high": 117.0, "low": 114.0, "close": 116.0},
    ]


def bearish_candles():
    return [
        # Strong bearish pole
        {"open": 120.0, "high": 121.0, "low": 119.0, "close": 119.0},
        {"open": 118.0, "high": 119.0, "low": 116.0, "close": 117.0},
        {"open": 116.0, "high": 117.0, "low": 114.0, "close": 115.0},
        {"open": 114.0, "high": 115.0, "low": 112.0, "close": 113.0},
        {"open": 112.0, "high": 113.0, "low": 110.0, "close": 111.0},
        {"open": 110.0, "high": 111.0, "low": 106.0, "close": 108.0},

        # Bearish pennant
        {"open": 108.0, "high": 109.0, "low": 105.0, "close": 107.0},
        {"open": 107.0, "high": 111.0, "low": 106.0, "close": 108.0},
        {"open": 108.0, "high": 108.0, "low": 105.5, "close": 107.5},
        {"open": 108.0, "high": 110.0, "low": 108.0, "close": 108.5},
        {"open": 109.1, "high": 109.5, "low": 109.0, "close": 109.2},

        # Bearish breakout
        {"open": 109.2, "high": 110.0, "low": 104.0, "close": 105.0},

        # Extra candle
        {"open": 105.0, "high": 106.0, "low": 103.0, "close": 104.0},
    ]


def print_result(title, result):
    print("=" * 60)
    print(title)
    print("=" * 60)

    print(f"Pattern   : {result['pattern']}")
    print(f"Detected  : {result['detected']}")
    print(f"Direction : {result['direction']}")
    print(f"Strength  : {result['strength']}")
    print(f"Reason    : {result['reason']}")

    if result["details"]:
        print("\nDetails:")
        for key, value in result["details"].items():
            print(f"  {key}: {value}")

    print()


def main():
    detector = PennantDetector()

    # --------------------------------------------------
    # Bullish Pennant
    # --------------------------------------------------

    bullish_result = detector.detect(
        bullish_candles()
    )

    print_result(
        "BULLISH PENNANT",
        bullish_result,
    )

    # --------------------------------------------------
    # Bearish Pennant
    # --------------------------------------------------

    bearish_result = detector.detect(
        bearish_candles()
    )

    print_result(
        "BEARISH PENNANT",
        bearish_result,
    )


if __name__ == "__main__":
    main()