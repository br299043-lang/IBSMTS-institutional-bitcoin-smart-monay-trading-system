"""
IBSMTS - Price Action Head & Shoulders Detector
Version: 1.0

Detects a Head and Shoulders chart pattern.

Structure:

                 Head
                  /\
                 /  \
        Left    /    \    Right
       Shoulder/      \  Shoulder
          /\           /\
         /  \_________/  \
              Neckline

Pattern components:

    1. Left shoulder
    2. First neckline trough
    3. Head
    4. Second neckline trough
    5. Right shoulder
    6. Optional neckline breakdown confirmation

Note:
    This detector identifies chart structure only.
    It does not make a trading decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from price_action.utils.validators import validate_pattern_input


class HeadShouldersDetector:
    """
    Detect a Head and Shoulders formation from OHLC candles.

    Uses:

        - swing highs
        - swing lows
        - head dominance
        - shoulder similarity
        - neckline
        - optional confirmation
    """

    def __init__(
        self,
        shoulder_tolerance_percentage: float = 5.0,
        minimum_head_excess_percentage: float = 1.0,
        minimum_pattern_distance: int = 5,
        maximum_pattern_distance: int = 150,
        minimum_neckline_depth_percentage: float = 1.0,
        confirmation_required: bool = False,
    ) -> None:

        self.shoulder_tolerance_percentage = (
            shoulder_tolerance_percentage
        )

        self.minimum_head_excess_percentage = (
            minimum_head_excess_percentage
        )

        self.minimum_pattern_distance = (
            minimum_pattern_distance
        )

        self.maximum_pattern_distance = (
            maximum_pattern_distance
        )

        self.minimum_neckline_depth_percentage = (
            minimum_neckline_depth_percentage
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
            required_candles=9,
        ):
            return self._result(
                detected=False,
                reason=(
                    "At least nine valid candles "
                    "are required."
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

        if len(swing_highs) < 3:
            return self._result(
                detected=False,
                reason="Not enough swing highs found.",
            )

        if len(swing_lows) < 2:
            return self._result(
                detected=False,
                reason="Not enough swing lows found.",
            )

        candidates = self._candidate_structures(
            swing_highs,
            swing_lows,
        )

        for (
            left_shoulder_index,
            first_trough_index,
            head_index,
            second_trough_index,
            right_shoulder_index,
        ) in reversed(candidates):

            result = self.detect_structure(
                normalized,
                left_shoulder_index,
                first_trough_index,
                head_index,
                second_trough_index,
                right_shoulder_index,
            )

            if result["detected"]:
                return result

        return self._result(
            detected=False,
            pattern="Head and Shoulders",
            direction="NEUTRAL",
            strength=0.0,
            reason=(
                "No valid Head and Shoulders "
                "structure found."
            ),
        )

    # =====================================================
    # Structure Detection
    # =====================================================

    def detect_structure(
        self,
        candles: Sequence[Mapping[str, Any]],
        left_shoulder_index: int,
        first_trough_index: int,
        head_index: int,
        second_trough_index: int,
        right_shoulder_index: int,
    ) -> dict[str, Any]:

        indices = (
            left_shoulder_index,
            first_trough_index,
            head_index,
            second_trough_index,
            right_shoulder_index,
        )

        if not self._indices_in_order(indices):
            return self._result(
                detected=False,
                reason="Pattern points are not correctly ordered.",
            )

        left_shoulder = float(
            candles[left_shoulder_index]["high"]
        )

        first_trough = float(
            candles[first_trough_index]["low"]
        )

        head = float(
            candles[head_index]["high"]
        )

        second_trough = float(
            candles[second_trough_index]["low"]
        )

        right_shoulder = float(
            candles[right_shoulder_index]["high"]
        )

        # -------------------------------------------------
        # Pattern Distance
        # -------------------------------------------------

        pattern_distance = (
            right_shoulder_index
            - left_shoulder_index
        )

        if (
            pattern_distance
            < self.minimum_pattern_distance
        ):
            return self._result(
                detected=False,
                reason="Pattern is too compressed.",
            )

        if (
            pattern_distance
            > self.maximum_pattern_distance
        ):
            return self._result(
                detected=False,
                reason="Pattern is too widely separated.",
            )

        # -------------------------------------------------
        # Head Must Be Above Both Shoulders
        # -------------------------------------------------

        average_shoulder = (
            left_shoulder
            + right_shoulder
        ) / 2.0

        if average_shoulder <= 0:
            return self._result(
                detected=False,
                reason="Invalid shoulder values.",
            )

        head_excess_left = (
            head - left_shoulder
        ) / left_shoulder * 100.0

        head_excess_right = (
            head - right_shoulder
        ) / right_shoulder * 100.0

        head_is_higher = (
            head > left_shoulder
            and head > right_shoulder
            and head_excess_left
            >= self.minimum_head_excess_percentage
            and head_excess_right
            >= self.minimum_head_excess_percentage
        )

        if not head_is_higher:
            return self._result(
                detected=False,
                reason=(
                    "Head is not sufficiently higher "
                    "than both shoulders."
                ),
            )

        # -------------------------------------------------
        # Shoulder Similarity
        # -------------------------------------------------

        shoulder_difference_percentage = (
            abs(
                left_shoulder
                - right_shoulder
            )
            / average_shoulder
            * 100.0
        )

        shoulders_similar = (
            shoulder_difference_percentage
            <= self.shoulder_tolerance_percentage
        )

        if not shoulders_similar:
            return self._result(
                detected=False,
                reason=(
                    "Left and right shoulders "
                    "are too dissimilar."
                ),
            )

        # -------------------------------------------------
        # Neckline
        # -------------------------------------------------

        neckline = (
            first_trough + second_trough
        ) / 2.0

        if neckline <= 0:
            return self._result(
                detected=False,
                reason="Invalid neckline.",
            )

        # -------------------------------------------------
        # Neckline Depth
        # -------------------------------------------------

        first_depth_percentage = (
            left_shoulder - first_trough
        ) / left_shoulder * 100.0

        second_depth_percentage = (
            right_shoulder - second_trough
        ) / right_shoulder * 100.0

        neckline_depth = (
            first_depth_percentage
            + second_depth_percentage
        ) / 2.0

        if (
            neckline_depth
            < self.minimum_neckline_depth_percentage
        ):
            return self._result(
                detected=False,
                reason="Neckline depth is too small.",
            )

        # -------------------------------------------------
        # Confirmation
        # -------------------------------------------------

        confirmation_index = (
            self._find_confirmation(
                candles,
                right_shoulder_index,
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
                pattern="Head and Shoulders",
                direction="BEARISH",
                strength=0.0,
                reason=(
                    "Pattern structure found, but "
                    "neckline breakdown is not confirmed."
                ),
            )

        # -------------------------------------------------
        # Strength
        # -------------------------------------------------

        strength = self._calculate_strength(
            shoulder_difference_percentage=(
                shoulder_difference_percentage
            ),
            head_excess_percentage=min(
                head_excess_left,
                head_excess_right,
            ),
            neckline_depth=neckline_depth,
            confirmed=confirmed,
        )

        return self._result(
            detected=True,
            pattern="Head and Shoulders",
            direction="BEARISH",
            strength=strength,
            reason=(
                "Left shoulder, head, right shoulder "
                "and neckline structure detected."
            ),
            details={
                "left_shoulder_index": left_shoulder_index,
                "first_trough_index": first_trough_index,
                "head_index": head_index,
                "second_trough_index": second_trough_index,
                "right_shoulder_index": right_shoulder_index,
                "left_shoulder": left_shoulder,
                "head": head,
                "right_shoulder": right_shoulder,
                "first_trough": first_trough,
                "second_trough": second_trough,
                "neckline": round(
                    neckline,
                    6,
                ),
                "shoulder_difference_percentage": round(
                    shoulder_difference_percentage,
                    4,
                ),
                "neckline_depth_percentage": round(
                    neckline_depth,
                    4,
                ),
                "confirmed": confirmed,
                "confirmation_index": confirmation_index,
            },
        )

    # =====================================================
    # Candidate Structures
    # =====================================================

    @staticmethod
    def _candidate_structures(
        swing_highs: Sequence[int],
        swing_lows: Sequence[int],
    ) -> list[
        tuple[int, int, int, int, int]
    ]:

        candidates = []

        for i in range(
            len(swing_highs) - 2
        ):

            left = swing_highs[i]
            head = swing_highs[i + 1]
            right = swing_highs[i + 2]

            between_left_head = [
                low
                for low in swing_lows
                if left < low < head
            ]

            between_head_right = [
                low
                for low in swing_lows
                if head < low < right
            ]

            if (
                not between_left_head
                or not between_head_right
            ):
                continue

            first_trough = between_left_head[-1]
            second_trough = between_head_right[-1]

            candidates.append(
                (
                    left,
                    first_trough,
                    head,
                    second_trough,
                    right,
                )
            )

        return candidates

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
    # Confirmation
    # =====================================================

    @staticmethod
    def _find_confirmation(
        candles: Sequence[Mapping[str, Any]],
        right_shoulder_index: int,
        neckline: float,
    ) -> int | None:

        for index in range(
            right_shoulder_index + 1,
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
        shoulder_difference_percentage: float,
        head_excess_percentage: float,
        neckline_depth: float,
        confirmed: bool,
    ) -> float:

        shoulder_score = max(
            0.0,
            100.0
            - (
                shoulder_difference_percentage
                * 10.0
            ),
        )

        head_score = min(
            100.0,
            head_excess_percentage * 20.0,
        )

        neckline_score = min(
            100.0,
            neckline_depth * 20.0,
        )

        confirmation_score = (
            100.0
            if confirmed
            else 50.0
        )

        strength = (
            shoulder_score * 0.30
            + head_score * 0.25
            + neckline_score * 0.20
            + confirmation_score * 0.25
        )

        return round(
            max(
                0.0,
                min(100.0, strength),
            ),
            2,
        )

    # =====================================================
    # Index Validation
    # =====================================================

    @staticmethod
    def _indices_in_order(
        indices: Sequence[int],
    ) -> bool:

        return all(
            indices[index]
            < indices[index + 1]
            for index in range(
                len(indices) - 1
            )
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
        pattern: str = "Head and Shoulders",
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

def detect_head_shoulders(
    candles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """
    Convenience wrapper for HeadShouldersDetector.
    """

    detector = HeadShouldersDetector()

    return detector.detect(candles)