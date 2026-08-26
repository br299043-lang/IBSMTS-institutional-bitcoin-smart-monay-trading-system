"""
IBSMTS - Double Bottom Example
"""

from price_action.chart_patterns.double_bottom import (
    DoubleBottomDetector,
)


def print_result(number: int, result: dict) -> None:
    print(f"\nCandle Set #{number}")
    print("-" * 40)
    print(f"Pattern   : {result['pattern']}")
    print(f"Detected  : {result['detected']}")
    print(f"Direction : {result['direction']}")
    print(f"Strength  : {result['strength']}")
    print(f"Reason    : {result['reason']}")

    if result["details"]:
        print("Details   :")
        for key, value in result["details"].items():
            print(f"  {key:<30}: {value}")


def main() -> None:

    detector = DoubleBottomDetector()

    # =====================================================
    # Example 1 - Valid Double Bottom
    # =====================================================

    candles_1 = [
        {
            "open": 100.0,
            "high": 102.0,
            "low": 95.0,
            "close": 97.0,
        },
        {
            "open": 97.0,
            "high": 99.0,
            "low": 90.0,
            "close": 92.0,
        },
        {
            "open": 92.0,
            "high": 105.0,
            "low": 91.0,
            "close": 103.0,
        },
        {
            "open": 103.0,
            "high": 104.0,
            "low": 96.0,
            "close": 98.0,
        },
        {
            "open": 98.0,
            "high": 100.0,
            "low": 91.0,
            "close": 93.0,
        },
        {
            "open": 93.0,
            "high": 101.0,
            "low": 92.0,
            "close": 100.0,
        },
        {
            "open": 100.0,
            "high": 108.0,
            "low": 99.0,
            "close": 106.0,
        },
    ]

    result_1 = detector.detect(candles_1)
    print_result(1, result_1)

    # =====================================================
    # Example 2 - No Double Bottom
    # =====================================================

    candles_2 = [
        {
            "open": 100.0,
            "high": 102.0,
            "low": 95.0,
            "close": 97.0,
        },
        {
            "open": 97.0,
            "high": 99.0,
            "low": 90.0,
            "close": 92.0,
        },
        {
            "open": 92.0,
            "high": 98.0,
            "low": 91.0,
            "close": 96.0,
        },
        {
            "open": 96.0,
            "high": 100.0,
            "low": 94.0,
            "close": 98.0,
        },
        {
            "open": 98.0,
            "high": 102.0,
            "low": 80.0,
            "close": 82.0,
        },
        {
            "open": 82.0,
            "high": 85.0,
            "low": 79.0,
            "close": 81.0,
        },
        {
            "open": 81.0,
            "high": 84.0,
            "low": 78.0,
            "close": 80.0,
        },
    ]

    result_2 = detector.detect(candles_2)
    print_result(2, result_2)

    # =====================================================
    # Example 3 - Confirmation Required
    # =====================================================

    detector_confirmed = DoubleBottomDetector(
        confirmation_required=True,
    )

    candles_3 = [
        {
            "open": 100.0,
            "high": 102.0,
            "low": 95.0,
            "close": 97.0,
        },
        {
            "open": 97.0,
            "high": 99.0,
            "low": 90.0,
            "close": 92.0,
        },
        {
            "open": 92.0,
            "high": 105.0,
            "low": 91.0,
            "close": 103.0,
        },
        {
            "open": 103.0,
            "high": 104.0,
            "low": 96.0,
            "close": 98.0,
        },
        {
            "open": 98.0,
            "high": 100.0,
            "low": 91.0,
            "close": 93.0,
        },
        {
            "open": 93.0,
            "high": 101.0,
            "low": 92.0,
            "close": 100.0,
        },
        {
            "open": 100.0,
            "high": 108.0,
            "low": 99.0,
            "close": 106.0,
        },
    ]

    result_3 = detector_confirmed.detect(candles_3)
    print_result(3, result_3)


if __name__ == "__main__":
    main()