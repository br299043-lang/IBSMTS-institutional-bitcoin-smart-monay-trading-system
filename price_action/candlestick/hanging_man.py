"""
IBSMTS - Price Action Hanging Man Detector
Version: 1.0

Detects Hanging Man candlestick formations.

Important:
    The candle shape alone does not establish a trade signal.
    Higher-level strategy modules should evaluate market context,
    trend, SMC, liquidity, volume, session and risk conditions.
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


class HangingManDetector:
    """
    Detect Hanging Man formations.

    Basic structural characteristics:
        - relatively small real body
        - long lower wick
        - relatively small upper wick

    Context:
        A classical Hanging Man is generally interpreted in the
        context of an established upward move. Context validation
        is intentionally left to the higher-level strategy layer.
    """

    def __init__(
        self,
        max_body_percentage: float = 35.0,
        minimum_lower_wick_percentage: float = 50.0,
        maximum_upper_wick_percentage: float = 25.0,
    ) -> None:

        self.max_body_percentage = max_body_percentage

        self.minimum_lower_wick_percentage = (
            minimum_lower_wick_percentage
        )

        self.maximum_upper_wick_percentage = (
            maximum_upper_wick_percentage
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

        if self._is_hanging_man(
            body_pct=body_pct,
            lower_pct=lower_pct,
            upper_pct=upper_pct,
        ):

            strength = self._calculate_strength(
                body_pct=body_pct,
                dominant_wick_pct=lower_pct,
                opposite_wick_pct=upper_pct,
            )

            return self._result(
                detected=True,
                pattern="Hanging Man",
                direction="BEARISH",
                strength=strength,
                reason=(
                    "Small body with dominant lower wick "
                    "and limited upper wick."
                ),
            )

        return self._result(
            detected=False,
            pattern="Hanging Man",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "Hanging Man structural conditions "
                "not satisfied."
            ),
        )

    # =====================================================
    # Pattern Rules
    # =====================================================

    def _is_hanging_man(
        self,
        body_pct: float,
        lower_pct: float,
        upper_pct: float,
    ) -> bool:

        return (
            body_pct <= self.max_body_percentage
            and lower_pct >= self.minimum_lower_wick_percentage
            and upper_pct <= self.maximum_upper_wick_percentage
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

        This is NOT a probability of a price reversal.
        """

        body_score = max(
            0.0,
            100.0 - (body_pct * 2.0),
        )

        dominant_wick_score = min(
            100.0,
            dominant_wick_pct,
        )

        opposite_wick_score = max(
            0.0,
            100.0 - (opposite_wick_pct * 2.0),
        )

        strength = (
            body_score * 0.30
            + dominant_wick_score * 0.50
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
        pattern: str = "Hanging Man",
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

def detect_hanging_man(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for HangingManDetector.
    """

    detector = HangingManDetector()

    return detector.detect(candles)