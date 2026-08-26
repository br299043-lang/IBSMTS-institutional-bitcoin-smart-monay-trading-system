"""
IBSMTS - Shooting Star Detector Example

Demonstrates how to detect Shooting Star
candlestick formations.
"""

from price_action.candlestick.shooting_star import (
    ShootingStarDetector,
)


def main() -> None:
    """Run Shooting Star detection examples."""

    detector = ShootingStarDetector()

    candles = [
        {
            "open": 95.0,
            "high": 110.0,
            "low": 94.0,
            "close": 96.0,
        },
        {
            "open": 100.0,
            "high": 120.0,
            "low": 99.0,
            "close": 101.0,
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