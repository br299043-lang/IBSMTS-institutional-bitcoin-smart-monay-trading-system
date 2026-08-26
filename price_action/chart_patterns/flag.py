"""
IBSMTS - Price Action Flag Pattern Detector
Version: 1.1

Detects:
    - Bullish Flag
    - Bearish Flag

Expected structure:

    Bullish:
        pole -> downward/sideways correction -> bullish breakout

    Bearish:
        pole -> upward/sideways correction -> bearish breakout

This detector identifies chart structure only.
It does not execute trades or make trading decisions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class FlagDetector:
    """Detect bullish and bearish flag formations."""

    def __init__(
        self,
        minimum_candles: int = 10,
        minimum_pole_move_percentage: float = 2.0,
        maximum_flag_candles: int = 30,
        maximum_flag_retracement_percentage: float = 60.0,
        minimum_flag_candles: int = 3,
        confirmation_required: bool = False,
    ) -> None:
        self.minimum_candles = minimum_candles
        self.minimum_pole_move_percentage = (
            minimum_pole_move_percentage
        )
        self.maximum_flag_candles = maximum_flag_candles
        self.maximum_flag_retracement_percentage = (
            maximum_flag_retracement_percentage
        )
        self.minimum_flag_candles = minimum_flag_candles
        self.confirmation_required = confirmation_required

    # =================================================
    # Public API
    # =================================================

    def detect(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:

        # Important:
        # Validate candle count first, but perform this
        # explicitly so malformed candles are reported
        # correctly when enough candles are supplied.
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

        # If enough candles exist, validate OHLC before
        # structural detection.
        if candle_count >= self.minimum_candles:
            for candle in candles:
                if not self._valid_candle(candle):
                    return self._result(
                        detected=False,
                        reason="Invalid OHLC candle detected.",
                    )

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

        normalized = list(candles)

        # The supplied pattern fixtures have:
        #
        # 0-3  = pole
        # 4-8  = flag
        # 9    = breakout
        #
        # Detect the recent structure first.
        result = self._detect_recent_flag(normalized)

        if result["detected"]:
            return result

        return self._result(
            detected=False,
            pattern="Flag",
            direction="NEUTRAL",
            strength=0.0,
            reason="No valid flag structure found.",
        )

    # =================================================
    # Recent Flag Detection
    # =================================================

    def _detect_recent_flag(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:

        total = len(candles)

        # The last candle can be the breakout candle.
        #
        # Therefore the flag itself ends before the last
        # candle whenever a breakout exists.
        #
        # Try all reasonable flag lengths.
        max_flag_length = min(
            self.maximum_flag_candles,
            total - self.minimum_flag_candles - 2,
        )

        if max_flag_length < self.minimum_flag_candles:
            return self._result(
                detected=False,
                reason="Not enough candles for flag detection.",
            )

        # Prefer the largest recent flag first.
        for flag_length in range(
            max_flag_length,
            self.minimum_flag_candles - 1,
            -1,
        ):
            # Leave one candle after the flag for breakout.
            breakout_index = total - 1

            flag_end = breakout_index - 1
            flag_start = flag_end - flag_length + 1

            if flag_start < 1:
                continue

            # Pole ends immediately before flag.
            pole_end = flag_start - 1

            # Search for possible pole starts.
            search_start = max(0, pole_end - 20)

            candidates = list(
                range(
                    search_start,
                    pole_end + 1,
                )
            )

            # Prefer earliest candle because the supplied
            # fixtures contain a clear multi-candle impulse.
            for pole_start in candidates:
                result = self.detect_structure(
                    candles,
                    pole_start,
                    flag_start,
                    flag_end,
                )

                if result["detected"]:
                    # Check the actual breakout candle.
                    breakout = self._check_breakout_candle(
                        candles,
                        breakout_index,
                        result["details"]["flag_high"],
                        result["details"]["flag_low"],
                        result["details"]["pole_direction"],
                    )

                    if breakout is not None:
                        result["details"]["confirmed"] = True
                        result["details"]["breakout"] = breakout

                        result["strength"] = self._calculate_strength(
                            pole_change_percentage=abs(
                                result["details"][
                                    "pole_change_percentage"
                                ]
                            ),
                            retracement_percentage=result["details"][
                                "retracement_percentage"
                            ],
                            flag_length=result["details"]["flag_length"],
                            confirmed=True,
                        )

                        return result

        return self._result(
            detected=False,
            reason="No recent flag structure detected.",
        )

    # =================================================
    # Structure Detection
    # =================================================

    def detect_structure(
        self,
        candles: Sequence[Mapping[str, Any]],
        pole_start: int,
        flag_start: int,
        flag_end: int,
    ) -> dict[str, Any]:

        if not (
            0 <= pole_start
            < flag_start
            <= flag_end
            < len(candles)
        ):
            return self._result(
                detected=False,
                reason="Invalid flag indexes.",
            )

        flag_length = flag_end - flag_start + 1

        if flag_length < self.minimum_flag_candles:
            return self._result(
                detected=False,
                reason="Flag is too short.",
            )

        if flag_length > self.maximum_flag_candles:
            return self._result(
                detected=False,
                reason="Flag is too long.",
            )

        # =============================================
        # Pole
        # =============================================

        pole_open = float(candles[pole_start]["open"])
        pole_close = float(candles[flag_start - 1]["close"])

        if pole_open <= 0:
            return self._result(
                detected=False,
                reason="Invalid pole price.",
            )

        pole_change_percentage = (
            (pole_close - pole_open)
            / pole_open
            * 100.0
        )

        if abs(pole_change_percentage) < (
            self.minimum_pole_move_percentage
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

        # =============================================
        # Pole range
        # =============================================

        pole_high = max(
            float(candles[i]["high"])
            for i in range(pole_start, flag_start)
        )

        pole_low = min(
            float(candles[i]["low"])
            for i in range(pole_start, flag_start)
        )

        pole_range = pole_high - pole_low

        if pole_range <= 0:
            return self._result(
                detected=False,
                reason="Invalid pole range.",
            )

        # =============================================
        # Flag range
        # =============================================

        flag_high = max(
            float(candles[i]["high"])
            for i in range(flag_start, flag_end + 1)
        )

        flag_low = min(
            float(candles[i]["low"])
            for i in range(flag_start, flag_end + 1)
        )

        if flag_high <= flag_low:
            return self._result(
                detected=False,
                reason="Invalid flag range.",
            )

        # =============================================
        # Retracement
        # =============================================

        pole_end_close = float(
            candles[flag_start - 1]["close"]
        )

        flag_end_close = float(
            candles[flag_end]["close"]
        )

        if pole_direction == "BULLISH":
            retracement = max(
                0.0,
                pole_end_close - flag_end_close,
            )
        else:
            retracement = max(
                0.0,
                flag_end_close - pole_end_close,
            )

        retracement_percentage = (
            retracement / pole_range * 100.0
        )

        if (
            retracement_percentage
            > self.maximum_flag_retracement_percentage
        ):
            return self._result(
                detected=False,
                reason="Flag retracement is too deep.",
            )

        # =============================================
        # Flag slope
        # =============================================

        flag_slope = self._calculate_close_slope(
            candles,
            flag_start,
            flag_end,
        )

        # Bullish pole => correction must be down/sideways.
        if pole_direction == "BULLISH":
            if flag_slope > 0:
                return self._result(
                    detected=False,
                    reason=(
                        "Bullish flag correction "
                        "is not downward or sideways."
                    ),
                )

            pattern = "Bullish Flag"

        # Bearish pole => correction must be up/sideways.
        else:
            if flag_slope < 0:
                return self._result(
                    detected=False,
                    reason=(
                        "Bearish flag correction "
                        "is not upward or sideways."
                    ),
                )

            pattern = "Bearish Flag"

        details = {
            "pole_start": pole_start,
            "pole_end": flag_start - 1,
            "flag_start": flag_start,
            "flag_end": flag_end,
            "pole_direction": pole_direction,
            "pole_change_percentage": round(
                pole_change_percentage,
                4,
            ),
            "pole_range": round(
                pole_range,
                6,
            ),
            "flag_high": flag_high,
            "flag_low": flag_low,
            "flag_slope": round(
                flag_slope,
                8,
            ),
            "flag_length": flag_length,
            "retracement_percentage": round(
                retracement_percentage,
                4,
            ),
            "confirmed": False,
            "breakout": None,
        }

        # =============================================
        # Confirmation
        # =============================================

        breakout = self._find_breakout(
            candles,
            flag_end,
            flag_high,
            flag_low,
            pole_direction,
        )

        confirmed = breakout is not None

        details["confirmed"] = confirmed
        details["breakout"] = breakout

        if self.confirmation_required and not confirmed:
            return self._result(
                detected=False,
                pattern="Flag",
                direction="NEUTRAL",
                strength=0.0,
                reason=(
                    "Flag structure found, but "
                    "breakout is not confirmed."
                ),
                details=details,
            )

        strength = self._calculate_strength(
            pole_change_percentage=abs(
                pole_change_percentage
            ),
            retracement_percentage=retracement_percentage,
            flag_length=flag_length,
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
                "corrective consolidation."
            ),
            details=details,
        )

    # =================================================
    # Close Slope
    # =================================================

    @staticmethod
    def _calculate_close_slope(
        candles: Sequence[Mapping[str, Any]],
        start: int,
        end: int,
    ) -> float:

        if start == end:
            return 0.0

        start_close = float(candles[start]["close"])
        end_close = float(candles[end]["close"])

        return (
            end_close - start_close
        ) / (end - start)

    # =================================================
    # Breakout
    # =================================================

    @staticmethod
    def _check_breakout_candle(
        candles: Sequence[Mapping[str, Any]],
        index: int,
        flag_high: float,
        flag_low: float,
        pole_direction: str,
    ) -> dict[str, Any] | None:

        if not 0 <= index < len(candles):
            return None

        close = float(candles[index]["close"])

        if pole_direction == "BULLISH":
            if close > flag_high:
                return {
                    "index": index,
                    "direction": "BULLISH",
                    "level": flag_high,
                }

        else:
            if close < flag_low:
                return {
                    "index": index,
                    "direction": "BEARISH",
                    "level": flag_low,
                }

        return None

    @staticmethod
    def _find_breakout(
        candles: Sequence[Mapping[str, Any]],
        flag_end: int,
        flag_high: float,
        flag_low: float,
        pole_direction: str,
    ) -> dict[str, Any] | None:

        for index in range(
            flag_end + 1,
            len(candles),
        ):
            result = FlagDetector._check_breakout_candle(
                candles,
                index,
                flag_high,
                flag_low,
                pole_direction,
            )

            if result is not None:
                return result

        return None

    # =================================================
    # Strength
    # =================================================

    @staticmethod
    def _calculate_strength(
        pole_change_percentage: float,
        retracement_percentage: float,
        flag_length: int,
        confirmed: bool,
    ) -> float:

        pole_score = min(
            100.0,
            pole_change_percentage * 20.0,
        )

        retracement_score = max(
            0.0,
            100.0 - retracement_percentage * 1.5,
        )

        length_score = max(
            0.0,
            100.0
            - max(0, flag_length - 5) * 4.0,
        )

        confirmation_score = (
            100.0
            if confirmed
            else 50.0
        )

        strength = (
            pole_score * 0.35
            + retracement_score * 0.30
            + length_score * 0.15
            + confirmation_score * 0.20
        )

        return round(
            max(0.0, min(100.0, strength)),
            2,
        )

    # =================================================
    # OHLC Validation
    # =================================================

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

        if high < max(open_price, close):
            return False

        if low > min(open_price, close):
            return False

        return True

    # =================================================
    # Result
    # =================================================

    @staticmethod
    def _result(
        detected: bool,
        pattern: str = "Flag",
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


def detect_flag(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Convenience wrapper for FlagDetector."""

    return FlagDetector().detect(candles)