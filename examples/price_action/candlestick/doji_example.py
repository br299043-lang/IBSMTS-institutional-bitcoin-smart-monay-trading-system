"""
IBSMTS - Doji Detector Example
Version: 1.0

Demonstrates Standard, Dragonfly, Gravestone,
Long-Legged and non-Doji candles.
"""

from price_action.candlestick.doji import DojiDetector


def print_result(number: int, candle: dict, result: dict) -> None:
    print(f"\nCandle #{number}")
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


def main() -> None:
    detector = DojiDetector()

    candles = [
        # Standard Doji
        {
            "open": 100.0,
            "high": 110.0,
            "low": 90.0,
            "close": 100.5,
        },

        # Dragonfly Doji
        {
            "open": 100.0,
            "high": 101.0,
            "low": 85.0,
            "close": 100.5,
        },

        # Gravestone Doji
        {
            "open": 100.0,
            "high": 115.0,
            "low": 99.0,
            "close": 100.5,
        },

        # Long-Legged Doji
        {
            "open": 100.0,
            "high": 112.0,
            "low": 88.0,
            "close": 100.5,
        },

        # Normal candle - should NOT be Doji
        {
            "open": 95.0,
            "high": 110.0,
            "low": 94.0,
            "close": 108.0,
        },
    ]

    for number, candle in enumerate(candles, start=1):
        result = detector.detect([candle])
        print_result(number, candle, result)


if __name__ == "__main__":
    main()