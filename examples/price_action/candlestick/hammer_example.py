"""
IBSMTS - Hammer Detector Example

Demonstrates how to use HammerDetector
to detect Hammer and Inverted Hammer patterns.
"""

from price_action.candlestick.hammer import HammerDetector


def main() -> None:
    """Run Hammer Detector examples."""

    detector = HammerDetector()

    candles = [
        {
            "open": 105.0,
            "high": 106.0,
            "low": 90.0,
            "close": 104.0,
        },
        {
            "open": 95.0,
            "high": 110.0,
            "low": 94.0,
            "close": 96.0,
        },
        {
            "open": 100.0,
            "high": 105.0,
            "low": 95.0,
            "close": 102.0,
        },
    ]

    for number, candle in enumerate(candles, start=1):
        result = detector.detect([candle])

        print(f"\nCandle #{number}")
        print("-" * 30)
        print("Pattern   :", result["pattern"])
        print("Detected  :", result["detected"])
        print("Direction :", result["direction"])
        print("Strength  :", result["strength"])
        print("Reason    :", result["reason"])


if __name__ == "__main__":
    main()