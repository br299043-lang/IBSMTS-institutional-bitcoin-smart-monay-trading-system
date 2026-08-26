"""
IBSMTS - Price Action Shooting Star Detector
Version: 1.0

Detects Shooting Star candlestick formations.

Important:
    A candlestick pattern is an observation, not a guaranteed
    trade signal. Higher-level strategy modules should combine
    it with trend, SMC, liquidity, volume, session and risk
    conditions before making a trading decision.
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


class ShootingStarDetector:
    """
    Detect Shooting Star formations.

    Basic structural characteristics:
        - relatively small body
        - dominant upper wick
        - relatively small lower wick
    """

    def __init__(
        self,
        max_body_percentage: float = 35.0,
        minimum_upper_wick_percentage: float = 50.0,
        maximum_lower_wick_percentage: float = 25.0,
    ) -> None:

        self.max_body_percentage = max_body_percentage
        self.minimum_upper_wick_percentage = (
            minimum_upper_wick_percentage
        )
        self.maximum_lower_wick_percentage = (
            maximum_lower_wick_percentage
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

        if self._is_shooting_star(
            body_pct=body_pct,
            upper_pct=upper_pct,
            lower_pct=lower_pct,
        ):
            strength = self._calculate_strength(
                body_pct=body_pct,
                dominant_wick_pct=upper_pct,
                opposite_wick_pct=lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Shooting Star",
                direction="BEARISH",
                strength=strength,
                reason="Small body with dominant upper wick.",
            )

        return self._result(
            detected=False,
            pattern="Shooting Star",
            direction="NEUTRAL",
            strength=0.0,
            reason="Shooting Star conditions not satisfied.",
        )

    # =====================================================
    # Pattern Rules
    # =====================================================

    def _is_shooting_star(
        self,
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        return (
            body_pct <= self.max_body_percentage
            and upper_pct >= self.minimum_upper_wick_percentage
            and lower_pct <= self.maximum_lower_wick_percentage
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
        """
        Calculate structural pattern quality from 0 to 100.

        This is NOT a prediction of profitability.
        """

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
    # OHLC Validation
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
        pattern: str = "Shooting Star",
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

def detect_shooting_star(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for ShootingStarDetector.
    """

    detector = ShootingStarDetector()

    return detector.detect(candles)