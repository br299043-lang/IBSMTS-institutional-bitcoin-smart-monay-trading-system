"""
IBSMTS - Head and Shoulders Pattern Example

Demonstrates:

1. Basic Head and Shoulders detection
2. Confirmation-required detection
3. Detection through convenience function
"""

from price_action.chart_patterns.head_shoulders import (
    HeadShouldersDetector,
    detect_head_shoulders,
)


def head_shoulders_candles():
    """
    Valid Head and Shoulders structure.

    Swing highs:
        1 -> Left Shoulder
        4 -> Head
        7 -> Right Shoulder

    Swing lows:
        2 -> First Neckline Trough
        5 -> Second Neckline Trough

    Candle 9 confirms neckline breakdown.
    """

    return [
        {
            "open": 100.0,
            "high": 103.0,
            "low": 98.0,
            "close": 101.0,
        },
        {
            "open": 104.0,
            "high": 110.0,
            "low": 102.0,
            "close": 108.0,
        },
        {
            "open": 103.0,
            "high": 105.0,
            "low": 98.0,
            "close": 100.0,
        },
        {
            "open": 101.0,
            "high": 106.0,
            "low": 100.0,
            "close": 104.0,
        },
        {
            "open": 106.0,
            "high": 120.0,
            "low": 104.0,
            "close": 115.0,
        },
        {
            "open": 104.0,
            "high": 107.0,
            "low": 99.0,
            "close": 101.0,
        },
        {
            "open": 102.0,
            "high": 107.0,
            "low": 101.0,
            "close": 105.0,
        },
        {
            "open": 105.0,
            "high": 111.0,
            "low": 103.0,
            "close": 108.0,
        },
        {
            "open": 107.0,
            "high": 109.0,
            "low": 100.0,
            "close": 103.0,
        },
        {
            "open": 103.0,
            "high": 104.0,
            "low": 94.0,
            "close": 96.0,
        },
    ]


def print_result(title, result):
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)

    print(f"Detected : {result['detected']}")
    print(f"Pattern  : {result['pattern']}")
    print(f"Direction: {result['direction']}")
    print(f"Strength : {result['strength']}")
    print(f"Reason   : {result['reason']}")
    print(f"Details  : {result['details']}")


def main():
    candles = head_shoulders_candles()

    # -------------------------------------------------
    # Basic Detection
    # -------------------------------------------------

    detector = HeadShouldersDetector()

    result = detector.detect(candles)

    print_result(
        "IBSMTS - Head and Shoulders",
        result,
    )

    # -------------------------------------------------
    # Confirmation Required
    # -------------------------------------------------

    confirmed_detector = HeadShouldersDetector(
        confirmation_required=True,
    )

    confirmed_result = confirmed_detector.detect(
        candles
    )

    print_result(
        "Head and Shoulders with Confirmation Required",
        confirmed_result,
    )

    # -------------------------------------------------
    # Convenience Function
    # -------------------------------------------------

    convenience_result = detect_head_shoulders(
        candles
    )

    print_result(
        "Convenience Function",
        convenience_result,
    )


if __name__ == "__main__":
    main()