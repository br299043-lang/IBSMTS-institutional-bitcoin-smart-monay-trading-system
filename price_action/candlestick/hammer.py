"""
IBSMTS - Price Action Hammer Detector
Version: 1.0

Detects Hammer and Inverted Hammer candlestick formations.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.candle_utils import (
    body_percentage,
    lower_wick_percentage,
    upper_wick_percentage,
)
from price_action.utils.validators import validate_pattern_input


class HammerDetector:
    """
    Detect Hammer-family candlestick patterns.

    Hammer:
        - small body
        - long lower wick
        - small upper wick

    Inverted Hammer:
        - small body
        - long upper wick
        - small lower wick

    Note:
        The candle shape alone does not establish a trade.
        Context such as trend, location, liquidity and SMC
        confirmation should be evaluated by higher layers.
    """

    def __init__(
        self,
        max_body_percentage: float = 35.0,
        minimum_dominant_wick_percentage: float = 50.0,
        maximum_opposite_wick_percentage: float = 25.0,
    ) -> None:

        self.max_body_percentage = max_body_percentage
        self.minimum_dominant_wick_percentage = (
            minimum_dominant_wick_percentage
        )
        self.maximum_opposite_wick_percentage = (
            maximum_opposite_wick_percentage
        )

    # =====================================================
    # Public Detection
    # =====================================================

    def detect(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:

        if not validate_pattern_input(
            candles,
            required_candles=1,
        ):
            return self._result(
                detected=False,
                reason="Invalid candle input.",
            )

        return self.detect_candle(candles[-1])

    # =====================================================
    # Single Candle Detection
    # =====================================================

    def detect_candle(
        self,
        candle: Mapping[str, Any],
    ) -> dict[str, Any]:

        if not self._valid_candle(candle):
            return self._result(
                detected=False,
                reason="Invalid OHLC candle.",
            )

        body_pct = body_percentage(candle)
        upper_pct = upper_wick_percentage(candle)
        lower_pct = lower_wick_percentage(candle)

        # Standard Hammer
        if self._is_hammer(
            body_pct,
            lower_pct,
            upper_pct,
        ):
            strength = self._calculate_strength(
                body_pct,
                lower_pct,
                upper_pct,
            )

            return self._result(
                detected=True,
                pattern="Hammer",
                direction="BULLISH",
                strength=strength,
                reason="Small body with dominant lower wick.",
            )

        # Inverted Hammer
        if self._is_inverted_hammer(
            body_pct,
            upper_pct,
            lower_pct,
        ):
            strength = self._calculate_strength(
                body_pct,
                upper_pct,
                lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Inverted Hammer",
                direction="BULLISH",
                strength=strength,
                reason="Small body with dominant upper wick.",
            )

        return self._result(
            detected=False,
            pattern="Hammer",
            direction="NEUTRAL",
            strength=0.0,
            reason="Hammer conditions not satisfied.",
        )

    # =====================================================
    # Hammer
    # =====================================================

    def _is_hammer(
        self,
        body_pct: float,
        lower_pct: float,
        upper_pct: float,
    ) -> bool:

        return (
            body_pct <= self.max_body_percentage
            and lower_pct >= self.minimum_dominant_wick_percentage
            and upper_pct <= self.maximum_opposite_wick_percentage
        )

    # =====================================================
    # Inverted Hammer
    # =====================================================

    def _is_inverted_hammer(
        self,
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        return (
            body_pct <= self.max_body_percentage
            and upper_pct >= self.minimum_dominant_wick_percentage
            and lower_pct <= self.maximum_opposite_wick_percentage
        )

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        body_pct: float,
        dominant_wick_pct: float,
        opposite_wick_pct: float,
    ) -> float:

        dominant_wick_score = min(
            dominant_wick_pct,
            100.0,
        )

        body_score = max(
            0.0,
            100.0 - body_pct,
        )

        opposite_wick_score = max(
            0.0,
            100.0 - (opposite_wick_pct * 2.0),
        )

        strength = (
            dominant_wick_score * 0.50
            + body_score * 0.30
            + opposite_wick_score * 0.20
        )

        return round(
            max(0.0, min(100.0, strength)),
            2,
        )

    # =====================================================
    # Validation
    # =====================================================

    @staticmethod
    def _valid_candle(
        candle: Mapping[str, Any],
    ) -> bool:

        try:
            high = float(candle["high"])
            low = float(candle["low"])
            open_price = float(candle["open"])
            close = float(candle["close"])

        except (KeyError, TypeError, ValueError):
            return False

        if high <= low:
            return False

        if high < max(open_price, close):
            return False

        if low > min(open_price, close):
            return False

        return True

    # =====================================================
    # Standard Result
    # =====================================================

    @staticmethod
    def _result(
        detected: bool,
        pattern: str = "Hammer",
        direction: str = "NEUTRAL",
        strength: float = 0.0,
        reason: str = "",
    ) -> dict[str, Any]:

        return {
            "pattern": pattern,
            "detected": detected,
            "direction": direction,
            "strength": round(strength, 2),
            "reason": reason,
        }


# =========================================================
# Convenience Function
# =========================================================

def detect_hammer(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for HammerDetector.
    """

    detector = HammerDetector()

    return detector.detect(candles)