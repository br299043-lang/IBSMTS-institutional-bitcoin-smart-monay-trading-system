"""
IBSMTS - Price Action Rising Three Methods Detector
Version: 1.0

Detects Rising Three Methods five-candle continuation formations.

Note:
    This detector identifies candlestick structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class RisingThreeDetector:
    """
    Detect a Rising Three Methods pattern.

    Structure:

        Candle 1 -> strong bullish candle
        Candles 2-4 -> smaller bearish/neutral candles
                        contained within Candle 1
        Candle 5 -> strong bullish continuation candle

    The pattern is treated as a bullish continuation structure.
    """

    def __init__(
        self,
        minimum_first_body_percentage: float = 30.0,
        maximum_middle_body_percentage: float = 35.0,
        minimum_final_body_percentage: float = 30.0,
        minimum_final_recovery_percentage: float = 50.0,
    ) -> None:

        self.minimum_first_body_percentage = (
            minimum_first_body_percentage
        )

        self.maximum_middle_body_percentage = (
            maximum_middle_body_percentage
        )

        self.minimum_final_body_percentage = (
            minimum_final_body_percentage
        )

        self.minimum_final_recovery_percentage = (
            minimum_final_recovery_percentage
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
            required_candles=5,
        ):
            return self._result(
                detected=False,
                reason="At least five valid candles are required.",
            )

        return self.detect_candles(
            candles[-5],
            candles[-4],
            candles[-3],
            candles[-2],
            candles[-1],
        )

    # =====================================================
    # Five-Candle Detection
    # =====================================================

    def detect_candles(
        self,
        first: Mapping[str, Any],
        second: Mapping[str, Any],
        third: Mapping[str, Any],
        fourth: Mapping[str, Any],
        fifth: Mapping[str, Any],
    ) -> dict[str, Any]:

        candles = (
            first,
            second,
            third,
            fourth,
            fifth,
        )

        for index, candle in enumerate(candles, start=1):

            if not self._valid_candle(candle):
                return self._result(
                    detected=False,
                    reason=f"Candle {index} is invalid.",
                )

        # -------------------------------------------------
        # First Candle
        # -------------------------------------------------

        first_open = float(first["open"])
        first_close = float(first["close"])
        first_high = float(first["high"])
        first_low = float(first["low"])

        first_range = first_high - first_low
        first_body = abs(
            first_close - first_open
        )

        first_body_pct = (
            first_body
            / first_range
            * 100.0
        )

        first_bullish = (
            first_close > first_open
        )

        # -------------------------------------------------
        # Middle Candles
        # -------------------------------------------------

        middle_candles = (
            second,
            third,
            fourth,
        )

        middle_body_percentages = []

        middle_direction_valid = True
        middle_contained = True

        for candle in middle_candles:

            open_price = float(candle["open"])
            close = float(candle["close"])
            high = float(candle["high"])
            low = float(candle["low"])

            candle_range = high - low
            candle_body = abs(
                close - open_price
            )

            body_pct = (
                candle_body
                / candle_range
                * 100.0
            )

            middle_body_percentages.append(
                body_pct
            )

            # Middle candles should generally be bearish
            # or neutral in a classical Rising Three.
            if close > open_price:
                middle_direction_valid = False

            # Their ranges should remain inside the first
            # candle's range.
            if (
                high > first_high
                or low < first_low
            ):
                middle_contained = False

        middle_bodies_small = all(
            body_pct
            <= self.maximum_middle_body_percentage
            for body_pct
            in middle_body_percentages
        )

        # -------------------------------------------------
        # Fifth Candle
        # -------------------------------------------------

        fifth_open = float(fifth["open"])
        fifth_close = float(fifth["close"])
        fifth_high = float(fifth["high"])
        fifth_low = float(fifth["low"])

        fifth_range = fifth_high - fifth_low

        fifth_body = abs(
            fifth_close - fifth_open
        )

        fifth_body_pct = (
            fifth_body
            / fifth_range
            * 100.0
        )

        fifth_bullish = (
            fifth_close > fifth_open
        )

        # Fifth candle should close above the first
        # candle's close to confirm continuation.
        final_breakout = (
            fifth_close > first_close
        )

        # -------------------------------------------------
        # Recovery
        # -------------------------------------------------

        if first_body > 0:

            recovery_percentage = (
                fifth_close - first_close
            ) / first_body * 100.0

        else:

            recovery_percentage = 0.0

        recovery_valid = (
            recovery_percentage
            >= self.minimum_final_recovery_percentage
        )

        # -------------------------------------------------
        # Final Conditions
        # -------------------------------------------------

        structure_valid = (
            first_bullish
            and (
                first_body_pct
                >= self.minimum_first_body_percentage
            )
            and middle_direction_valid
            and middle_contained
            and middle_bodies_small
            and fifth_bullish
            and (
                fifth_body_pct
                >= self.minimum_final_body_percentage
            )
            and final_breakout
            and recovery_valid
        )

        if structure_valid:

            strength = self._calculate_strength(
                first_body_pct=first_body_pct,
                middle_body_percentages=(
                    middle_body_percentages
                ),
                fifth_body_pct=fifth_body_pct,
                recovery_percentage=(
                    recovery_percentage
                ),
            )

            return self._result(
                detected=True,
                pattern="Rising Three Methods",
                direction="BULLISH",
                strength=strength,
                reason=(
                    "Strong bullish candle followed by "
                    "contained consolidation and bullish "
                    "continuation."
                ),
            )

        return self._result(
            detected=False,
            pattern="Rising Three Methods",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "Rising Three Methods conditions "
                "not satisfied."
            ),
        )

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        first_body_pct: float,
        middle_body_percentages: Sequence[float],
        fifth_body_pct: float,
        recovery_percentage: float,
    ) -> float:

        first_score = min(
            100.0,
            first_body_pct,
        )

        middle_average = (
            sum(middle_body_percentages)
            / len(middle_body_percentages)
        )

        consolidation_score = max(
            0.0,
            100.0 - (
                middle_average * 2.0
            ),
        )

        final_score = min(
            100.0,
            fifth_body_pct,
        )

        recovery_score = min(
            100.0,
            max(0.0, recovery_percentage),
        )

        strength = (
            first_score * 0.25
            + consolidation_score * 0.20
            + final_score * 0.25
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
        pattern: str = "Rising Three Methods",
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

def detect_rising_three(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for RisingThreeDetector.
    """

    detector = RisingThreeDetector()

    return detector.detect(candles)