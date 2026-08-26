"""
IBSMTS - Price Action Wedge Pattern Detector
Version: 1.0

Detects:
    - Rising Wedge
    - Falling Wedge

A wedge is identified by two converging trendlines:

    Rising Wedge:
        upper slope > 0
        lower slope > 0
        upper line rises slower than lower line

    Falling Wedge:
        upper slope < 0
        lower slope < 0
        upper line falls slower than lower line

Optional breakout confirmation is supported.

Note:
    This module identifies chart structure only.
    It does not execute trades or make trading decisions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class WedgeDetector:
    """
    Detect rising and falling wedge formations.
    """

    def __init__(
        self,
        minimum_candles: int = 10,
        minimum_swing_points: int = 2,
        slope_tolerance: float = 0.0001,
        minimum_convergence_percentage: float = 5.0,
        minimum_slope_difference: float = 0.0001,
        confirmation_required: bool = False,
    ) -> None:

        self.minimum_candles = minimum_candles
        self.minimum_swing_points = minimum_swing_points
        self.slope_tolerance = slope_tolerance
        self.minimum_convergence_percentage = (
            minimum_convergence_percentage
        )
        self.minimum_slope_difference = (
            minimum_slope_difference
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

        swing_highs = self._find_swing_highs(
            normalized
        )

        swing_lows = self._find_swing_lows(
            normalized
        )

        if len(swing_highs) < self.minimum_swing_points:
            return self._result(
                detected=False,
                reason="Not enough swing highs found.",
            )

        if len(swing_lows) < self.minimum_swing_points:
            return self._result(
                detected=False,
                reason="Not enough swing lows found.",
            )

        return self._detect_structure(
            normalized,
            swing_highs,
            swing_lows,
        )

    # =====================================================
    # Structure Detection
    # =====================================================

    def _detect_structure(
        self,
        candles: Sequence[Mapping[str, Any]],
        swing_highs: Sequence[int],
        swing_lows: Sequence[int],
    ) -> dict[str, Any]:

        selected_highs = swing_highs[
            -self.minimum_swing_points:
        ]

        selected_lows = swing_lows[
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
                reason="Unable to calculate wedge trendlines.",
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
        # Range Calculation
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
                reason="Initial wedge range is invalid.",
            )

        if final_range <= 0:
            return self._result(
                detected=False,
                reason="Final wedge range is invalid.",
            )

        convergence_percentage = (
            (
                initial_range - final_range
            )
            / initial_range
            * 100.0
        )

        if (
            convergence_percentage
            < self.minimum_convergence_percentage
        ):
            return self._result(
                detected=False,
                reason=(
                    "Trendlines have not converged "
                    "enough to form a wedge."
                ),
            )

        # -------------------------------------------------
        # Classification
        # -------------------------------------------------

        pattern = self._classify_wedge(
            upper_slope,
            lower_slope,
        )

        if pattern is None:
            return self._result(
                detected=False,
                reason=(
                    "Trendline slopes do not form "
                    "a recognized wedge."
                ),
            )

        # -------------------------------------------------
        # Confirm Convergence
        # -------------------------------------------------

        if not self._is_converging(
            upper_slope,
            lower_slope,
        ):
            return self._result(
                detected=False,
                reason=(
                    "Upper and lower trendlines "
                    "are not converging."
                ),
            )

        # -------------------------------------------------
        # Breakout
        # -------------------------------------------------

        breakout = self._find_breakout(
            candles,
            selected_highs,
            selected_lows,
            pattern,
        )

        confirmed = breakout is not None

        if (
            self.confirmation_required
            and not confirmed
        ):
            return self._result(
                detected=False,
                pattern=pattern,
                direction="NEUTRAL",
                strength=0.0,
                reason=(
                    "Wedge structure found, "
                    "but breakout is not confirmed."
                ),
            )

        # -------------------------------------------------
        # Strength
        # -------------------------------------------------

        strength = self._calculate_strength(
            convergence_percentage=(
                convergence_percentage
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
                "convergence_percentage": round(
                    convergence_percentage,
                    4,
                ),
                "high_indices": list(
                    selected_highs
                ),
                "low_indices": list(
                    selected_lows
                ),
                "confirmed": confirmed,
                "breakout": breakout,
            },
        )

    # =====================================================
    # Wedge Classification
    # =====================================================

    def _classify_wedge(
        self,
        upper_slope: float,
        lower_slope: float,
    ) -> str | None:

        # Rising Wedge:
        #
        # Both boundaries rise,
        # but lower boundary rises faster.

        if (
            upper_slope > self.slope_tolerance
            and lower_slope > self.slope_tolerance
            and (
                lower_slope - upper_slope
            )
            >= self.minimum_slope_difference
        ):
            return "Rising Wedge"

        # Falling Wedge:
        #
        # Both boundaries fall,
        # but upper boundary falls faster.
        #
        # Example:
        # upper = -0.50
        # lower = -0.20

        if (
            upper_slope < -self.slope_tolerance
            and lower_slope < -self.slope_tolerance
            and (
                upper_slope - lower_slope
            )
            <= -self.minimum_slope_difference
        ):
            return "Falling Wedge"

        return None

    # =====================================================
    # Convergence
    # =====================================================

    @staticmethod
    def _is_converging(
        upper_slope: float,
        lower_slope: float,
    ) -> bool:

        # Rising wedge:
        # lower boundary catches upper boundary.

        if (
            upper_slope > 0
            and lower_slope > 0
            and lower_slope > upper_slope
        ):
            return True

        # Falling wedge:
        # upper boundary catches lower boundary.

        if (
            upper_slope < 0
            and lower_slope < 0
            and upper_slope < lower_slope
        ):
            return True

        return False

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
    # Breakout Detection
    # =====================================================

    @staticmethod
    def _find_breakout(
        candles: Sequence[Mapping[str, Any]],
        swing_highs: Sequence[int],
        swing_lows: Sequence[int],
        pattern: str,
    ) -> dict[str, Any] | None:

        if not swing_highs or not swing_lows:
            return None

        last_high_index = swing_highs[-1]
        last_low_index = swing_lows[-1]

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

            # Rising wedges usually break downward.

            if pattern == "Rising Wedge":

                if close < support:
                    return {
                        "index": index,
                        "direction": "BEARISH",
                        "level": support,
                    }

            # Falling wedges usually break upward.

            elif pattern == "Falling Wedge":

                if close > resistance:
                    return {
                        "index": index,
                        "direction": "BULLISH",
                        "level": resistance,
                    }

        return None

    # =====================================================
    # Pattern Direction
    # =====================================================

    @staticmethod
    def _direction_for_pattern(
        pattern: str,
    ) -> str:

        if pattern == "Rising Wedge":
            return "BEARISH"

        if pattern == "Falling Wedge":
            return "BULLISH"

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
        convergence_percentage: float,
        upper_slope: float,
        lower_slope: float,
        confirmed: bool,
    ) -> float:

        convergence_score = min(
            100.0,
            max(
                0.0,
                convergence_percentage * 5.0,
            ),
        )

        slope_score = 50.0

        # Rising wedge.
        if (
            upper_slope > 0
            and lower_slope > upper_slope
        ):
            slope_score = 100.0

        # Falling wedge.
        elif (
            upper_slope < 0
            and lower_slope > upper_slope
        ):
            slope_score = 100.0

        confirmation_score = (
            100.0
            if confirmed
            else 50.0
        )

        strength = (
            convergence_score * 0.40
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
        pattern: str = "Wedge",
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

def detect_wedge(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for WedgeDetector.
    """

    detector = WedgeDetector()

    return detector.detect(candles)