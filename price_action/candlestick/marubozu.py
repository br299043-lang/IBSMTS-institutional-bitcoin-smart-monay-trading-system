"""
IBSMTS - Price Action Marubozu Detector
Version: 1.0

Detects bullish and bearish Marubozu candlestick formations.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.candle_utils import (
    body_percentage,
    lower_wick_percentage,
    upper_wick_percentage,
)


class MarubozuDetector:
    """
    Detect Bullish and Bearish Marubozu candles.

    Bullish Marubozu:
        - strong bullish body
        - very small upper wick
        - very small lower wick

    Bearish Marubozu:
        - strong bearish body
        - very small upper wick
        - very small lower wick
    """

    def __init__(
        self,
        minimum_body_percentage: float = 75.0,
        maximum_upper_wick_percentage: float = 10.0,
        maximum_lower_wick_percentage: float = 10.0,
    ) -> None:

        self.minimum_body_percentage = minimum_body_percentage
        self.maximum_upper_wick_percentage = (
            maximum_upper_wick_percentage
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

        if not candles:
            return self._result(
                detected=False,
                reason="Invalid candle input.",
            )

        candle = candles[-1]

        if not self._valid_candle(candle):
            return self._result(
                detected=False,
                reason="Invalid OHLC candle.",
            )

        return self.detect_candle(candle)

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

        # -------------------------------------------------
        # Bullish Marubozu
        # -------------------------------------------------

        if (
            self._is_bullish(candle)
            and self._is_marubozu_shape(
                body_pct,
                upper_pct,
                lower_pct,
            )
        ):

            strength = self._calculate_strength(
                body_pct,
                upper_pct,
                lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Bullish Marubozu",
                direction="BULLISH",
                strength=strength,
                reason="Strong bullish body with minimal wicks.",
            )

        # -------------------------------------------------
        # Bearish Marubozu
        # -------------------------------------------------

        if (
            self._is_bearish(candle)
            and self._is_marubozu_shape(
                body_pct,
                upper_pct,
                lower_pct,
            )
        ):

            strength = self._calculate_strength(
                body_pct,
                upper_pct,
                lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Bearish Marubozu",
                direction="BEARISH",
                strength=strength,
                reason="Strong bearish body with minimal wicks.",
            )

        # -------------------------------------------------
        # Not Marubozu
        # -------------------------------------------------

        return self._result(
            detected=False,
            pattern="Marubozu",
            direction="NEUTRAL",
            strength=0.0,
            reason="Marubozu conditions not satisfied.",
        )

    # =====================================================
    # Shape Validation
    # =====================================================

    def _is_marubozu_shape(
        self,
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        return (
            body_pct >= self.minimum_body_percentage
            and upper_pct <= self.maximum_upper_wick_percentage
            and lower_pct <= self.maximum_lower_wick_percentage
        )

    # =====================================================
    # Direction
    # =====================================================

    @staticmethod
    def _is_bullish(
        candle: Mapping[str, Any],
    ) -> bool:

        try:
            return float(candle["close"]) > float(candle["open"])
        except (KeyError, TypeError, ValueError):
            return False

    @staticmethod
    def _is_bearish(
        candle: Mapping[str, Any],
    ) -> bool:

        try:
            return float(candle["close"]) < float(candle["open"])
        except (KeyError, TypeError, ValueError):
            return False

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> float:

        body_score = min(
            100.0,
            body_pct,
        )

        upper_score = max(
            0.0,
            100.0 - (upper_pct * 5.0),
        )

        lower_score = max(
            0.0,
            100.0 - (lower_pct * 5.0),
        )

        strength = (
            body_score * 0.60
            + upper_score * 0.20
            + lower_score * 0.20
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
        pattern: str = "Marubozu",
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

def detect_marubozu(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for MarubozuDetector.
    """

    detector = MarubozuDetector()

    return detector.detect(candles)