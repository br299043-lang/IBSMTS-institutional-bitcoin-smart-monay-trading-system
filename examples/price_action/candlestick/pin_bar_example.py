"""
IBSMTS - Pin Bar Detector Example

Demonstrates how to detect:
    - Bullish Pin Bar
    - Bearish Pin Bar
    - Non-Pin-Bar candles
"""

from price_action.candlestick.pin_bar import PinBarDetector


def main() -> None:
    """Run Pin Bar detection examples."""

    detector = PinBarDetector()

    candles = [
        # Bullish Pin Bar
        {
            "open": 104.0,
            "high": 105.0,
            "low": 90.0,
            "close": 103.0,
        },

        # Bearish Pin Bar
        {
            "open": 96.0,
            "high": 110.0,
            "low": 95.0,
            "close": 97.0,
        },

        # Normal candle / Not a Pin Bar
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

        print("Open      :", candle["open"])
        print("High      :", candle["high"])
        print("Low       :", candle["low"])
        print("Close     :", candle["close"])

        print("Pattern   :", result["pattern"])
        print("Detected  :", result["detected"])
        print("Direction :", result["direction"])
        print("Strength  :", result["strength"])
        print("Reason    :", result["reason"])


if __name__ == "__main__":
    main()