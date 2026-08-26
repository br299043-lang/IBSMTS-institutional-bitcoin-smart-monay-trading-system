"""
IBSMTS - Price Action Double Bottom Detector
Version: 1.0

Detects a Double Bottom chart pattern.

Pattern structure:

        Neckline
    ----------------
       /        \
      /          \
   Low 1        Low 2
      \          /
       \________/

A Double Bottom generally contains:

    1. First swing low
    2. Rally toward a neckline
    3. Second swing low near the first
    4. Breakout above the neckline for confirmation

Note:
    This detector identifies chart structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class DoubleBottomDetector:
    """
    Detect Double Bottom formations from OHLC candles.

    Uses:

        - local swing lows
        - low similarity
        - intervening peak
        - neckline
        - optional breakout confirmation
    """

    def __init__(
        self,
        trough_tolerance_percentage: float = 1.5,
        minimum_trough_distance: int = 3,
        maximum_trough_distance: int = 100,
        minimum_rally_percentage: float = 1.0,
        confirmation_required: bool = False,
    ) -> None:

        self.trough_tolerance_percentage = (
            trough_tolerance_percentage
        )

        self.minimum_trough_distance = (
            minimum_trough_distance
        )

        self.maximum_trough_distance = (
            maximum_trough_distance
        )

        self.minimum_rally_percentage = (
            minimum_rally_percentage
        )

        self.confirmation_required = (
            confirmation_required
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
            required_candles=7,
        ):
            return self._result(
                detected=False,
                reason="At least seven valid candles are required.",
            )

        normalized = []

        for candle in candles:

            if not self._valid_candle(candle):
                return self._result(
                    detected=False,
                    reason="Invalid OHLC candle detected.",
                )

            normalized.append(candle)

        troughs = self._find_swing_lows(
            normalized
        )

        if len(troughs) < 2:
            return self._result(
                detected=False,
                reason="Not enough swing lows found.",
            )

        for first_index, second_index in reversed(
            self._candidate_trough_pairs(troughs)
        ):

            result = self.detect_structure(
                normalized,
                first_index,
                second_index,
            )

            if result["detected"]:
                return result

        return self._result(
            detected=False,
            pattern="Double Bottom",
            direction="NEUTRAL",
            strength=0.0,
            reason="No valid Double Bottom structure found.",
        )

    # =====================================================
    # Structure Detection
    # =====================================================

    def detect_structure(
        self,
        candles: Sequence[Mapping[str, Any]],
        first_trough_index: int,
        second_trough_index: int,
    ) -> dict[str, Any]:

        first_trough = candles[first_trough_index]
        second_trough = candles[second_trough_index]

        first_low = float(
            first_trough["low"]
        )

        second_low = float(
            second_trough["low"]
        )

        distance = (
            second_trough_index
            - first_trough_index
        )

        # -------------------------------------------------
        # Trough Distance
        # -------------------------------------------------

        if distance < self.minimum_trough_distance:
            return self._result(
                detected=False,
                reason="Troughs are too close together.",
            )

        if distance > self.maximum_trough_distance:
            return self._result(
                detected=False,
                reason="Troughs are too far apart.",
            )

        # -------------------------------------------------
        # Trough Similarity
        # -------------------------------------------------

        average_trough = (
            first_low + second_low
        ) / 2.0

        if average_trough <= 0:
            return self._result(
                detected=False,
                reason="Invalid trough values.",
            )

        trough_difference_percentage = (
            abs(first_low - second_low)
            / average_trough
            * 100.0
        )

        troughs_similar = (
            trough_difference_percentage
            <= self.trough_tolerance_percentage
        )

        if not troughs_similar:
            return self._result(
                detected=False,
                reason=(
                    "The two troughs are not "
                    "sufficiently similar."
                ),
            )

        # -------------------------------------------------
        # Find Peak / Neckline
        # -------------------------------------------------

        peak_index = self._find_highest_point(
            candles,
            first_trough_index,
            second_trough_index,
        )

        if peak_index is None:
            return self._result(
                detected=False,
                reason="No valid peak found between troughs.",
            )

        neckline = float(
            candles[peak_index]["high"]
        )

        # -------------------------------------------------
        # Rally
        # -------------------------------------------------

        rally_percentage = (
            neckline - first_low
        ) / first_low * 100.0

        sufficient_rally = (
            rally_percentage
            >= self.minimum_rally_percentage
        )

        if not sufficient_rally:
            return self._result(
                detected=False,
                reason="Rally toward neckline is too small.",
            )

        # -------------------------------------------------
        # Confirmation
        # -------------------------------------------------

        confirmation_index = (
            self._find_confirmation(
                candles,
                second_trough_index,
                neckline,
            )
        )

        confirmed = (
            confirmation_index is not None
        )

        if (
            self.confirmation_required
            and not confirmed
        ):
            return self._result(
                detected=False,
                pattern="Double Bottom",
                direction="BULLISH",
                strength=0.0,
                reason=(
                    "Double Bottom structure found, "
                    "but neckline breakout is not confirmed."
                ),
            )

        # -------------------------------------------------
        # Strength
        # -------------------------------------------------

        strength = self._calculate_strength(
            trough_difference_percentage=(
                trough_difference_percentage
            ),
            rally_percentage=rally_percentage,
            confirmed=confirmed,
        )

        return self._result(
            detected=True,
            pattern="Double Bottom",
            direction="BULLISH",
            strength=strength,
            reason=(
                "Two similar swing lows with an "
                "intervening peak were detected."
            ),
            details={
                "first_trough_index": first_trough_index,
                "second_trough_index": second_trough_index,
                "peak_index": peak_index,
                "first_trough": first_low,
                "second_trough": second_low,
                "neckline": neckline,
                "trough_difference_percentage": round(
                    trough_difference_percentage,
                    4,
                ),
                "rally_percentage": round(
                    rally_percentage,
                    4,
                ),
                "confirmed": confirmed,
                "confirmation_index": confirmation_index,
            },
        )

    # =====================================================
    # Swing Low Detection
    # =====================================================

    @staticmethod
    def _find_swing_lows(
        candles: Sequence[Mapping[str, Any]],
    ) -> list[int]:

        troughs: list[int] = []

        for index in range(
            1,
            len(candles) - 1,
        ):

            previous_low = float(
                candles[index - 1]["low"]
            )

            current_low = float(
                candles[index]["low"]
            )

            next_low = float(
                candles[index + 1]["low"]
            )

            if (
                current_low < previous_low
                and current_low < next_low
            ):
                troughs.append(index)

        return troughs

    # =====================================================
    # Candidate Trough Pairs
    # =====================================================

    def _candidate_trough_pairs(
        self,
        troughs: Sequence[int],
    ) -> list[tuple[int, int]]:

        pairs: list[tuple[int, int]] = []

        for i in range(len(troughs)):

            for j in range(i + 1, len(troughs)):

                first = troughs[i]
                second = troughs[j]

                distance = second - first

                if (
                    self.minimum_trough_distance
                    <= distance
                    <= self.maximum_trough_distance
                ):
                    pairs.append(
                        (first, second)
                    )

        return pairs

    # =====================================================
    # Peak / Neckline
    # =====================================================

    @staticmethod
    def _find_highest_point(
        candles: Sequence[Mapping[str, Any]],
        first_trough_index: int,
        second_trough_index: int,
    ) -> int | None:

        if (
            second_trough_index
            <= first_trough_index + 1
        ):
            return None

        highest_index = (
            first_trough_index + 1
        )

        highest_value = float(
            candles[highest_index]["high"]
        )

        for index in range(
            first_trough_index + 1,
            second_trough_index,
        ):

            high = float(
                candles[index]["high"]
            )

            if high > highest_value:
                highest_value = high
                highest_index = index

        return highest_index

    # =====================================================
    # Neckline Confirmation
    # =====================================================

    @staticmethod
    def _find_confirmation(
        candles: Sequence[Mapping[str, Any]],
        second_trough_index: int,
        neckline: float,
    ) -> int | None:

        for index in range(
            second_trough_index + 1,
            len(candles),
        ):

            close = float(
                candles[index]["close"]
            )

            if close > neckline:
                return index

        return None

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        trough_difference_percentage: float,
        rally_percentage: float,
        confirmed: bool,
    ) -> float:

        # Smaller difference = stronger similarity.
        trough_similarity_score = max(
            0.0,
            100.0
            - (
                trough_difference_percentage
                * 50.0
            ),
        )

        # Larger rally = clearer separation.
        rally_score = min(
            100.0,
            rally_percentage * 20.0,
        )

        confirmation_score = (
            100.0
            if confirmed
            else 50.0
        )

        strength = (
            trough_similarity_score * 0.40
            + rally_score * 0.30
            + confirmation_score * 0.30
        )

        return round(
            max(
                0.0,
                min(100.0, strength),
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

        except (
            KeyError,
            TypeError,
            ValueError,
        ):
            return False

        if high <= low:
            return False

        if high < max(
            open_price,
            close,
        ):
            return False

        if low > min(
            open_price,
            close,
        ):
            return False

        return True

    # =====================================================
    # Standard Result
    # =====================================================

    @staticmethod
    def _result(
        detected: bool,
        pattern: str = "Double Bottom",
        direction: str = "NEUTRAL",
        strength: float = 0.0,
        reason: str = "",
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        return {
            "pattern": pattern,
            "detected": detected,
            "direction": direction,
            "strength": round(strength, 2),
            "reason": reason,
            "details": details or {},
        }


# =========================================================
# Convenience Function
# =========================================================

def detect_double_bottom(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for DoubleBottomDetector.
    """

    detector = DoubleBottomDetector()

    return detector.detect(candles)