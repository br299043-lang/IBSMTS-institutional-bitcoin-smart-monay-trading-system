"""
IBSMTS - Marubozu Example
"""

from price_action.candlestick.marubozu import MarubozuDetector


candles = [
    {
        "open": 100.0,
        "high": 110.0,
        "low": 100.0,
        "close": 110.0,
    },
    {
        "open": 110.0,
        "high": 110.0,
        "low": 100.0,
        "close": 100.0,
    },
    {
        "open": 100.0,
        "high": 108.0,
        "low": 98.0,
        "close": 104.0,
    },
]


detector = MarubozuDetector()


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