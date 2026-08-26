"""
IBSMTS - Price Action Morning Star Detector
Version: 1.0

Detects Morning Star three-candle formations.

Note:
    This detector identifies a candlestick structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class MorningStarDetector:
    """
    Detect a Morning Star formation.

    Structure:

        Candle 1 -> bearish
        Candle 2 -> small body / indecision
        Candle 3 -> bullish recovery

    The third candle should recover a meaningful portion of
    the first candle's body.
    """

    def __init__(
        self,
        minimum_first_body_percentage: float = 30.0,
        maximum_middle_body_percentage: float = 30.0,
        minimum_third_body_percentage: float = 30.0,
        minimum_recovery_percentage: float = 50.0,
    ) -> None:

        self.minimum_first_body_percentage = (
            minimum_first_body_percentage
        )

        self.maximum_middle_body_percentage = (
            maximum_middle_body_percentage
        )

        self.minimum_third_body_percentage = (
            minimum_third_body_percentage
        )

        self.minimum_recovery_percentage = (
            minimum_recovery_percentage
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
            required_candles=3,
        ):
            return self._result(
                detected=False,
                reason="At least three valid candles are required.",
            )

        first = candles[-3]
        middle = candles[-2]
        third = candles[-1]

        return self.detect_candles(
            first,
            middle,
            third,
        )

    # =====================================================
    # Three-Candle Detection
    # =====================================================

    def detect_candles(
        self,
        first: Mapping[str, Any],
        middle: Mapping[str, Any],
        third: Mapping[str, Any],
    ) -> dict[str, Any]:

        if not self._valid_candle(first):
            return self._result(
                detected=False,
                reason="First candle is invalid.",
            )

        if not self._valid_candle(middle):
            return self._result(
                detected=False,
                reason="Middle candle is invalid.",
            )

        if not self._valid_candle(third):
            return self._result(
                detected=False,
                reason="Third candle is invalid.",
            )

        first_open = float(first["open"])
        first_close = float(first["close"])

        middle_open = float(middle["open"])
        middle_close = float(middle["close"])

        third_open = float(third["open"])
        third_close = float(third["close"])

        # -------------------------------------------------
        # Candle Bodies
        # -------------------------------------------------

        first_body = abs(
            first_close - first_open
        )

        middle_body = abs(
            middle_close - middle_open
        )

        third_body = abs(
            third_close - third_open
        )

        # -------------------------------------------------
        # Candle Ranges
        # -------------------------------------------------

        first_range = (
            float(first["high"])
            - float(first["low"])
        )

        middle_range = (
            float(middle["high"])
            - float(middle["low"])
        )

        third_range = (
            float(third["high"])
            - float(third["low"])
        )

        first_body_pct = (
            first_body / first_range * 100.0
        )

        middle_body_pct = (
            middle_body / middle_range * 100.0
        )

        third_body_pct = (
            third_body / third_range * 100.0
        )

        # -------------------------------------------------
        # Direction
        # -------------------------------------------------

        first_bearish = (
            first_close < first_open
        )

        third_bullish = (
            third_close > third_open
        )

        # -------------------------------------------------
        # Recovery
        # -------------------------------------------------

        # Midpoint of the first candle's body.
        first_body_midpoint = (
            first_open + first_close
        ) / 2.0

        recovery = (
            third_close >= first_body_midpoint
        )

        # Quantify how much of the first body was recovered.
        if first_body > 0:

            recovered_amount = (
                third_close - first_close
            )

            recovery_percentage = (
                recovered_amount
                / first_body
                * 100.0
            )

        else:

            recovery_percentage = 0.0

        # -------------------------------------------------
        # Morning Star Conditions
        # -------------------------------------------------

        structure_valid = (
            first_bearish
            and third_bullish
            and (
                first_body_pct
                >= self.minimum_first_body_percentage
            )
            and (
                middle_body_pct
                <= self.maximum_middle_body_percentage
            )
            and (
                third_body_pct
                >= self.minimum_third_body_percentage
            )
            and recovery
            and (
                recovery_percentage
                >= self.minimum_recovery_percentage
            )
        )

        if structure_valid:

            strength = self._calculate_strength(
                first_body_pct=first_body_pct,
                middle_body_pct=middle_body_pct,
                third_body_pct=third_body_pct,
                recovery_percentage=recovery_percentage,
            )

            return self._result(
                detected=True,
                pattern="Morning Star",
                direction="BULLISH",
                strength=strength,
                reason=(
                    "Three-candle bullish reversal structure "
                    "with meaningful recovery."
                ),
            )

        return self._result(
            detected=False,
            pattern="Morning Star",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "Morning Star conditions "
                "not satisfied."
            ),
        )

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        first_body_pct: float,
        middle_body_pct: float,
        third_body_pct: float,
        recovery_percentage: float,
    ) -> float:
        """
        Calculate structural quality from 0 to 100.

        This is not a probability of future price movement.
        """

        first_body_score = min(
            100.0,
            first_body_pct,
        )

        middle_body_score = max(
            0.0,
            100.0 - (middle_body_pct * 2.0),
        )

        third_body_score = min(
            100.0,
            third_body_pct,
        )

        recovery_score = min(
            100.0,
            recovery_percentage,
        )

        strength = (
            first_body_score * 0.25
            + middle_body_score * 0.20
            + third_body_score * 0.25
            + recovery_score * 0.30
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

            open_price = float(candle["open"])
            high = float(candle["high"])
            low = float(candle["low"])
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
        pattern: str = "Morning Star",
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

def detect_morning_star(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for MorningStarDetector.
    """

    detector = MorningStarDetector()

    return detector.detect(candles)