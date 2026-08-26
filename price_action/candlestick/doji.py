"""
IBSMTS - Price Action Doji Detector
Version: 2.0

Advanced Doji candlestick detector.

Supported formations:
    - Standard Doji
    - Dragonfly Doji
    - Gravestone Doji
    - Long-Legged Doji

Important:
    Doji detection describes candle structure only.
    It is NOT a trade signal and does not guarantee
    a reversal or profitable market movement.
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


class DojiDetector:
    """
    Advanced Doji detector.

    Detection priority:

        1. Dragonfly Doji
        2. Gravestone Doji
        3. Long-Legged Doji
        4. Standard Doji

    The detector focuses only on candle geometry.
    Market context such as trend, support/resistance,
    liquidity, volume, session and SMC confirmation
    should be handled by higher-level strategy modules.
    """

    def __init__(
        self,
        max_body_percentage: float = 10.0,
        dominant_wick_percentage: float = 60.0,
        small_wick_percentage: float = 20.0,
        long_wick_percentage: float = 30.0,
        standard_wick_balance_tolerance: float = 20.0,
    ) -> None:

        self.max_body_percentage = max_body_percentage
        self.dominant_wick_percentage = dominant_wick_percentage
        self.small_wick_percentage = small_wick_percentage
        self.long_wick_percentage = long_wick_percentage
        self.standard_wick_balance_tolerance = (
            standard_wick_balance_tolerance
        )

        self._validate_configuration()

    # =====================================================
    # Configuration Validation
    # =====================================================

    def _validate_configuration(self) -> None:
        """Validate detector configuration."""

        values = {
            "max_body_percentage": self.max_body_percentage,
            "dominant_wick_percentage": (
                self.dominant_wick_percentage
            ),
            "small_wick_percentage": self.small_wick_percentage,
            "long_wick_percentage": self.long_wick_percentage,
            "standard_wick_balance_tolerance": (
                self.standard_wick_balance_tolerance
            ),
        }

        for name, value in values.items():

            if not 0.0 <= value <= 100.0:
                raise ValueError(
                    f"{name} must be between 0 and 100."
                )

        if (
            self.small_wick_percentage
            >= self.dominant_wick_percentage
        ):
            raise ValueError(
                "small_wick_percentage must be smaller "
                "than dominant_wick_percentage."
            )

        if self.long_wick_percentage <= 0.0:
            raise ValueError(
                "long_wick_percentage must be greater than 0."
            )

    # =====================================================
    # Public Detection
    # =====================================================

    def detect(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        """
        Detect the latest candle in a sequence.
        """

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
        """
        Analyze a single OHLC candle.
        """

        if not self._valid_candle(candle):
            return self._result(
                detected=False,
                reason="Invalid OHLC candle.",
            )

        body_pct = body_percentage(candle)
        upper_pct = upper_wick_percentage(candle)
        lower_pct = lower_wick_percentage(candle)

        # -------------------------------------------------
        # Doji Body Filter
        # -------------------------------------------------

        if body_pct > self.max_body_percentage:
            return self._result(
                detected=False,
                pattern="Doji",
                direction="NEUTRAL",
                strength=0.0,
                reason="Candle body is too large for a Doji.",
            )

        # -------------------------------------------------
        # Dragonfly Doji
        # -------------------------------------------------

        if self._is_dragonfly(
            upper_pct=upper_pct,
            lower_pct=lower_pct,
        ):

            strength = self._calculate_specialized_strength(
                body_pct=body_pct,
                dominant_wick_pct=lower_pct,
                opposite_wick_pct=upper_pct,
            )

            return self._result(
                detected=True,
                pattern="Dragonfly Doji",
                direction="BULLISH",
                strength=strength,
                reason=(
                    "Very small body with dominant "
                    "lower wick."
                ),
            )

        # -------------------------------------------------
        # Gravestone Doji
        # -------------------------------------------------

        if self._is_gravestone(
            upper_pct=upper_pct,
            lower_pct=lower_pct,
        ):

            strength = self._calculate_specialized_strength(
                body_pct=body_pct,
                dominant_wick_pct=upper_pct,
                opposite_wick_pct=lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Gravestone Doji",
                direction="BEARISH",
                strength=strength,
                reason=(
                    "Very small body with dominant "
                    "upper wick."
                ),
            )

        # -------------------------------------------------
        # Long-Legged Doji
        # -------------------------------------------------

        if self._is_long_legged(
            upper_pct=upper_pct,
            lower_pct=lower_pct,
        ):

            strength = self._calculate_long_legged_strength(
                body_pct=body_pct,
                upper_pct=upper_pct,
                lower_pct=lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Long-Legged Doji",
                direction="NEUTRAL",
                strength=strength,
                reason=(
                    "Very small body with substantial "
                    "upper and lower wicks."
                ),
            )

        # -------------------------------------------------
        # Standard Doji
        # -------------------------------------------------

        if self._is_standard_doji(
            upper_pct=upper_pct,
            lower_pct=lower_pct,
        ):

            strength = self._calculate_standard_strength(
                body_pct=body_pct,
                upper_pct=upper_pct,
                lower_pct=lower_pct,
            )

            return self._result(
                detected=True,
                pattern="Standard Doji",
                direction="NEUTRAL",
                strength=strength,
                reason=(
                    "Very small body with relatively "
                    "balanced wicks."
                ),
            )

        # -------------------------------------------------
        # Generic Doji Fallback
        # -------------------------------------------------

        strength = self._calculate_standard_strength(
            body_pct=body_pct,
            upper_pct=upper_pct,
            lower_pct=lower_pct,
        )

        return self._result(
            detected=True,
            pattern="Standard Doji",
            direction="NEUTRAL",
            strength=strength,
            reason="Very small candle body.",
        )

    # =====================================================
    # Dragonfly Rule
    # =====================================================

    def _is_dragonfly(
        self,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        return (
            lower_pct >= self.dominant_wick_percentage
            and upper_pct <= self.small_wick_percentage
        )

    # =====================================================
    # Gravestone Rule
    # =====================================================

    def _is_gravestone(
        self,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        return (
            upper_pct >= self.dominant_wick_percentage
            and lower_pct <= self.small_wick_percentage
        )

    # =====================================================
    # Long-Legged Rule
    # =====================================================

    def _is_long_legged(
        self,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        if (
            upper_pct < self.long_wick_percentage
            or lower_pct < self.long_wick_percentage
        ):
            return False

        wick_difference = abs(
            upper_pct - lower_pct
        )

        return (
            wick_difference
            <= self.standard_wick_balance_tolerance
        )

    # =====================================================
    # Standard Doji Rule
    # =====================================================

    def _is_standard_doji(
        self,
        upper_pct: float,
        lower_pct: float,
    ) -> bool:

        wick_difference = abs(
            upper_pct - lower_pct
        )

        return (
            wick_difference
            <= self.standard_wick_balance_tolerance
        )

    # =====================================================
    # Standard Strength
    # =====================================================

    @staticmethod
    def _calculate_standard_strength(
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> float:

        body_score = max(
            0.0,
            100.0 - (body_pct * 5.0),
        )

        wick_difference = abs(
            upper_pct - lower_pct
        )

        balance_score = max(
            0.0,
            100.0 - wick_difference,
        )

        strength = (
            body_score * 0.70
            + balance_score * 0.30
        )

        return round(
            max(0.0, min(100.0, strength)),
            2,
        )

    # =====================================================
    # Specialized Strength
    # =====================================================

    @staticmethod
    def _calculate_specialized_strength(
        body_pct: float,
        dominant_wick_pct: float,
        opposite_wick_pct: float,
    ) -> float:

        body_score = max(
            0.0,
            100.0 - (body_pct * 5.0),
        )

        dominant_score = min(
            100.0,
            dominant_wick_pct,
        )

        opposite_score = max(
            0.0,
            100.0 - (opposite_wick_pct * 2.0),
        )

        strength = (
            body_score * 0.40
            + dominant_score * 0.40
            + opposite_score * 0.20
        )

        return round(
            max(0.0, min(100.0, strength)),
            2,
        )

    # =====================================================
    # Long-Legged Strength
    # =====================================================

    @staticmethod
    def _calculate_long_legged_strength(
        body_pct: float,
        upper_pct: float,
        lower_pct: float,
    ) -> float:

        body_score = max(
            0.0,
            100.0 - (body_pct * 5.0),
        )

        average_wick = (
            upper_pct + lower_pct
        ) / 2.0

        balance_difference = abs(
            upper_pct - lower_pct
        )

        balance_score = max(
            0.0,
            100.0 - balance_difference,
        )

        wick_score = min(
            100.0,
            average_wick * 1.5,
        )

        strength = (
            body_score * 0.40
            + wick_score * 0.40
            + balance_score * 0.20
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

        values = (
            high,
            low,
            open_price,
            close,
        )

        for value in values:
            if not isinstance(value, (int, float)):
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
        pattern: str = "Doji",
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

def detect_doji(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for DojiDetector.
    """

    detector = DojiDetector()

    return detector.detect(candles=candles)