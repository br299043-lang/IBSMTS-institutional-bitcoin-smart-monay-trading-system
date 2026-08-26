"""
IBSMTS - Price Action Bullish Engulfing Detector
Version: 1.0

Detects bullish engulfing candlestick formations.

Note:
    This detector identifies candle structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class BullishEngulfingDetector:
    """
    Detect a Bullish Engulfing pattern.

    Basic structure:

        Candle 1 -> bearish
        Candle 2 -> bullish

    The real body of Candle 2 must engulf the real body
    of Candle 1.
    """

    def __init__(
        self,
        minimum_body_ratio: float = 1.0,
        minimum_body_percentage: float = 20.0,
    ) -> None:

        self.minimum_body_ratio = minimum_body_ratio
        self.minimum_body_percentage = minimum_body_percentage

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

        previous_open = float(previous["open"])
        previous_close = float(previous["close"])

        current_open = float(current["open"])
        current_close = float(current["close"])

        previous_body = abs(
            previous_close - previous_open
        )

        current_body = abs(
            current_close - current_open
        )

        # First candle must be bearish.
        previous_bearish = (
            previous_close < previous_open
        )

        # Second candle must be bullish.
        current_bullish = (
            current_close > current_open
        )

        # Current body must engulf previous body.
        body_engulfed = (
            current_open <= previous_close
            and current_close >= previous_open
        )

        # Avoid treating extremely tiny candles as a strong
        # engulfing structure.
        previous_range = (
            float(previous["high"])
            - float(previous["low"])
        )

        current_range = (
            float(current["high"])
            - float(current["low"])
        )

        previous_body_pct = (
            previous_body / previous_range * 100.0
        )

        current_body_pct = (
            current_body / current_range * 100.0
        )

        strong_enough = (
            previous_body_pct
            >= self.minimum_body_percentage
            and current_body_pct
            >= self.minimum_body_percentage
            and current_body
            >= previous_body * self.minimum_body_ratio
        )

        if (
            previous_bearish
            and current_bullish
            and body_engulfed
            and strong_enough
        ):

            strength = self._calculate_strength(
                previous_body_pct=previous_body_pct,
                current_body_pct=current_body_pct,
                previous_body=previous_body,
                current_body=current_body,
            )

            return self._result(
                detected=True,
                pattern="Bullish Engulfing",
                direction="BULLISH",
                strength=strength,
                reason=(
                    "Bullish candle body engulfed "
                    "the previous bearish candle body."
                ),
            )

        return self._result(
            detected=False,
            pattern="Bullish Engulfing",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "Bullish Engulfing conditions "
                "not satisfied."
            ),
        )

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        previous_body_pct: float,
        current_body_pct: float,
        previous_body: float,
        current_body: float,
    ) -> float:
        """
        Calculate structural pattern quality from 0 to 100.

        This is not a prediction of future price movement.
        """

        body_quality = min(
            100.0,
            (
                previous_body_pct
                + current_body_pct
            ) / 2.0,
        )

        if previous_body > 0:
            size_ratio = current_body / previous_body
        else:
            size_ratio = 1.0

        size_score = min(
            100.0,
            size_ratio * 50.0,
        )

        strength = (
            body_quality * 0.60
            + size_score * 0.40
        )

        return round(
            max(0.0, min(100.0, strength)),
            2,
        )

    # =====================================================
    # Candle Validation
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
        pattern: str = "Bullish Engulfing",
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

def detect_bullish_engulfing(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for BullishEngulfingDetector.
    """

    detector = BullishEngulfingDetector()

    return detector.detect(candles)