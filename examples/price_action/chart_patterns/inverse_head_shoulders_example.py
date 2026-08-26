"""
IBSMTS - Inverse Head and Shoulders Example

Demonstrates:

    1. Normal detection
    2. Confirmation-required detection
    3. Convenience function
"""

from __future__ import annotations

import sys
from pathlib import Path


# -----------------------------------------------------
# Make project root importable when running:
#
# python examples/price_action/chart_patterns/
# inverse_head_shoulders_example.py
# -----------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from price_action.chart_patterns.inverse_head_shoulders import (
    InverseHeadShouldersDetector,
    detect_inverse_head_shoulders,
)


def inverse_head_shoulders_candles():
    """
    Example Inverse Head and Shoulders structure.

    Swing lows:
        candle 1 -> Left Shoulder
        candle 4 -> Head
        candle 7 -> Right Shoulder

    Swing highs:
        candle 2 -> First Neckline Peak
        candle 5 -> Second Neckline Peak

    candle 9:
        Neckline breakout confirmation.
    """

    return [
        # 0 - pre-pattern
        {
            "open": 101.0,
            "high": 103.0,
            "low": 98.0,
            "close": 100.0,
        },

        # 1 - Left Shoulder
        {
            "open": 94.0,
            "high": 100.0,
            "low": 90.0,
            "close": 92.0,
        },

        # 2 - First Neckline Peak
        {
            "open": 98.0,
            "high": 105.0,
            "low": 94.0,
            "close": 103.0,
        },

        # 3 - Move toward Head
        {
            "open": 96.0,
            "high": 101.0,
            "low": 92.0,
            "close": 95.0,
        },

        # 4 - Head
        {
            "open": 84.0,
            "high": 96.0,
            "low": 80.0,
            "close": 85.0,
        },

        # 5 - Second Neckline Peak
        {
            "open": 98.0,
            "high": 104.0,
            "low": 93.0,
            "close": 102.0,
        },

        # 6 - Move toward Right Shoulder
        {
            "open": 97.0,
            "high": 100.0,
            "low": 95.0,
            "close": 98.0,
        },

        # 7 - Right Shoulder
        {
            "open": 94.0,
            "high": 99.0,
            "low": 91.0,
            "close": 95.0,
        },

        # 8 - After Right Shoulder
        # No breakout yet.
        {
            "open": 95.0,
            "high": 100.0,
            "low": 93.0,
            "close": 97.0,
        },

        # 9 - Neckline breakout confirmation
        {
            "open": 98.0,
            "high": 109.0,
            "low": 97.0,
            "close": 106.0,
        },
    ]


def print_result(title: str, result: dict) -> None:
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)

    print(f"Detected : {result['detected']}")
    print(f"Pattern  : {result['pattern']}")
    print(f"Direction: {result['direction']}")
    print(f"Strength : {result['strength']}")
    print(f"Reason   : {result['reason']}")

    if result["details"]:
        print("Details  :")
        for key, value in result["details"].items():
            print(f"  {key}: {value}")


def main() -> None:
    candles = inverse_head_shoulders_candles()

    # -------------------------------------------------
    # Normal detector
    # -------------------------------------------------

    detector = InverseHeadShouldersDetector()

    result = detector.detect(candles)

    print_result(
        "IBSMTS - Inverse Head and Shoulders",
        result,
    )

    # -------------------------------------------------
    # Confirmation required
    # -------------------------------------------------

    confirmation_detector = InverseHeadShouldersDetector(
        confirmation_required=True,
    )

    confirmed_result = confirmation_detector.detect(
        candles
    )

    print_result(
        "Inverse Head and Shoulders - Confirmation Required",
        confirmed_result,
    )

    # -------------------------------------------------
    # Convenience function
    # -------------------------------------------------

    convenience_result = detect_inverse_head_shoulders(
        candles
    )

    print()
    print("=" * 60)
    print("Convenience Function")
    print("=" * 60)

    print(
        f"Detected : "
        f"{convenience_result['detected']}"
    )

    print(
        f"Pattern  : "
        f"{convenience_result['pattern']}"
    )

    print(
        f"Direction: "
        f"{convenience_result['direction']}"
    )

    print(
        f"Strength : "
        f"{convenience_result['strength']}"
    )


if __name__ == "__main__":
    main()