"""
IBSMTS - Price Action Double Top Detector
Version: 1.1

Detects a Double Top chart pattern.

Pattern structure:

    Peak 1              Peak 2
       /\                  /\
      /  \                /  \
     /    \______________/    \
           Neckline

A Double Top generally contains:

1. First swing high
2. Pullback toward a neckline
3. Second swing high near the first
4. Breakdown below the neckline for confirmation

Note:
    This detector identifies chart structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class DoubleTopDetector:
    """
    Detect Double Top formations from OHLC candles.

    The detector is intentionally independent from strategy,
    SMC, risk-management, execution, and main.py logic.

    It returns a stable dictionary structure suitable for
    higher-level modules and main.py integration.
    """

    def __init__(
        self,
        peak_tolerance_percentage: float = 1.5,
        minimum_peak_distance: int = 3,
        maximum_peak_distance: int = 100,
        minimum_pullback_percentage: float = 1.0,
        confirmation_required: bool = False,
    ) -> None:

        self.peak_tolerance_percentage = float(
            peak_tolerance_percentage
        )

        self.minimum_peak_distance = int(
            minimum_peak_distance
        )

        self.maximum_peak_distance = int(
            maximum_peak_distance
        )

        self.minimum_pullback_percentage = float(
            minimum_pullback_percentage
        )

        self.confirmation_required = bool(
            confirmation_required
        )

    # =====================================================
    # Public Detection
    # =====================================================

    def detect(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        """
        Detect a Double Top from a candle sequence.

        Validation order is important:

        1. Check input/container.
        2. Check minimum candle count.
        3. Validate every OHLC candle.
        4. Detect structure.
        """

        # -------------------------------------------------
        # Basic input validation
        # -------------------------------------------------

        if candles is None:
            return self._result(
                detected=False,
                reason="At least seven valid candles are required.",
            )

        try:
            candle_count = len(candles)
        except TypeError:
            return self._result(
                detected=False,
                reason="At least seven valid candles are required.",
            )

        if candle_count < 7:
            return self._result(
                detected=False,
                reason="At least seven valid candles are required.",
            )

        # -------------------------------------------------
        # OHLC validation
        #
        # IMPORTANT:
        # Do this AFTER the length check.
        #
        # This ensures that a 7+ candle input containing
        # one malformed candle returns the correct OHLC
        # error instead of the generic input error.
        # -------------------------------------------------

        normalized: list[Mapping[str, Any]] = []

        for candle in candles:

            if not isinstance(candle, Mapping):
                return self._result(
                    detected=False,
                    reason="Invalid OHLC candle detected.",
                )

            if not self._valid_candle(candle):
                return self._result(
                    detected=False,
                    reason="Invalid OHLC candle detected.",
                )

            normalized.append(candle)

        # Keep validator compatibility with the project's
        # shared validation layer without allowing it to
        # override the more specific OHLC error above.
        if not validate_pattern_input(
            normalized,
            required_candles=7,
        ):
            return self._result(
                detected=False,
                reason="At least seven valid candles are required.",
            )

        # -------------------------------------------------
        # Find swing highs
        # -------------------------------------------------

        peaks = self._find_swing_highs(normalized)

        if len(peaks) < 2:
            return self._result(
                detected=False,
                reason="Not enough swing highs found.",
            )

        # -------------------------------------------------
        # Test candidate peak pairs
        # -------------------------------------------------

        pairs = self._candidate_peak_pairs(peaks)

        pending_confirmation_result: dict[str, Any] | None = None

        for first_peak_index, second_peak_index in reversed(
            pairs
        ):

            result = self.detect_structure(
                normalized,
                first_peak_index,
                second_peak_index,
            )

            if result["detected"]:
                return result

            # Preserve a structurally valid Double Top when
            # confirmation is required but missing.
            #
            # This is important for callers because the
            # pattern direction is still BEARISH even though
            # detected=False.
            if (
                result["pattern"] == "Double Top"
                and result["direction"] == "BEARISH"
                and result["reason"]
                == (
                    "Double Top structure found, "
                    "but neckline breakdown is not confirmed."
                )
            ):
                pending_confirmation_result = result
                break

        if pending_confirmation_result is not None:
            return pending_confirmation_result

        return self._result(
            detected=False,
            reason="No valid Double Top structure found.",
        )

    # =====================================================
    # Structure Detection
    # =====================================================

    def detect_structure(
        self,
        candles: Sequence[Mapping[str, Any]],
        first_peak_index: int,
        second_peak_index: int,
    ) -> dict[str, Any]:

        first_peak = candles[first_peak_index]
        second_peak = candles[second_peak_index]

        first_high = float(first_peak["high"])
        second_high = float(second_peak["high"])

        distance = (
            second_peak_index
            - first_peak_index
        )

        # -------------------------------------------------
        # Peak distance
        # -------------------------------------------------

        if distance < self.minimum_peak_distance:
            return self._result(
                detected=False,
                reason="Peaks are too close together.",
            )

        if distance > self.maximum_peak_distance:
            return self._result(
                detected=False,
                reason="Peaks are too far apart.",
            )

        # -------------------------------------------------
        # Peak similarity
        # -------------------------------------------------

        average_peak = (
            first_high + second_high
        ) / 2.0

        if average_peak <= 0:
            return self._result(
                detected=False,
                reason="Invalid peak values.",
            )

        peak_difference_percentage = (
            abs(first_high - second_high)
            / average_peak
            * 100.0
        )

        if (
            peak_difference_percentage
            > self.peak_tolerance_percentage
        ):
            return self._result(
                detected=False,
                reason=(
                    "The two peaks are not sufficiently similar."
                ),
            )

        # -------------------------------------------------
        # Find trough / neckline
        # -------------------------------------------------

        trough_index = self._find_lowest_point(
            candles,
            first_peak_index,
            second_peak_index,
        )

        if trough_index is None:
            return self._result(
                detected=False,
                reason="No valid trough found between peaks.",
            )

        neckline = float(
            candles[trough_index]["low"]
        )

        # -------------------------------------------------
        # Pullback
        # -------------------------------------------------

        if first_high <= 0:
            return self._result(
                detected=False,
                reason="Invalid peak value.",
            )

        pullback_percentage = (
            first_high - neckline
        ) / first_high * 100.0

        if (
            pullback_percentage
            < self.minimum_pullback_percentage
        ):
            return self._result(
                detected=False,
                reason="Pullback to neckline is too small.",
            )

        # -------------------------------------------------
        # Confirmation
        # -------------------------------------------------

        confirmation_index = self._find_confirmation(
            candles,
            second_peak_index,
            neckline,
        )

        confirmed = (
            confirmation_index is not None
        )

        # -------------------------------------------------
        # Common details
        # -------------------------------------------------

        details = {
            "first_peak_index": first_peak_index,
            "second_peak_index": second_peak_index,
            "trough_index": trough_index,
            "first_peak": first_high,
            "second_peak": second_high,
            "neckline": neckline,
            "peak_difference_percentage": round(
                peak_difference_percentage,
                4,
            ),
            "pullback_percentage": round(
                pullback_percentage,
                4,
            ),
            "confirmed": confirmed,
            "confirmation_index": confirmation_index,
        }

        # -------------------------------------------------
        # Confirmation required but missing
        # -------------------------------------------------

        if (
            self.confirmation_required
            and not confirmed
        ):

            strength = self._calculate_strength(
                peak_difference_percentage=(
                    peak_difference_percentage
                ),
                pullback_percentage=pullback_percentage,
                confirmed=False,
            )

            return self._result(
                detected=False,
                pattern="Double Top",
                direction="BEARISH",
                strength=strength,
                reason=(
                    "Double Top structure found, "
                    "but neckline breakdown is not confirmed."
                    if self.confirmation_required
                    else "Double Top structure found."         
                ),
            )

        # -------------------------------------------------
        # Final strength
        # -------------------------------------------------

        strength = self._calculate_strength(
            peak_difference_percentage=(
                peak_difference_percentage
            ),
            pullback_percentage=pullback_percentage,
            confirmed=confirmed,
        )

        return self._result(
            detected=True,
            pattern="Double Top",
            direction="BEARISH",
            strength=strength,
            reason=(
                "Two similar swing highs with an "
                "intervening trough were detected."
            ),
            details=details,
        )

    # =====================================================
    # Swing High Detection
    # =====================================================

    @staticmethod
    def _find_swing_highs(
        candles: Sequence[Mapping[str, Any]],
    ) -> list[int]:
        """
        Find local swing highs.

        Equal highs are supported so a resistance zone can
        still participate in Double Top detection.
        """

        raw_peaks: list[int] = []

        for index in range(
            1,
            len(candles) - 1,
        ):

            previous_high = float(
                candles[index - 1]["high"]
            )

            current_high = float(
                candles[index]["high"]
            )

            next_high = float(
                candles[index + 1]["high"]
            )

            if (
                current_high >= previous_high
                and current_high >= next_high
                and (
                    current_high > previous_high
                    or current_high > next_high
                )
            ):
                raw_peaks.append(index)

        # -------------------------------------------------
        # Collapse adjacent equal-high candidates.
        # -------------------------------------------------

        peaks: list[int] = []

        for index in raw_peaks:

            if not peaks:
                peaks.append(index)
                continue

            previous_index = peaks[-1]

            previous_high = float(
                candles[previous_index]["high"]
            )

            current_high = float(
                candles[index]["high"]
            )

            if (
                index == previous_index + 1
                and current_high == previous_high
            ):
                continue

            peaks.append(index)

        return peaks

    # =====================================================
    # Candidate Peak Pairs
    # =====================================================

    def _candidate_peak_pairs(
        self,
        peaks: Sequence[int],
    ) -> list[tuple[int, int]]:

        pairs: list[tuple[int, int]] = []

        for i in range(len(peaks)):

            for j in range(i + 1, len(peaks)):

                first = peaks[i]
                second = peaks[j]

                distance = second - first

                if (
                    self.minimum_peak_distance
                    <= distance
                    <= self.maximum_peak_distance
                ):
                    pairs.append(
                        (first, second)
                    )

        return pairs

    # =====================================================
    # Trough / Neckline
    # =====================================================

    @staticmethod
    def _find_lowest_point(
        candles: Sequence[Mapping[str, Any]],
        first_peak_index: int,
        second_peak_index: int,
    ) -> int | None:

        if (
            second_peak_index
            <= first_peak_index + 1
        ):
            return None

        lowest_index = (
            first_peak_index + 1
        )

        lowest_value = float(
            candles[lowest_index]["low"]
        )

        for index in range(
            first_peak_index + 1,
            second_peak_index,
        ):

            low = float(
                candles[index]["low"]
            )

            if low < lowest_value:
                lowest_value = low
                lowest_index = index

        return lowest_index

    # =====================================================
    # Neckline Confirmation
    # =====================================================

    @staticmethod
    def _find_confirmation(
        candles: Sequence[Mapping[str, Any]],
        second_peak_index: int,
        neckline: float,
    ) -> int | None:

        for index in range(
            second_peak_index + 1,
            len(candles),
        ):

            close = float(
                candles[index]["close"]
            )

            if close < neckline:
                return index

        return None

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        peak_difference_percentage: float,
        pullback_percentage: float,
        confirmed: bool,
    ) -> float:
        """
        Calculate structural quality from 0 to 100.

        This is NOT a probability of future price movement.
        """

        # Smaller difference = stronger similarity.
        peak_similarity_score = max(
            0.0,
            100.0
            - (
                peak_difference_percentage
                * 50.0
            ),
        )

        # Larger pullback = clearer separation.
        pullback_score = min(
            100.0,
            pullback_percentage * 20.0,
        )

        confirmation_score = (
            100.0
            if confirmed
            else 50.0
        )

        strength = (
            peak_similarity_score * 0.40
            + pullback_score * 0.30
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
            open_price = float(
                candle["open"]
            )

            high = float(
                candle["high"]
            )

            low = float(
                candle["low"]
            )

            close = float(
                candle["close"]
            )

        except (
            KeyError,
            TypeError,
            ValueError,
        ):
            return False

        # Reject NaN / infinity values.
        values = (
            open_price,
            high,
            low,
            close,
        )

        for value in values:
            if not __import__("math").isfinite(value):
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
        pattern: str = "Double Top",
        direction: str = "NEUTRAL",
        strength: float = 0.0,
        reason: str = "",
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Stable result contract.

        main.py and higher-level strategy modules can safely
        consume these keys without depending on internal
        detector implementation.
        """

        return {
            "pattern": pattern,
            "detected": bool(detected),
            "direction": direction,
            "strength": round(
                float(strength),
                2,
            ),
            "reason": reason,
            "details": details or {},
        }


# =========================================================
# Convenience Function
# =========================================================

def detect_double_top(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for DoubleTopDetector.

    Safe for use by main.py and higher-level modules.
    """

    detector = DoubleTopDetector()

    return detector.detect(candles)