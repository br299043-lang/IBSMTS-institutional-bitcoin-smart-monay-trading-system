"""
IBSMTS - Double Top Example
Version: 1.0

Demonstrates:
    - Double Top detection
    - Unconfirmed Double Top
    - Confirmed Double Top
    - Convenience function
"""

from price_action.chart_patterns.double_top import (
    DoubleTopDetector,
    detect_double_top,
)


def valid_double_top_candles():
    """
    Example Double Top structure:

        Peak 1
          /\
         /  \
        /    \      Peak 2
       /      \    /\
      /        \  /  \
             Trough
                  \
                   \  Breakdown
    """

    return [
        # 0
        {
            "open": 100.0,
            "high": 102.0,
            "low": 99.0,
            "close": 101.0,
        },

        # 1 - First peak area
        {
            "open": 101.0,
            "high": 110.0,
            "low": 100.0,
            "close": 109.0,
        },

        # 2 - Pullback
        {
            "open": 109.0,
            "high": 110.0,
            "low": 103.0,
            "close": 104.0,
        },

        # 3 - Trough
        {
            "open": 104.0,
            "high": 105.0,
            "low": 100.0,
            "close": 101.0,
        },

        # 4 - Rally
        {
            "open": 101.0,
            "high": 106.0,
            "low": 100.0,
            "close": 105.0,
        },

        # 5 - Second peak
        {
            "open": 105.0,
            "high": 110.0,
            "low": 104.0,
            "close": 109.0,
        },

        # 6 - Rejection
        {
            "open": 109.0,
            "high": 110.0,
            "low": 102.0,
            "close": 103.0,
        },

        # 7 - Neckline breakdown / confirmation
        {
            "open": 103.0,
            "high": 104.0,
            "low": 97.0,
            "close": 98.0,
        },
    ]


def print_result(title, result):
    """Print detector result in a readable format."""

    print()
    print("=" * 45)
    print(title)
    print("=" * 45)

    print(f"Pattern   : {result['pattern']}")
    print(f"Detected  : {result['detected']}")
    print(f"Direction : {result['direction']}")
    print(f"Strength  : {result['strength']}")
    print(f"Reason    : {result['reason']}")

    if result.get("details"):
        print("\nDetails:")

        for key, value in result["details"].items():
            print(f"  {key}: {value}")


def main():
    candles = valid_double_top_candles()

    # -------------------------------------------------
    # 1. Normal detection
    # -------------------------------------------------

    detector = DoubleTopDetector()

    result = detector.detect(candles)

    print_result(
        "Double Top - Normal Detection",
        result,
    )

    # -------------------------------------------------
    # 2. Confirmation required
    # -------------------------------------------------

    confirmed_detector = DoubleTopDetector(
        confirmation_required=True,
    )

    confirmed_result = confirmed_detector.detect(
        candles
    )

    print_result(
        "Double Top - Confirmation Required",
        confirmed_result,
    )

    # -------------------------------------------------
    # 3. Remove breakdown candle
    # -------------------------------------------------

    candles_without_breakdown = candles[:-1]

    unconfirmed_result = confirmed_detector.detect(
        candles_without_breakdown
    )

    print_result(
        "Double Top - Without Confirmation",
        unconfirmed_result,
    )

    # -------------------------------------------------
    # 4. Convenience function
    # -------------------------------------------------

    convenience_result = detect_double_top(
        candles
    )

    print_result(
        "Double Top - Convenience Function",
        convenience_result,
    )


if __name__ == "__main__":
    main()