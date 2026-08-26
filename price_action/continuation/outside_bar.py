"""
IBSMTS - Price Action Outside Bar Detector
Version: 1.0

Detects Outside Bar two-candle formations.

Note:
    This detector identifies candle structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class OutsideBarDetector:
    """
    Detect an Outside Bar formation.

    Structure:

        Previous candle -> smaller range
        Current candle  -> larger range

    Conditions:

        current.high > previous.high
        current.low  < previous.low

    The current candle therefore expands beyond both sides
    of the previous candle's range.
    """

    def __init__(
        self,
        minimum_range_expansion_percentage: float = 0.0,
        minimum_body_percentage: float = 20.0,
    ) -> None:

        self.minimum_range_expansion_percentage = (
            minimum_range_expansion_percentage
        )

        self.minimum_body_percentage = (
            minimum_body_percentage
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
            required_candles=2,
        ):
            return self._result(
                detected=False,
                reason="At least two valid candles are required.",
            )

        previous = candles[-2]
        current = candles[-1]

        return self.detect_candles(
            previous,
            current,
        )

    # =====================================================
    # Two-Candle Detection
    # =====================================================

    def detect_candles(
        self,
        previous: Mapping[str, Any],
        current: Mapping[str, Any],
    ) -> dict[str, Any]:

        if not self._valid_candle(previous):
            return self._result(
                detected=False,
                reason="Previous candle is invalid.",
            )

        if not self._valid_candle(current):
            return self._result(
                detected=False,
                reason="Current candle is invalid.",
            )

        previous_high = float(previous["high"])
        previous_low = float(previous["low"])

        current_high = float(current["high"])
        current_low = float(current["low"])

        previous_range = (
            previous_high - previous_low
        )

        current_range = (
            current_high - current_low
        )

        if previous_range <= 0:
            return self._result(
                detected=False,
                reason="Previous candle range is invalid.",
            )

        # -------------------------------------------------
        # Range Expansion
        # -------------------------------------------------

        high_expanded = (
            current_high > previous_high
        )

        low_expanded = (
            current_low < previous_low
        )

        range_expansion_percentage = (
            (
                current_range - previous_range
            )
            / previous_range
            * 100.0
        )

        expansion_valid = (
            range_expansion_percentage
            >= self.minimum_range_expansion_percentage
        )

        # -------------------------------------------------
        # Current Candle Body
        # -------------------------------------------------

        current_open = float(current["open"])
        current_close = float(current["close"])

        current_body = abs(
            current_close - current_open
        )

        current_body_percentage = (
            current_body
            / current_range
            * 100.0
        )

        body_valid = (
            current_body_percentage
            >= self.minimum_body_percentage
        )

        # -------------------------------------------------
        # Final Pattern
        # -------------------------------------------------

        if (
            high_expanded
            and low_expanded
            and expansion_valid
            and body_valid
        ):

            direction = self._get_direction(
                current_open,
                current_close,
            )

            strength = self._calculate_strength(
                range_expansion_percentage=(
                    range_expansion_percentage
                ),
                body_percentage=current_body_percentage,
            )

            return self._result(
                detected=True,
                pattern="Outside Bar",
                direction=direction,
                strength=strength,
                reason=(
                    "Current candle expanded beyond both "
                    "the previous high and previous low."
                ),
            )

        return self._result(
            detected=False,
            pattern="Outside Bar",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "Outside Bar range-expansion conditions "
                "not satisfied."
            ),
        )

    # =====================================================
    # Direction
    # =====================================================

    @staticmethod
    def _get_direction(
        open_price: float,
        close: float,
    ) -> str:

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
        range_expansion_percentage: float,
        body_percentage: float,
    ) -> float:
        """
        Calculate structural quality from 0 to 100.

        This is NOT a prediction of breakout direction
        or future price movement.
        """

        expansion_score = min(
            100.0,
            max(
                0.0,
                range_expansion_percentage,
            ),
        )

        body_score = min(
            100.0,
            max(
                0.0,
                body_percentage,
            ),
        )

        strength = (
            expansion_score * 0.55
            + body_score * 0.45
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
        pattern: str = "Outside Bar",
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

def detect_outside_bar(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for OutsideBarDetector.
    """

    detector = OutsideBarDetector()

    return detector.detect(candles)