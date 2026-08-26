"""
IBSMTS - Price Action Triangle Pattern Detector
Version: 1.0

Detects:
    - Ascending Triangle
    - Descending Triangle
    - Symmetrical Triangle

The detector uses swing highs/lows to identify:
    1. Upper resistance trendline
    2. Lower support trendline
    3. Converging price structure
    4. Range compression
    5. Optional breakout confirmation

Note:
    This detector identifies chart structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class TriangleDetector:
    """
    Detect triangle chart patterns from OHLC candles.

    Supported types:

        ASCENDING
        DESCENDING
        SYMMETRICAL
    """

    def __init__(
        self,
        minimum_candles: int = 10,
        minimum_swing_points: int = 2,
        slope_tolerance: float = 0.0001,
        minimum_compression_percentage: float = 5.0,
        confirmation_required: bool = False,
    ) -> None:

        self.minimum_candles = minimum_candles
        self.minimum_swing_points = minimum_swing_points
        self.slope_tolerance = slope_tolerance
        self.minimum_compression_percentage = (
            minimum_compression_percentage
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
            required_candles=self.minimum_candles,
        ):
            return self._result(
                detected=False,
                reason=(
                    f"At least {self.minimum_candles} "
                    "valid candles are required."
                ),
            )

        normalized: list[Mapping[str, Any]] = []

        for candle in candles:

            if not self._valid_candle(candle):
                return self._result(
                    detected=False,
                    reason="Invalid OHLC candle detected.",
                )

            normalized.append(candle)

        highs = self._find_swing_highs(
            normalized
        )

        lows = self._find_swing_lows(
            normalized
        )

        if (
            len(highs)
            < self.minimum_swing_points
        ):
            return self._result(
                detected=False,
                reason="Not enough swing highs found.",
            )

        if (
            len(lows)
            < self.minimum_swing_points
        ):
            return self._result(
                detected=False,
                reason="Not enough swing lows found.",
            )

        return self._detect_structure(
            normalized,
            highs,
            lows,
        )

    # =====================================================
    # Structure Detection
    # =====================================================

    def _detect_structure(
        self,
        candles: Sequence[Mapping[str, Any]],
        highs: Sequence[int],
        lows: Sequence[int],
    ) -> dict[str, Any]:

        # Use the latest meaningful swing points.
        selected_highs = highs[
            -self.minimum_swing_points:
        ]

        selected_lows = lows[
            -self.minimum_swing_points:
        ]

        upper_slope = self._calculate_slope(
            candles,
            selected_highs,
            "high",
        )

        lower_slope = self._calculate_slope(
            candles,
            selected_lows,
            "low",
        )

        if (
            upper_slope is None
            or lower_slope is None
        ):
            return self._result(
                detected=False,
                reason="Unable to calculate triangle trendlines.",
            )

        first_high_index = selected_highs[0]
        last_high_index = selected_highs[-1]

        first_low_index = selected_lows[0]
        last_low_index = selected_lows[-1]

        first_upper = float(
            candles[first_high_index]["high"]
        )

        last_upper = float(
            candles[last_high_index]["high"]
        )

        first_lower = float(
            candles[first_low_index]["low"]
        )

        last_lower = float(
            candles[last_low_index]["low"]
        )

        # -------------------------------------------------
        # Initial and Final Range
        # -------------------------------------------------

        initial_range = (
            first_upper - first_lower
        )

        final_range = (
            last_upper - last_lower
        )

        if initial_range <= 0:
            return self._result(
                detected=False,
                reason="Initial triangle range is invalid.",
            )

        if final_range <= 0:
            return self._result(
                detected=False,
                reason="Final triangle range is invalid.",
            )

        compression_percentage = (
            (
                initial_range - final_range
            )
            / initial_range
            * 100.0
        )

        compressed = (
            compression_percentage
            >= self.minimum_compression_percentage
        )

        if not compressed:
            return self._result(
                detected=False,
                reason=(
                    "Price range has not compressed "
                    "enough to form a triangle."
                ),
            )

        # -------------------------------------------------
        # Determine Triangle Type
        # -------------------------------------------------

        pattern = self._classify_triangle(
            upper_slope,
            lower_slope,
        )

        if pattern is None:
            return self._result(
                detected=False,
                reason=(
                    "Trendline slopes do not form "
                    "a recognized triangle."
                ),
            )

        # -------------------------------------------------
        # Convergence
        # -------------------------------------------------

        converging = self._is_converging(
            upper_slope,
            lower_slope,
        )

        if not converging:
            return self._result(
                detected=False,
                reason=(
                    "Upper and lower trendlines "
                    "are not converging."
                ),
            )

        # -------------------------------------------------
        # Breakout Confirmation
        # -------------------------------------------------

        confirmation = self._find_breakout(
            candles,
            selected_highs,
            selected_lows,
            pattern,
        )

        confirmed = (
            confirmation is not None
        )

        if (
            self.confirmation_required
            and not confirmed
        ):
            return self._result(
                detected=False,
                pattern=pattern,
                direction=self._direction_for_pattern(
                    pattern
                ),
                reason=(
                    "Triangle structure found, "
                    "but breakout is not confirmed."
                ),
            )

        # -------------------------------------------------
        # Strength
        # -------------------------------------------------

        strength = self._calculate_strength(
            compression_percentage=(
                compression_percentage
            ),
            upper_slope=upper_slope,
            lower_slope=lower_slope,
            confirmed=confirmed,
        )

        return self._result(
            detected=True,
            pattern=pattern,
            direction=self._direction_for_pattern(
                pattern
            ),
            strength=strength,
            reason=(
                f"{pattern} structure detected "
                "using converging trendlines."
            ),
            details={
                "upper_slope": round(
                    upper_slope,
                    8,
                ),
                "lower_slope": round(
                    lower_slope,
                    8,
                ),
                "initial_range": round(
                    initial_range,
                    6,
                ),
                "final_range": round(
                    final_range,
                    6,
                ),
                "compression_percentage": round(
                    compression_percentage,
                    4,
                ),
                "high_indices": list(
                    selected_highs
                ),
                "low_indices": list(
                    selected_lows
                ),
                "confirmed": confirmed,
                "confirmation": confirmation,
            },
        )

    # =====================================================
    # Triangle Classification
    # =====================================================

    def _classify_triangle(
        self,
        upper_slope: float,
        lower_slope: float,
    ) -> str | None:

        upper_flat = (
            abs(upper_slope)
            <= self.slope_tolerance
        )

        lower_flat = (
            abs(lower_slope)
            <= self.slope_tolerance
        )

        # -------------------------------------------------
        # Ascending Triangle
        # -------------------------------------------------

        if (
            upper_flat
            and lower_slope > self.slope_tolerance
        ):
            return "Ascending Triangle"

        # -------------------------------------------------
        # Descending Triangle
        # -------------------------------------------------

        if (
            lower_flat
            and upper_slope < -self.slope_tolerance
        ):
            return "Descending Triangle"

        # -------------------------------------------------
        # Symmetrical Triangle
        # -------------------------------------------------

        if (
            upper_slope < -self.slope_tolerance
            and lower_slope > self.slope_tolerance
        ):
            return "Symmetrical Triangle"

        return None

    # =====================================================
    # Trendline Slope
    # =====================================================

    @staticmethod
    def _calculate_slope(
        candles: Sequence[Mapping[str, Any]],
        indices: Sequence[int],
        field: str,
    ) -> float | None:

        if len(indices) < 2:
            return None

        first_index = indices[0]
        last_index = indices[-1]

        if first_index == last_index:
            return None

        first_value = float(
            candles[first_index][field]
        )

        last_value = float(
            candles[last_index][field]
        )

        return (
            last_value - first_value
        ) / (
            last_index - first_index
        )

    # =====================================================
    # Convergence
    # =====================================================

    @staticmethod
    def _is_converging(
        upper_slope: float,
        lower_slope: float,
    ) -> bool:

        # Upper line moving down and lower line moving up.
        if (
            upper_slope < 0
            and lower_slope > 0
        ):
            return True

        # Flat upper + rising lower.
        if (
            abs(upper_slope) < 0.0001
            and lower_slope > 0
        ):
            return True

        # Falling upper + flat lower.
        if (
            upper_slope < 0
            and abs(lower_slope) < 0.0001
        ):
            return True

        return False

    # =====================================================
    # Breakout Detection
    # =====================================================

    @staticmethod
    def _find_breakout(
        candles: Sequence[Mapping[str, Any]],
        highs: Sequence[int],
        lows: Sequence[int],
        pattern: str,
    ) -> dict[str, Any] | None:

        if not highs or not lows:
            return None

        last_high_index = highs[-1]
        last_low_index = lows[-1]

        resistance = float(
            candles[last_high_index]["high"]
        )

        support = float(
            candles[last_low_index]["low"]
        )

        start_index = max(
            last_high_index,
            last_low_index,
        ) + 1

        for index in range(
            start_index,
            len(candles),
        ):

            close = float(
                candles[index]["close"]
            )

            if pattern == "Ascending Triangle":

                if close > resistance:
                    return {
                        "index": index,
                        "direction": "BULLISH",
                        "level": resistance,
                    }

            elif pattern == "Descending Triangle":

                if close < support:
                    return {
                        "index": index,
                        "direction": "BEARISH",
                        "level": support,
                    }

            elif pattern == "Symmetrical Triangle":

                if close > resistance:
                    return {
                        "index": index,
                        "direction": "BULLISH",
                        "level": resistance,
                    }

                if close < support:
                    return {
                        "index": index,
                        "direction": "BEARISH",
                        "level": support,
                    }

        return None

    # =====================================================
    # Pattern Direction
    # =====================================================

    @staticmethod
    def _direction_for_pattern(
        pattern: str,
    ) -> str:

        if pattern == "Ascending Triangle":
            return "BULLISH"

        if pattern == "Descending Triangle":
            return "BEARISH"

        return "NEUTRAL"

    # =====================================================
    # Swing High Detection
    # =====================================================

    @staticmethod
    def _find_swing_highs(
        candles: Sequence[Mapping[str, Any]],
    ) -> list[int]:

        highs: list[int] = []

        for index in range(
            1,
            len(candles) - 1,
        ):

            previous = float(
                candles[index - 1]["high"]
            )

            current = float(
                candles[index]["high"]
            )

            following = float(
                candles[index + 1]["high"]
            )

            if (
                current > previous
                and current > following
            ):
                highs.append(index)

        return highs

    # =====================================================
    # Swing Low Detection
    # =====================================================

    @staticmethod
    def _find_swing_lows(
        candles: Sequence[Mapping[str, Any]],
    ) -> list[int]:

        lows: list[int] = []

        for index in range(
            1,
            len(candles) - 1,
        ):

            previous = float(
                candles[index - 1]["low"]
            )

            current = float(
                candles[index]["low"]
            )

            following = float(
                candles[index + 1]["low"]
            )

            if (
                current < previous
                and current < following
            ):
                lows.append(index)

        return lows

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        compression_percentage: float,
        upper_slope: float,
        lower_slope: float,
        confirmed: bool,
    ) -> float:

        compression_score = min(
            100.0,
            max(
                0.0,
                compression_percentage * 5.0,
            ),
        )

        slope_score = 50.0

        if (
            upper_slope < 0
            and lower_slope > 0
        ):
            slope_score = 100.0

        elif (
            abs(upper_slope) < 0.0001
            or abs(lower_slope) < 0.0001
        ):
            slope_score = 85.0

        confirmation_score = (
            100.0
            if confirmed
            else 50.0
        )

        strength = (
            compression_score * 0.40
            + slope_score * 0.30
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
        pattern: str = "Triangle",
        direction: str = "NEUTRAL",
        strength: float = 0.0,
        reason: str = "",
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        return {
            "pattern": pattern,
            "detected": detected,
            "direction": direction,
            "strength": round(
                strength,
                2,
            ),
            "reason": reason,
            "details": details or {},
        }


# =========================================================
# Convenience Function
# =========================================================

def detect_triangle(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for TriangleDetector.
    """

    detector = TriangleDetector()

    return detector.detect(candles)