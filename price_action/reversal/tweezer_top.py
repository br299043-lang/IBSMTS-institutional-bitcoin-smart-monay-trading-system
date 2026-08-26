"""
IBSMTS - Price Action Tweezer Top Detector
Version: 1.0

Detects Tweezer Top two-candle formations.

Note:
    This detector identifies candle structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class TweezerTopDetector:
    """
    Detect a Tweezer Top formation.

    Basic structure:

        Candle 1 -> bullish
        Candle 2 -> bearish

    Both candles should have approximately the same high,
    indicating rejection around a similar price level.
    """

    def __init__(
        self,
        max_high_difference_percentage: float = 0.10,
        minimum_body_percentage: float = 20.0,
        minimum_second_body_percentage: float = 20.0,
    ) -> None:

        self.max_high_difference_percentage = (
            max_high_difference_percentage
        )

        self.minimum_body_percentage = (
            minimum_body_percentage
        )

        self.minimum_second_body_percentage = (
            minimum_second_body_percentage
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

        return self.detect_candles(
            candles[-2],
            candles[-1],
        )

    # =====================================================
    # Two-Candle Detection
    # =====================================================

    def detect_candles(
        self,
        first: Mapping[str, Any],
        second: Mapping[str, Any],
    ) -> dict[str, Any]:

        if not self._valid_candle(first):
            return self._result(
                detected=False,
                reason="First candle is invalid.",
            )

        if not self._valid_candle(second):
            return self._result(
                detected=False,
                reason="Second candle is invalid.",
            )

        first_open = float(first["open"])
        first_close = float(first["close"])
        first_high = float(first["high"])

        second_open = float(second["open"])
        second_close = float(second["close"])
        second_high = float(second["high"])

        first_range = (
            first_high - float(first["low"])
        )

        second_range = (
            second_high - float(second["low"])
        )

        first_body = abs(
            first_close - first_open
        )

        second_body = abs(
            second_close - second_open
        )

        first_body_pct = (
            first_body / first_range * 100.0
        )

        second_body_pct = (
            second_body / second_range * 100.0
        )

        # -------------------------------------------------
        # Candle Direction
        # -------------------------------------------------

        first_bullish = (
            first_close > first_open
        )

        second_bearish = (
            second_close < second_open
        )

        # -------------------------------------------------
        # High Similarity
        # -------------------------------------------------

        average_high = (
            first_high + second_high
        ) / 2.0

        if average_high == 0:
            return self._result(
                detected=False,
                reason="Invalid average high.",
            )

        high_difference_pct = (
            abs(first_high - second_high)
            / average_high
            * 100.0
        )

        similar_highs = (
            high_difference_pct
            <= self.max_high_difference_percentage
        )

        # -------------------------------------------------
        # Body Validation
        # -------------------------------------------------

        strong_bodies = (
            first_body_pct
            >= self.minimum_body_percentage
            and second_body_pct
            >= self.minimum_second_body_percentage
        )

        # -------------------------------------------------
        # Final Pattern
        # -------------------------------------------------

        if (
            first_bullish
            and second_bearish
            and similar_highs
            and strong_bodies
        ):

            strength = self._calculate_strength(
                first_body_pct=first_body_pct,
                second_body_pct=second_body_pct,
                high_difference_pct=high_difference_pct,
            )

            return self._result(
                detected=True,
                pattern="Tweezer Top",
                direction="BEARISH",
                strength=strength,
                reason=(
                    "Bullish-to-bearish two-candle structure "
                    "with closely aligned highs."
                ),
            )

        return self._result(
            detected=False,
            pattern="Tweezer Top",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "Tweezer Top conditions "
                "not satisfied."
            ),
        )

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        first_body_pct: float,
        second_body_pct: float,
        high_difference_pct: float,
    ) -> float:

        body_score = min(
            100.0,
            (
                first_body_pct
                + second_body_pct
            ) / 2.0,
        )

        alignment_score = max(
            0.0,
            100.0 - (
                high_difference_pct * 100.0
            ),
        )

        strength = (
            body_score * 0.55
            + alignment_score * 0.45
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
        pattern: str = "Tweezer Top",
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

def detect_tweezer_top(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for TweezerTopDetector.
    """

    detector = TweezerTopDetector()

    return detector.detect(candles)