"""
IBSMTS - Triangle Pattern Example

Demonstrates:
    - Ascending Triangle
    - Descending Triangle
    - Symmetrical Triangle
"""

from price_action.chart_patterns.triangle import TriangleDetector


def ascending_candles():
    return [
        {"open": 101.0, "high": 103.0, "low": 99.0, "close": 102.0},
        {"open": 103.0, "high": 105.0, "low": 101.0, "close": 104.0},
        {"open": 108.0, "high": 110.0, "low": 104.0, "close": 108.0},
        {"open": 105.0, "high": 108.0, "low": 100.0, "close": 103.0},
        {"open": 108.0, "high": 110.0, "low": 105.0, "close": 108.0},
        {"open": 106.0, "high": 109.0, "low": 102.0, "close": 104.0},
        {"open": 111.0, "high": 113.0, "low": 108.0, "close": 112.0},
        {"open": 112.0, "high": 114.0, "low": 109.0, "close": 113.0},
        {"open": 113.0, "high": 115.0, "low": 110.0, "close": 114.0},
        {"open": 114.0, "high": 116.0, "low": 111.0, "close": 115.0},
    ]


def descending_candles():
    return [
        {"open": 105.0, "high": 107.0, "low": 102.0, "close": 105.0},
        {"open": 106.0, "high": 108.0, "low": 101.0, "close": 107.0},
        {"open": 108.0, "high": 110.0, "low": 104.0, "close": 108.0},
        {"open": 105.0, "high": 107.0, "low": 100.0, "close": 103.0},
        {"open": 106.0, "high": 108.0, "low": 103.0, "close": 106.0},
        {"open": 103.0, "high": 107.0, "low": 100.0, "close": 104.0},
        {"open": 102.0, "high": 106.0, "low": 102.0, "close": 103.0},
        {"open": 99.0, "high": 103.0, "low": 97.0, "close": 98.0},
        {"open": 98.0, "high": 102.0, "low": 96.0, "close": 97.0},
        {"open": 97.0, "high": 101.0, "low": 95.0, "close": 96.0},
        {"open": 96.0, "high": 100.0, "low": 94.0, "close": 95.0},
    ]


def symmetrical_candles():
    return [
        {"open": 101.0, "high": 103.0, "low": 99.0, "close": 102.0},
        {"open": 103.0, "high": 106.0, "low": 101.0, "close": 104.0},
        {"open": 108.0, "high": 110.0, "low": 104.0, "close": 108.0},
        {"open": 105.0, "high": 107.0, "low": 100.0, "close": 103.0},
        {"open": 106.0, "high": 108.0, "low": 105.0, "close": 107.0},
        {"open": 106.0, "high": 107.0, "low": 102.0, "close": 104.0},
        {"open": 108.0, "high": 109.0, "low": 104.0, "close": 107.0},
        {"open": 110.0, "high": 112.0, "low": 108.0, "close": 111.0},
        {"open": 111.0, "high": 113.0, "low": 109.0, "close": 112.0},
        {"open": 112.0, "high": 114.0, "low": 110.0, "close": 113.0},
    ]


def print_result(title, result):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    print(f"Pattern   : {result['pattern']}")
    print(f"Detected  : {result['detected']}")
    print(f"Direction : {result['direction']}")
    print(f"Strength  : {result['strength']}")
    print(f"Reason    : {result['reason']}")

    if result["details"]:
        print("\nDetails:")

        for key, value in result["details"].items():
            print(f"{key}: {value}")


def main():
    detector = TriangleDetector()

    ascending_result = detector.detect(
        ascending_candles()
    )

    descending_result = detector.detect(
        descending_candles()
    )

    symmetrical_result = detector.detect(
        symmetrical_candles()
    )

    print_result(
        "ASCENDING TRIANGLE",
        ascending_result,
    )

    print_result(
        "DESCENDING TRIANGLE",
        descending_result,
    )

    print_result(
        "SYMMETRICAL TRIANGLE",
        symmetrical_result,
    )


if __name__ == "__main__":
    main()