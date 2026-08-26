"""
IBSMTS - Price Action Pennant Pattern Detector
Version: 1.1

Detects:
- Bullish Pennant
- Bearish Pennant

A pennant generally contains:

1. Strong directional pole
2. Short consolidation
3. Converging upper/lower boundaries
4. Optional breakout in the pole direction

This module identifies chart structure only.
It does not execute trades or make trading decisions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class PennantDetector:
    """
    Detect bullish and bearish pennant formations.
    """

    def __init__(
        self,
        minimum_candles: int = 12,
        minimum_pole_move_percentage: float = 2.0,
        minimum_pennant_candles: int = 3,
        maximum_pennant_candles: int = 25,
        minimum_convergence_percentage: float = 5.0,
        maximum_retracement_percentage: float = 60.0,
        confirmation_required: bool = False,
    ) -> None:

        self.minimum_candles = minimum_candles
        self.minimum_pole_move_percentage = (
            minimum_pole_move_percentage
        )
        self.minimum_pennant_candles = (
            minimum_pennant_candles
        )
        self.maximum_pennant_candles = (
            maximum_pennant_candles
        )
        self.minimum_convergence_percentage = (
            minimum_convergence_percentage
        )
        self.maximum_retracement_percentage = (
            maximum_retracement_percentage
        )
        self.confirmation_required = confirmation_required

    # =====================================================
    # Public Detection
    # =====================================================

    def detect(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:

        # Only perform basic input/length validation here.
        # Individual OHLC candles must be validated below so
        # an invalid candle gets the expected error message.
        if candles is None:
            return self._result(
                detected=False,
                reason=(
                    f"At least {self.minimum_candles} "
                    "valid candles are required."
                ),
            )

        try:
            candle_count = len(candles)
        except TypeError:
            return self._result(
                detected=False,
                reason=(
                    f"At least {self.minimum_candles} "
                    "valid candles are required."
                ),
            )

        if candle_count < self.minimum_candles:
            return self._result(
                detected=False,
                reason=(
                    f"At least {self.minimum_candles} "
                    "valid candles are required."
                ),
            )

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

        result = self._detect_recent_pennant(normalized)

        if result["detected"]:
            return result

        # If confirmation is required, _detect_recent_pennant()
        # can return the structurally valid but unconfirmed
        # result directly.
        if (
            result.get("pattern")
            in {
                "Bullish Pennant",
                "Bearish Pennant",
            }
            and result.get("direction")
            in {
                "BULLISH",
                "BEARISH",
            }
            and (
                "breakout is not confirmed"
                in result.get("reason", "").lower()
            )
        ):
            return result

        return self._result(
            detected=False,
            reason="No valid pennant structure found.",
        )

    # =====================================================
    # Recent Pennant Detection
    # =====================================================

    def _detect_recent_pennant(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:

        total = len(candles)

        if total < self.minimum_candles:
            return self._result(
                detected=False,
                reason=(
                    f"At least {self.minimum_candles} "
                    "valid candles are required."
                ),
            )

        # The last candle can be a breakout candle.
        #
        # Therefore pennant_end must NOT automatically be
        # total - 1.
        #
        # We examine possible pennant endpoints and allow
        # candles after the endpoint to act as breakout candles.
        latest_pennant_end = total - 1

        # Prefer a recent structure first.
        for pennant_end in range(
            latest_pennant_end,
            self.minimum_pennant_candles - 1,
            -1,
        ):

            # A pennant can be confirmed by candles AFTER
            # the pennant end.
            #
            # If confirmation is required, there must be
            # at least one candle after the structure.
            if (
                self.confirmation_required
                and pennant_end >= total - 1
            ):
                continue

            maximum_length = min(
                self.maximum_pennant_candles,
                pennant_end - 2,
            )

            if maximum_length < self.minimum_pennant_candles:
                continue

            for pennant_length in range(
                self.minimum_pennant_candles,
                maximum_length + 1,
            ):

                pennant_start = (
                    pennant_end - pennant_length + 1
                )

                if pennant_start < 2:
                    continue

                pole_start = self._find_pole_start(
                    candles,
                    pennant_start,
                )

                if pole_start is None:
                    continue

                result = self.detect_structure(
                    candles,
                    pole_start,
                    pennant_start,
                    pennant_end,
                )

                if result["detected"]:
                    return result

                # Preserve a valid structural candidate
                # when confirmation is missing.
                if (
                    self.confirmation_required
                    and result.get("pattern")
                    in {
                        "Bullish Pennant",
                        "Bearish Pennant",
                    }
                    and result.get("direction")
                    in {
                        "BULLISH",
                        "BEARISH",
                    }
                ):
                    return result

        return self._result(
            detected=False,
            reason="No recent pennant detected.",
        )

    # =====================================================
    # Structure Detection
    # =====================================================

    def detect_structure(
        self,
        candles: Sequence[Mapping[str, Any]],
        pole_start: int,
        pennant_start: int,
        pennant_end: int,
    ) -> dict[str, Any]:

        if not (
            0 <= pole_start
            < pennant_start
            <= pennant_end
            < len(candles)
        ):
            return self._result(
                detected=False,
                reason="Invalid pennant indexes.",
            )

        pennant_length = (
            pennant_end - pennant_start + 1
        )

        if pennant_length < self.minimum_pennant_candles:
            return self._result(
                detected=False,
                reason="Pennant is too short.",
            )

        if pennant_length > self.maximum_pennant_candles:
            return self._result(
                detected=False,
                reason="Pennant is too long.",
            )

        # -------------------------------------------------
        # Pole
        # -------------------------------------------------

        pole_open = float(
            candles[pole_start]["open"]
        )

        pole_close = float(
            candles[pennant_start - 1]["close"]
        )

        if pole_open <= 0:
            return self._result(
                detected=False,
                reason="Invalid pole price.",
            )

        pole_change_percentage = (
            (
                pole_close - pole_open
            )
            / pole_open
            * 100.0
        )

        if (
            abs(pole_change_percentage)
            < self.minimum_pole_move_percentage
        ):
            return self._result(
                detected=False,
                reason="Pole movement is too small.",
            )

        pole_direction = (
            "BULLISH"
            if pole_change_percentage > 0
            else "BEARISH"
        )

        pattern = (
            "Bullish Pennant"
            if pole_direction == "BULLISH"
            else "Bearish Pennant"
        )

        # -------------------------------------------------
        # Pennant Swing Points
        # -------------------------------------------------

        swing_highs = self._find_swing_highs(
            candles,
            pennant_start,
            pennant_end,
        )

        swing_lows = self._find_swing_lows(
            candles,
            pennant_start,
            pennant_end,
        )

        if len(swing_highs) < 2:
            return self._result(
                detected=False,
                pattern=pattern,
                direction=pole_direction,
                reason="Not enough pennant swing highs.",
            )

        if len(swing_lows) < 2:
            return self._result(
                detected=False,
                pattern=pattern,
                direction=pole_direction,
                reason="Not enough pennant swing lows.",
            )

        selected_highs = swing_highs[-2:]
        selected_lows = swing_lows[-2:]

        # -------------------------------------------------
        # Trendline Slopes
        # -------------------------------------------------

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
                pattern=pattern,
                direction=pole_direction,
                reason="Unable to calculate pennant slopes.",
            )

        # -------------------------------------------------
        # Convergence
        # -------------------------------------------------

        first_upper = float(
            candles[selected_highs[0]]["high"]
        )

        last_upper = float(
            candles[selected_highs[-1]]["high"]
        )

        first_lower = float(
            candles[selected_lows[0]]["low"]
        )

        last_lower = float(
            candles[selected_lows[-1]]["low"]
        )

        initial_range = (
            first_upper - first_lower
        )

        final_range = (
            last_upper - last_lower
        )

        if initial_range <= 0:
            return self._result(
                detected=False,
                pattern=pattern,
                direction=pole_direction,
                reason="Invalid initial pennant range.",
            )

        if final_range <= 0:
            return self._result(
                detected=False,
                pattern=pattern,
                direction=pole_direction,
                reason="Invalid final pennant range.",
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
                pattern=pattern,
                direction=pole_direction,
                reason=(
                    "Pennant boundaries have not "
                    "converged enough."
                ),
            )

        if not self._is_converging(
            upper_slope,
            lower_slope,
        ):
            return self._result(
                detected=False,
                pattern=pattern,
                direction=pole_direction,
                reason=(
                    "Pennant trendlines are not converging."
                ),
            )

        # -------------------------------------------------
        # Retracement
        # -------------------------------------------------

        pole_high = max(
            float(candles[i]["high"])
            for i in range(
                pole_start,
                pennant_start,
            )
        )

        pole_low = min(
            float(candles[i]["low"])
            for i in range(
                pole_start,
                pennant_start,
            )
        )

        pole_range = pole_high - pole_low

        if pole_range <= 0:
            return self._result(
                detected=False,
                pattern=pattern,
                direction=pole_direction,
                reason="Invalid pole range.",
            )

        pennant_start_close = float(
            candles[pennant_start]["close"]
        )

        pennant_end_close = float(
            candles[pennant_end]["close"]
        )

        if pole_direction == "BULLISH":
            retracement = max(
                0.0,
                pennant_start_close
                - pennant_end_close,
            )
        else:
            retracement = max(
                0.0,
                pennant_end_close
                - pennant_start_close,
            )

        retracement_percentage = (
            retracement
            / pole_range
            * 100.0
        )

        if (
            retracement_percentage
            > self.maximum_retracement_percentage
        ):
            return self._result(
                detected=False,
                pattern=pattern,
                direction=pole_direction,
                reason="Pennant retracement is too deep.",
            )

        # -------------------------------------------------
        # Breakout
        # -------------------------------------------------

        breakout = self._find_breakout(
            candles,
            pennant_end,
            last_upper,
            last_lower,
            pole_direction,
        )

        confirmed = breakout is not None

        # -------------------------------------------------
        # Confirmation Required
        # -------------------------------------------------

        if (
            self.confirmation_required
            and not confirmed
        ):
            return self._result(
                detected=False,
                pattern=pattern,
                direction=pole_direction,
                reason=(
                    "Pennant structure found, "
                    "but breakout is not confirmed."
                ),
                details={
                    "pole_start": pole_start,
                    "pole_end": pennant_start - 1,
                    "pennant_start": pennant_start,
                    "pennant_end": pennant_end,
                    "pole_direction": pole_direction,
                    "pole_change_percentage": round(
                        pole_change_percentage,
                        4,
                    ),
                    "pole_range": round(
                        pole_range,
                        6,
                    ),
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
                    "retracement_percentage": round(
                        retracement_percentage,
                        4,
                    ),
                    "high_indices": list(
                        selected_highs
                    ),
                    "low_indices": list(
                        selected_lows
                    ),
                    "confirmed": False,
                    "breakout": None,
                },
            )

        # -------------------------------------------------
        # Strength
        # -------------------------------------------------

        strength = self._calculate_strength(
            pole_change_percentage=abs(
                pole_change_percentage
            ),
            convergence_percentage=(
                convergence_percentage
            ),
            retracement_percentage=(
                retracement_percentage
            ),
            confirmed=confirmed,
        )

        return self._result(
            detected=True,
            pattern=pattern,
            direction=pole_direction,
            strength=strength,
            reason=(
                f"{pattern} structure detected "
                "with directional pole and "
                "converging consolidation."
            ),
            details={
                "pole_start": pole_start,
                "pole_end": pennant_start - 1,
                "pennant_start": pennant_start,
                "pennant_end": pennant_end,
                "pole_direction": pole_direction,
                "pole_change_percentage": round(
                    pole_change_percentage,
                    4,
                ),
                "pole_range": round(
                    pole_range,
                    6,
                ),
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
                "retracement_percentage": round(
                    retracement_percentage,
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
    # Pole Start
    # =====================================================

    def _find_pole_start(
        self,
        candles: Sequence[Mapping[str, Any]],
        pennant_start: int,
    ) -> int | None:

        if pennant_start < 2:
            return None

        search_start = max(
            0,
            pennant_start - 20,
        )

        pennant_price = float(
            candles[pennant_start - 1]["close"]
        )

        best_index: int | None = None
        best_move = 0.0

        for index in range(
            search_start,
            pennant_start - 1,
        ):

            open_price = float(
                candles[index]["open"]
            )

            if open_price <= 0:
                continue

            move = (
                (
                    pennant_price - open_price
                )
                / open_price
                * 100.0
            )

            if abs(move) > abs(best_move):
                best_move = move
                best_index = index

        if best_index is None:
            return None

        if (
            abs(best_move)
            < self.minimum_pole_move_percentage
        ):
            return None

        return best_index

    # =====================================================
    # Swing Highs
    # =====================================================

    @staticmethod
    def _find_swing_highs(
        candles: Sequence[Mapping[str, Any]],
        start: int,
        end: int,
    ) -> list[int]:

        highs: list[int] = []

        start_index = max(
            1,
            start,
        )

        end_index = min(
            len(candles) - 2,
            end,
        )

        for index in range(
            start_index,
            end_index + 1,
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
    # Swing Lows
    # =====================================================

    @staticmethod
    def _find_swing_lows(
        candles: Sequence[Mapping[str, Any]],
        start: int,
        end: int,
    ) -> list[int]:

        lows: list[int] = []

        start_index = max(
            1,
            start,
        )

        end_index = min(
            len(candles) - 2,
            end,
        )

        for index in range(
            start_index,
            end_index + 1,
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

        # Upper boundary falling,
        # lower boundary rising.
        if (
            upper_slope < 0
            and lower_slope > 0
        ):
            return True

        # Both rising, lower catches upper.
        if (
            upper_slope > 0
            and lower_slope > 0
            and lower_slope > upper_slope
        ):
            return True

        # Both falling, upper catches lower.
        if (
            upper_slope < 0
            and lower_slope < 0
            and upper_slope < lower_slope
        ):
            return True

        return False

    # =====================================================
    # Breakout
    # =====================================================

    @staticmethod
    def _find_breakout(
        candles: Sequence[Mapping[str, Any]],
        pennant_end: int,
        resistance: float,
        support: float,
        pole_direction: str,
    ) -> dict[str, Any] | None:

        for index in range(
            pennant_end + 1,
            len(candles),
        ):

            close = float(
                candles[index]["close"]
            )

            if pole_direction == "BULLISH":

                if close > resistance:
                    return {
                        "index": index,
                        "direction": "BULLISH",
                        "level": resistance,
                    }

            else:

                if close < support:
                    return {
                        "index": index,
                        "direction": "BEARISH",
                        "level": support,
                    }

        return None

    # =====================================================
    # Strength
    # =====================================================

    @staticmethod
    def _calculate_strength(
        pole_change_percentage: float,
        convergence_percentage: float,
        retracement_percentage: float,
        confirmed: bool,
    ) -> float:

        pole_score = min(
            100.0,
            pole_change_percentage * 20.0,
        )

        convergence_score = min(
            100.0,
            max(
                0.0,
                convergence_percentage * 5.0,
            ),
        )

        retracement_score = max(
            0.0,
            100.0
            - retracement_percentage * 1.5,
        )

        confirmation_score = (
            100.0
            if confirmed
            else 50.0
        )

        strength = (
            pole_score * 0.30
            + convergence_score * 0.30
            + retracement_score * 0.20
            + confirmation_score * 0.20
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
        pattern: str = "Pennant",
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

def detect_pennant(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for PennantDetector.
    """

    detector = PennantDetector()

    return detector.detect(candles)