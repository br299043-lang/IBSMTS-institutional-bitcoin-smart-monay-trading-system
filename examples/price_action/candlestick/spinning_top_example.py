"""
IBSMTS - Spinning Top Example
"""

from price_action.candlestick.spinning_top import SpinningTopDetector


def main() -> None:
    detector = SpinningTopDetector()

    candles = [
        # Candle #1 - clear Spinning Top
        {
            "open": 100.0,
            "high": 110.0,
            "low": 90.0,
            "close": 103.0,
        },

        # Candle #2 - another Spinning Top
        {
            "open": 100.0,
            "high": 108.0,
            "low": 92.0,
            "close": 102.0,
        },

        # Candle #3 - normal candle, should NOT be Spinning Top
        {
            "open": 100.0,
            "high": 105.0,
            "low": 98.0,
            "close": 104.0,
        },
    ]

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