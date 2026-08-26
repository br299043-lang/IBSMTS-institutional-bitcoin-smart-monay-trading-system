"""
IBSMTS - Price Action Inside Bar Detector
Version: 1.0

Detects Inside Bar two-candle formations.

Note:
    This detector identifies candle structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class InsideBarDetector:
    """
    Detect an Inside Bar formation.

    Structure:

        Mother candle -> larger range
        Inside candle -> completely contained within
                         the mother candle's range

    Condition:

        inside.high <= mother.high
        inside.low  >= mother.low
    """

    def __init__(
        self,
        maximum_range_ratio: float = 1.0,
        minimum_mother_range: float = 0.0,
    ) -> None:

        self.maximum_range_ratio = maximum_range_ratio
        self.minimum_mother_range = minimum_mother_range

    # =====================================================
    # Public Detection
    # =====================================================

    def detect(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:

        if not validate_pattern_input(
            candles,
            required_candles=2,
        ):
            return self._result(
                detected=False,
                reason="At least two valid candles are required.",
            )

        mother = candles[-2]
        inside = candles[-1]

        return self.detect_candles(
            mother,
            inside,
        )

    # =====================================================
    # Two-Candle Detection
    # =====================================================

    def detect_candles(
        self,
        mother: Mapping[str, Any],
        inside: Mapping[str, Any],
    ) -> dict[str, Any]:

        if not self._valid_candle(mother):
            return self._result(
                detected=False,
                reason="Mother candle is invalid.",
            )

        if not self._valid_candle(inside):
            return self._result(
                detected=False,
                reason="Inside candle is invalid.",
            )

        mother_high = float(mother["high"])
        mother_low = float(mother["low"])

        inside_high = float(inside["high"])
        inside_low = float(inside["low"])

        mother_range = (
            mother_high - mother_low
        )

        inside_range = (
            inside_high - inside_low
        )

        if mother_range <= self.minimum_mother_range:
            return self._result(
                detected=False,
                reason="Mother candle range is too small.",
            )

        # -------------------------------------------------
        # Inside Bar Conditions
        # -------------------------------------------------

        high_contained = (
            inside_high <= mother_high
        )

        low_contained = (
            inside_low >= mother_low
        )

        range_ratio = (
            inside_range / mother_range
        )

        size_valid = (
            range_ratio <= self.maximum_range_ratio
        )

        if (
            high_contained
            and low_contained
            and size_valid
        ):

            strength = self._calculate_strength(
                mother_range=mother_range,
                inside_range=inside_range,
            )

            direction = self._get_direction(
                inside
            )

            return self._result(
                detected=True,
                pattern="Inside Bar",
                direction=direction,
                strength=strength,
                reason=(
                    "The inside candle is completely "
                    "contained within the mother candle."
                ),
            )

        return self._result(
            detected=False,
            pattern="Inside Bar",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "Inside Bar range conditions "
                "not satisfied."
            ),
        )

    # =====================================================
    # Direction
    # =====================================================

    @staticmethod
    def _get_direction(
        candle: Mapping[str, Any],
    ) -> str:

        try:
            open_price = float(candle["open"])
            close = float(candle["close"])

        except (KeyError, TypeError, ValueError):
            return "NEUTRAL"

        if close > open_price:
            return "BULLISH"

        if close < open_price:
            return "BEARISH"

        return "NEUTRAL"

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        mother_range: float,
        inside_range: float,
    ) -> float:
        """
        Calculate structural compression quality.

        A smaller inside range relative to the mother candle
        indicates stronger range compression.

        This is NOT a breakout probability.
        """

        if mother_range <= 0:
            return 0.0

        ratio = inside_range / mother_range

        compression_score = (
            100.0 - (ratio * 100.0)
        )

        return round(
            max(
                0.0,
                min(100.0, compression_score),
            ),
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
        pattern: str = "Inside Bar",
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

def detect_inside_bar(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for InsideBarDetector.
    """

    detector = InsideBarDetector()

    return detector.detect(candles)