"""
IBSMTS - Wedge Detector Example
"""

from price_action.chart_patterns.wedge import WedgeDetector


def rising_wedge_candles():
    return [
        {"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0},
        {"open": 101.0, "high": 110.0, "low": 100.0, "close": 105.0},
        {"open": 104.0, "high": 106.0, "low": 100.0, "close": 103.0},
        {"open": 106.0, "high": 112.0, "low": 105.0, "close": 109.0},
        {"open": 108.0, "high": 109.0, "low": 102.0, "close": 105.0},
        {"open": 106.0, "high": 110.0, "low": 105.0, "close": 108.0},
        {"open": 108.0, "high": 111.0, "low": 106.0, "close": 109.0},
        {"open": 106.0, "high": 108.0, "low": 98.0, "close": 99.0},
        {"open": 99.0, "high": 101.0, "low": 97.0, "close": 100.0},
        {"open": 100.0, "high": 102.0, "low": 98.0, "close": 100.0},
    ]


def falling_wedge_candles():
    return [
        {"open": 120.0, "high": 121.0, "low": 119.0, "close": 120.0},
        {"open": 119.0, "high": 110.0, "low": 108.0, "close": 109.0},
        {"open": 108.0, "high": 109.0, "low": 100.0, "close": 104.0},
        {"open": 106.0, "high": 108.0, "low": 104.0, "close": 105.0},
        {"open": 104.0, "high": 105.0, "low": 99.0, "close": 101.0},
        {"open": 102.0, "high": 104.0, "low": 100.0, "close": 102.0},
        {"open": 101.0, "high": 103.0, "low": 99.5, "close": 101.0},
        {"open": 107.0, "high": 112.0, "low": 106.0, "close": 111.0},
        {"open": 111.0, "high": 113.0, "low": 109.0, "close": 112.0},
        {"open": 112.0, "high": 114.0, "low": 110.0, "close": 113.0},
    ]


def print_result(title, result):
    print("=" * 60)
    print(title)
    print("=" * 60)

    print(f"Pattern   : {result['pattern']}")
    print(f"Detected  : {result['detected']}")
    print(f"Direction : {result['direction']}")
    print(f"Strength  : {result['strength']}")
    print(f"Reason    : {result['reason']}")

    print("\nDetails:")

    for key, value in result["details"].items():
        print(f"{key}: {value}")

    print()


def main():
    detector = WedgeDetector()

    rising_result = detector.detect(
        rising_wedge_candles()
    )

    falling_result = detector.detect(
        falling_wedge_candles()
    )

    print_result(
        "RISING WEDGE",
        rising_result,
    )

    print_result(
        "FALLING WEDGE",
        falling_result,
    )


if __name__ == "__main__":
    main()