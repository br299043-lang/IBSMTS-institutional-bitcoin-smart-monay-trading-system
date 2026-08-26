"""
IBSMTS - Price Action Pin Bar Detector
Version: 1.0

Detects bullish and bearish pin-bar formations.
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


class PinBarDetector:
    """
    Detect bullish and bearish Pin Bars.

    A Pin Bar generally has:
        - a relatively small body
        - one dominant wick
        - the opposite wick relatively small

    The detector returns a structured result rather than
    simply True/False so the Strategy layer can use it later.
    """

    def __init__(
        self,
        max_body_percentage: float = 35.0,
        minimum_wick_percentage: float = 50.0,
        maximum_opposite_wick_percentage: float = 25.0,
        minimum_strength: float = 0.0,
    ) -> None:

        self.max_body_percentage = max_body_percentage
        self.minimum_wick_percentage = minimum_wick_percentage
        self.maximum_opposite_wick_percentage = (
            maximum_opposite_wick_percentage
        )
        self.minimum_strength = minimum_strength

    # =====================================================
    # Public Detection
    # =====================================================

    def detect(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        """
        Detect Pin Bar from the latest candle.
        """

        if not validate_pattern_input(
            candles,
            required_candles=1,
        ):
            return self._result(
                detected=False,
                reason="Invalid candle input.",
            )

        candle = candles[-1]

        return self.detect_candle(candle)

    # =====================================================
    # Single Candle Detection
    # =====================================================

    def detect_candle(
        self,
        candle: Mapping[str, Any],
    ) -> dict[str, Any]:
        """
        Analyze a single candle.
        """

        if not self._valid_candle(candle):
            return self._result(
                detected=False,
                reason="Invalid OHLC candle.",
            )

        body_pct = body_percentage(candle)
        upper_pct = upper_wick_percentage(candle)
        lower_pct = lower_wick_percentage(candle)

        bullish = self._is_bullish_pin(
            body_pct,
            lower_pct,
            upper_pct,
        )

        bearish = self._is_bearish_pin(
            body_pct,
            upper_pct,
            lower_pct,
        )

        if bullish:

            strength = self._calculate_strength(
                body_pct=body_pct,
                dominant_wick_pct=lower_pct,
                opposite_wick_pct=upper_pct,
            )

            return self._result(
                detected=True,
                pattern="Bullish Pin Bar",
                direction="BULLISH",
                strength=strength,
                reason="Dominant lower wick detected.",
            )

        if bearish:

            strength = self._calculate_strength(
                body_pct=body_pct,
                dominant_wick_pct=upper_pct,
                opposite_wick_pct=lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Bearish Pin Bar",
                direction="BEARISH",
                strength=strength,
                reason="Dominant upper wick detected.",
            )

        return self._result(
            detected=False,
            pattern="Pin Bar",
            direction="NEUTRAL",
            strength=0.0,
            reason="Pin Bar conditions not satisfied.",
        )

    # =====================================================
    # Bullish Pin Bar
    # =====================================================

    def _is_bullish_pin(
        self,
        body_pct: float,
        lower_pct: float,
        upper_pct: float,
    ) -> bool:

        return (
            body_pct <= self.max_body_percentage
            and lower_pct >= self.minimum_wick_percentage
            and upper_pct <= self.maximum_opposite_wick_percentage
        )

    # =====================================================
    # Bearish Pin Bar
    # =====================================================

    def _is_bearish_pin(
        self,
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        return (
            body_pct <= self.max_body_percentage
            and upper_pct >= self.minimum_wick_percentage
            and lower_pct <= self.maximum_opposite_wick_percentage
        )

    # =====================================================
    # Strength Calculation
    # =====================================================

    def _calculate_strength(
        self,
        body_pct: float,
        dominant_wick_pct: float,
        opposite_wick_pct: float,
    ) -> float:
        """
        Calculate a normalized pattern strength from 0 to 100.

        This is a pattern-quality score, NOT a probability
        that the next market move will be profitable.
        """

        wick_score = min(
            dominant_wick_pct,
            100.0,
        )

        body_score = max(
            0.0,
            100.0 - body_pct,
        )

        opposite_wick_score = max(
            0.0,
            100.0 - opposite_wick_pct * 2.0,
        )

        strength = (
            wick_score * 0.50
            + body_score * 0.30
            + opposite_wick_score * 0.20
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
        pattern: str = "Pin Bar",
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

def detect_pin_bar(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for PinBarDetector.
    """

    detector = PinBarDetector()

    return detector.detect(candles)