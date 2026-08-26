"""
IBSMTS - Flag Pattern Example

Demonstrates:
    - Bullish Flag detection
    - Bearish Flag detection
    - Confirmation
    - Convenience function
"""

from __future__ import annotations

import sys
from pathlib import Path


# =========================================================
# Project Root
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# =========================================================
# Imports
# =========================================================

from price_action.chart_patterns.flag import (
    FlagDetector,
    detect_flag,
)


# =========================================================
# Bullish Example
# =========================================================

def bullish_flag_candles():
    return [
        {
            "open": 100.0,
            "high": 103.0,
            "low": 99.0,
            "close": 102.0,
        },
        {
            "open": 102.0,
            "high": 106.0,
            "low": 101.0,
            "close": 105.0,
        },
        {
            "open": 105.0,
            "high": 109.0,
            "low": 104.0,
            "close": 108.0,
        },
        {
            "open": 108.0,
            "high": 113.0,
            "low": 107.0,
            "close": 112.0,
        },
        {
            "open": 112.0,
            "high": 113.0,
            "low": 110.0,
            "close": 111.0,
        },
        {
            "open": 111.0,
            "high": 112.0,
            "low": 108.0,
            "close": 109.0,
        },
        {
            "open": 109.0,
            "high": 111.0,
            "low": 107.0,
            "close": 108.0,
        },
        {
            "open": 108.0,
            "high": 110.0,
            "low": 106.0,
            "close": 107.0,
        },
        {
            "open": 107.0,
            "high": 109.0,
            "low": 106.0,
            "close": 107.0,
        },
        {
            "open": 107.0,
            "high": 115.0,
            "low": 106.0,
            "close": 114.0,
        },
    ]


# =========================================================
# Bearish Example
# =========================================================

def bearish_flag_candles():
    return [
        {
            "open": 112.0,
            "high": 113.0,
            "low": 107.0,
            "close": 108.0,
        },
        {
            "open": 108.0,
            "high": 109.0,
            "low": 103.0,
            "close": 104.0,
        },
        {
            "open": 104.0,
            "high": 105.0,
            "low": 99.0,
            "close": 100.0,
        },
        {
            "open": 100.0,
            "high": 101.0,
            "low": 94.0,
            "close": 95.0,
        },
        {
            "open": 95.0,
            "high": 98.0,
            "low": 94.0,
            "close": 97.0,
        },
        {
            "open": 97.0,
            "high": 100.0,
            "low": 96.0,
            "close": 99.0,
        },
        {
            "open": 99.0,
            "high": 102.0,
            "low": 98.0,
            "close": 101.0,
        },
        {
            "open": 101.0,
            "high": 103.0,
            "low": 99.0,
            "close": 102.0,
        },
        {
            "open": 102.0,
            "high": 104.0,
            "low": 100.0,
            "close": 103.0,
        },
        {
            "open": 103.0,
            "high": 104.0,
            "low": 90.0,
            "close": 91.0,
        },
    ]


# =========================================================
# Main
# =========================================================

def main() -> None:
    print("=" * 60)
    print("IBSMTS - Flag Pattern Detector")
    print("=" * 60)

    bullish = bullish_flag_candles()

    print("\nBullish Flag")
    print("-" * 60)

    result = FlagDetector().detect(bullish)

    print("Detected :", result["detected"])
    print("Pattern  :", result["pattern"])
    print("Direction:", result["direction"])
    print("Strength :", result["strength"])
    print("Reason   :", result["reason"])
    print("Details  :", result["details"])

    print("\nBullish Flag with Confirmation Required")
    print("-" * 60)

    confirmed_detector = FlagDetector(
        confirmation_required=True,
    )

    result = confirmed_detector.detect(bullish)

    print("Detected :", result["detected"])
    print("Pattern  :", result["pattern"])
    print("Direction:", result["direction"])
    print("Strength :", result["strength"])
    print("Reason   :", result["reason"])
    print("Details  :", result["details"])

    print("\nBearish Flag")
    print("-" * 60)

    bearish = bearish_flag_candles()

    result = FlagDetector().detect(bearish)

    print("Detected :", result["detected"])
    print("Pattern  :", result["pattern"])
    print("Direction:", result["direction"])
    print("Strength :", result["strength"])
    print("Reason   :", result["reason"])
    print("Details  :", result["details"])

    print("\nConvenience Function")
    print("-" * 60)

    result = detect_flag(bullish)

    print("Detected :", result["detected"])
    print("Pattern  :", result["pattern"])
    print("Direction:", result["direction"])


if __name__ == "__main__":
    main()