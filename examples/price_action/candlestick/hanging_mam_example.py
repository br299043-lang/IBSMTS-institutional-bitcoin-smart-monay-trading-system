"""
IBSMTS - Hanging Man Example
"""

from price_action.candlestick.hanging_man import HangingManDetector


def main() -> None:
    candles = [
        {
            "open": 104.0,
            "high": 105.0,
            "low": 90.0,
            "close": 103.0,
        },
        {
            "open": 96.0,
            "high": 97.0,
            "low": 80.0,
            "close": 95.0,
        },
        {
            "open": 100.0,
            "high": 108.0,
            "low": 94.0,
            "close": 104.0,
        },
    ]

    detector = HangingManDetector()

    for index, candle in enumerate(candles, start=1):

        result = detector.detect([candle])

        print(f"\nCandle #{index}")
        print("-" * 30)
        print(f"Open      : {candle['open']}")
        print(f"High      : {candle['high']}")
        print(f"Low       : {candle['low']}")
        print(f"Close     : {candle['close']}")
        print(f"Pattern   : {result['pattern']}")
        print(f"Detected  : {result['detected']}")
        print(f"Direction : {result['direction']}")
        print(f"Strength  : {result['strength']}")
        print(f"Reason    : {result['reason']}")


if __name__ == "__main__":
    main()