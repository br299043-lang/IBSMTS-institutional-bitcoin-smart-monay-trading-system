"""
IBSMTS - Price Action Spinning Top Detector
Version: 1.0

Detects Spinning Top candlestick formations.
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


class SpinningTopDetector:
    """
    Detect a Spinning Top.

    Structural characteristics:
        - relatively small body
        - meaningful upper wick
        - meaningful lower wick
        - both sides show price rejection/indecision

    The result describes candle structure only.
    """

    def __init__(
        self,
        max_body_percentage: float = 35.0,
        minimum_wick_percentage: float = 20.0,
        maximum_body_percentage: float = 50.0,
    ) -> None:

        self.max_body_percentage = max_body_percentage
        self.minimum_wick_percentage = minimum_wick_percentage
        self.maximum_body_percentage = maximum_body_percentage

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

        if self._is_spinning_top(
            body_pct=body_pct,
            upper_pct=upper_pct,
            lower_pct=lower_pct,
        ):

            strength = self._calculate_strength(
                body_pct=body_pct,
                upper_pct=upper_pct,
                lower_pct=lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Spinning Top",
                direction="NEUTRAL",
                strength=strength,
                reason=(
                    "Small body with meaningful "
                    "upper and lower wicks."
                ),
            )

        return self._result(
            detected=False,
            pattern="Spinning Top",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "Spinning Top conditions "
                "not satisfied."
            ),
        )

    # =====================================================
    # Pattern Rules
    # =====================================================

    def _is_spinning_top(
        self,
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        return (
            body_pct <= self.max_body_percentage
            and body_pct <= self.maximum_body_percentage
            and upper_pct >= self.minimum_wick_percentage
            and lower_pct >= self.minimum_wick_percentage
        )

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> float:
        """
        Calculate structural quality from 0 to 100.

        This is not a probability of future price movement.
        """

        body_score = max(
            0.0,
            100.0 - (body_pct * 2.0),
        )

        upper_score = min(
            100.0,
            upper_pct * 2.0,
        )

        lower_score = min(
            100.0,
            lower_pct * 2.0,
        )

        wick_balance = 100.0 - abs(
            upper_pct - lower_pct
        )

        wick_balance = max(
            0.0,
            min(100.0, wick_balance),
        )

        strength = (
            body_score * 0.40
            + ((upper_score + lower_score) / 2.0) * 0.35
            + wick_balance * 0.25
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
        pattern: str = "Spinning Top",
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

def detect_spinning_top(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for SpinningTopDetector.
    """

    detector = SpinningTopDetector()

    return detector.detect(candles)