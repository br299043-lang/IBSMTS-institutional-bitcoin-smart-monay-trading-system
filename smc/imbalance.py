"""
=========================================================
IBSMTS - Institutional Imbalance Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

An imbalance/displacement is a gap formed between candles where:
- Left candle high/low and middle candle close and right candle high/low
form a measurable gap structure.

V5 Change: Events are only emitted after all three candles are known
and closed. The event is written on the RIGHT candle (confirmation),
never backfilled to earlier rows.

All existing columns, methods, and constructor parameters are preserved
for backward compatibility. Only the timing of emission has changed.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("IMBALANCE")


class ImbalanceDetector:
    """Causal 3-candle Imbalance Detector V5 (Full Backward Compatibility).

    Detects bullish and bearish imbalances using a 3-candle formation:
    - Left candle establishes boundary
    - Middle candle confirms directional bias
    - Right candle reveals the gap

    Event is emitted ONLY on the right candle after all three are known
    (causal), never on middle or backfilled to past rows.

    All existing columns and lifecycle state tracking preserved.
    """

    def __init__(
        self,
        minimum_gap_percent: float = 0.0,
        mitigation_threshold: float = 0.5,  # 50% filled = mitigated
        invalidation_threshold: float = 1.2,  # 120% against trend = invalid
        min_quality_score: float = 0.0,
    ):
        """Initialize Imbalance Detector.

        Parameters
        ----------
        minimum_gap_percent : float
            Minimum gap size as percentage of reference price (0-100).
        mitigation_threshold : float
            Gap fill percentage (0-1) to mark as mitigated.
        invalidation_threshold : float
            Price move against imbalance direction (%) to invalidate.
        min_quality_score : float
            Minimum quality score (0-100) to report imbalance.
        """
        self.minimum_gap_percent = max(0.0, minimum_gap_percent)
        self.mitigation_threshold = max(0.0, min(1.0, mitigation_threshold))
        self.invalidation_threshold = max(0.0, invalidation_threshold)
        self.min_quality_score = max(0.0, min(100.0, min_quality_score))

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect causal bullish and bearish imbalances.

        An imbalance is only emitted when all three candles in its formation
        are already known. The event is written on the right candle (confirmation).
        No future rows are read or backfilled.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame with OHLC columns and monotonic, unique index.

        Returns
        -------
        pd.DataFrame
            Copy of df with all imbalance columns populated.
        """

        if df.empty:
            logger.warning("Empty dataframe received.")
            df = df.copy()
            self._create_columns(df)
            return df

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("Imbalance Invalid DataFrame: " + " ".join(validation.errors))
            df = df.copy()
            self._create_columns(df)
            return df

        df = df.copy()
        self._create_columns(df)

        bullish_count = 0
        bearish_count = 0
        seen_events: set[tuple] = set()

        # Iterate over all possible right candles (position >= 2)
        for right_position in range(2, len(df)):
            left_position = right_position - 2
            middle_position = right_position - 1

            left_index = df.index[left_position]
            middle_index = df.index[middle_position]
            right_index = df.index[right_position]

            # Read all three candles (all already closed)
            left_high = float(df.at[left_index, "high"])
            left_low = float(df.at[left_index, "low"])
            middle_close = float(df.at[middle_index, "close"])
            right_high = float(df.at[right_index, "high"])
            right_low = float(df.at[right_index, "low"])

            # =========================================================
            # BULLISH IMBALANCE DETECTION (Causal)
            # =========================================================
            # Condition: Gap between left_high and right_low
            # The imbalance is knowable after right candle closes

            if left_high < right_low:  # Gap exists
                gap_low = left_high
                gap_high = right_low
                gap_size = gap_high - gap_low

                if gap_size <= 0:
                    continue

                reference_price = abs(middle_close)
                gap_percent = (
                    (gap_size / reference_price) * 100
                    if reference_price != 0
                    else 0.0
                )

                if gap_percent < self.minimum_gap_percent:
                    continue

                # Prevent duplicate events from same formation
                event_key = (left_index, middle_index, right_index, "Bullish")
                if event_key in seen_events:
                    continue
                seen_events.add(event_key)

                # Calculate quality score
                quality = self._calculate_quality(
                    direction="Bullish",
                    gap_size=gap_size,
                    gap_percent=gap_percent,
                    reference_price=reference_price,
                )

                if quality < self.min_quality_score:
                    continue

                # Emit on right candle only (CAUSAL)
                df.at[right_index, "bullish_imbalance"] = True
                df.at[right_index, "bearish_imbalance"] = False
                df.at[right_index, "imbalance_direction"] = "Bullish"
                df.at[right_index, "imbalance_type"] = "Displacement"
                df.at[right_index, "imbalance_high"] = gap_high
                df.at[right_index, "imbalance_low"] = gap_low
                df.at[right_index, "imbalance_size"] = round(gap_size, 8)
                df.at[right_index, "imbalance_percent"] = round(gap_percent, 4)

                # Lifecycle state
                df.at[right_index, "imbalance_fresh"] = True
                df.at[right_index, "imbalance_mitigated"] = False
                df.at[right_index, "imbalance_invalidated"] = False
                df.at[right_index, "imbalance_age"] = 0
                df.at[right_index, "imbalance_mitigation"] = 0.0

                # Quality tracking
                df.at[right_index, "imbalance_quality"] = round(quality, 2)
                df.at[right_index, "imbalance_strength"] = self._strength_label(quality)

                # V5 Causal metadata
                df.at[right_index, "imbalance_origin_index"] = left_index
                df.at[right_index, "imbalance_confirmation_index"] = right_index
                df.at[right_index, "imbalance_event_index"] = right_index

                bullish_count += 1

            # =========================================================
            # BEARISH IMBALANCE DETECTION (Causal)
            # =========================================================
            # Condition: Gap between right_high and left_low
            # The imbalance is knowable after right candle closes

            elif left_low > right_high:  # Gap exists
                gap_high = left_low
                gap_low = right_high
                gap_size = gap_high - gap_low

                if gap_size <= 0:
                    continue

                reference_price = abs(middle_close)
                gap_percent = (
                    (gap_size / reference_price) * 100
                    if reference_price != 0
                    else 0.0
                )

                if gap_percent < self.minimum_gap_percent:
                    continue

                # Prevent duplicate events from same formation
                event_key = (left_index, middle_index, right_index, "Bearish")
                if event_key in seen_events:
                    continue
                seen_events.add(event_key)

                # Calculate quality score
                quality = self._calculate_quality(
                    direction="Bearish",
                    gap_size=gap_size,
                    gap_percent=gap_percent,
                    reference_price=reference_price,
                )

                if quality < self.min_quality_score:
                    continue

                # Emit on right candle only (CAUSAL)
                df.at[right_index, "bearish_imbalance"] = True
                df.at[right_index, "bullish_imbalance"] = False
                df.at[right_index, "imbalance_direction"] = "Bearish"
                df.at[right_index, "imbalance_type"] = "Displacement"
                df.at[right_index, "imbalance_high"] = gap_high
                df.at[right_index, "imbalance_low"] = gap_low
                df.at[right_index, "imbalance_size"] = round(gap_size, 8)
                df.at[right_index, "imbalance_percent"] = round(gap_percent, 4)

                # Lifecycle state
                df.at[right_index, "imbalance_fresh"] = True
                df.at[right_index, "imbalance_mitigated"] = False
                df.at[right_index, "imbalance_invalidated"] = False
                df.at[right_index, "imbalance_age"] = 0
                df.at[right_index, "imbalance_mitigation"] = 0.0

                # Quality tracking
                df.at[right_index, "imbalance_quality"] = round(quality, 2)
                df.at[right_index, "imbalance_strength"] = self._strength_label(quality)

                # V5 Causal metadata
                df.at[right_index, "imbalance_origin_index"] = left_index
                df.at[right_index, "imbalance_confirmation_index"] = right_index
                df.at[right_index, "imbalance_event_index"] = right_index

                bearish_count += 1

        # Process lifecycle state for all imbalances
        df = self._process_mitigation(df)

        logger.info(
            "Imbalance V5 Complete | Bullish=%s Bearish=%s",
            bullish_count,
            bearish_count,
        )
        return df

    def get_active_imbalances(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter to active (unfilled) imbalances.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame with imbalance columns from detect().

        Returns
        -------
        pd.DataFrame
            Subset of df where imbalances are active.
        """
        if (
            df.empty
            or "bullish_imbalance" not in df.columns
            or "bearish_imbalance" not in df.columns
        ):
            return df.iloc[:0]

        event_mask = (
            df["bullish_imbalance"].fillna(False).astype(bool)
            | df["bearish_imbalance"].fillna(False).astype(bool)
        )
        required_ohlc = {"high", "low"}
        if not required_ohlc.issubset(df.columns):
            # Retain the legacy fallback for callers supplying only annotated
            # event rows rather than detector output with OHLC history.
            mitigated = df.get("imbalance_mitigated", False)
            invalidated = df.get("imbalance_invalidated", False)
            return df[event_mask & ~mitigated & ~invalidated]

        # A scalar snapshot row cannot encode two simultaneous events.  Rebuild
        # every event's independent causal state from the supplied prefix.
        states = self._lifecycle_states(df)
        active_positions = [
            position
            for position, state in states.items()
            if not bool(state["mitigated"]) and not bool(state["invalidated"])
        ]
        return df.iloc[active_positions]

    def _process_mitigation(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process forward lifecycle state for all imbalances (CAUSALLY SAFE).

        CRITICAL: This method writes ONLY to forward/current rows, NEVER to
        historical event rows. Historical event rows remain immutable after
        detection.

        For each candle i, we:
        1. Track all detected imbalances (event_index < i)
        2. Compute their lifecycle state (age, mitigation, etc.) at candle i
        3. Write that state to row i only
        4. Never update row event_index after its initial detection

        This ensures streaming consistency: row_at_N=3 == row_at_N=5 for
        the event row itself.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame with imbalance detection results.

        Returns
        -------
        pd.DataFrame
            DataFrame with forward lifecycle state populated.
        """
        if "imbalance_high" not in df.columns:
            return df

        self._lifecycle_states(df, write_snapshots=True)
        return df

    def _lifecycle_states(
        self,
        df: pd.DataFrame,
        *,
        write_snapshots: bool = False,
    ) -> dict[int, dict[str, object]]:
        """Calculate each event's lifecycle independently and causally.

        ``states`` is keyed by event position rather than index-label
        arithmetic.  At candle ``i`` only events emitted at ``i`` or earlier
        are introduced and only candle ``i`` prices are used to advance them.
        When requested, scalar DataFrame snapshot columns are written only if
        one event is representable on that row; an overlap is deliberately
        left blank rather than silently selecting and hiding an event.
        """
        events: dict[int, dict[str, object]] = {}
        for position, index in enumerate(df.index):
            if bool(df.at[index, "bullish_imbalance"]) or bool(
                df.at[index, "bearish_imbalance"]
            ):
                events[position] = {
                    "index": index,
                    "bullish": bool(df.at[index, "bullish_imbalance"]),
                    "high": float(df.at[index, "imbalance_high"]),
                    "low": float(df.at[index, "imbalance_low"]),
                    "size": float(df.at[index, "imbalance_size"]),
                    "mitigation": 0.0,
                    "mitigated": False,
                    "invalidated": False,
                    "last_transition": position,
                }

        states: dict[int, dict[str, object]] = {}
        for position, index in enumerate(df.index):
            current_high = float(df.at[index, "high"])
            current_low = float(df.at[index, "low"])

            for event_position, state in states.items():
                if event_position >= position or bool(state["mitigated"]):
                    continue
                size = float(state["size"])
                if bool(state["bullish"]):
                    filled = max(0.0, min(float(state["high"]) - current_low, size))
                else:
                    filled = max(0.0, min(current_high - float(state["low"]), size))
                mitigation = max(float(state["mitigation"]), filled / size)
                if mitigation != state["mitigation"]:
                    state["last_transition"] = position
                state["mitigation"] = mitigation
                if mitigation >= self.mitigation_threshold:
                    state["mitigated"] = True
                    state["last_transition"] = position

            if position in events:
                states[position] = events[position]

            if write_snapshots:
                relevant = [
                    (event_position, state)
                    for event_position, state in states.items()
                    if not bool(state["mitigated"])
                    or state["last_transition"] == position
                ]
                if len(relevant) == 1:
                    event_position, state = relevant[0]
                    df.at[index, "imbalance_state_event_index"] = state["index"]
                    df.at[index, "imbalance_state_age"] = position - event_position
                    df.at[index, "imbalance_state_mitigation"] = round(
                        float(state["mitigation"]) * 100, 2
                    )
                    df.at[index, "imbalance_state_mitigated"] = bool(state["mitigated"])
                    df.at[index, "imbalance_state_invalidated"] = bool(state["invalidated"])
                    df.at[index, "imbalance_state_fresh"] = position == event_position
                else:
                    self._clear_state_snapshot(df, index)

        return states

    @staticmethod
    def _clear_state_snapshot(df: pd.DataFrame, index: object) -> None:
        """Mark a row's scalar snapshot unavailable when events overlap."""
        df.at[index, "imbalance_state_event_index"] = pd.NA
        df.at[index, "imbalance_state_age"] = pd.NA
        df.at[index, "imbalance_state_mitigation"] = pd.NA
        df.at[index, "imbalance_state_fresh"] = False
        df.at[index, "imbalance_state_mitigated"] = False
        df.at[index, "imbalance_state_invalidated"] = False

    def _calculate_quality(
        self,
        direction: str,
        gap_size: float,
        gap_percent: float,
        reference_price: float,
    ) -> float:
        """Calculate quality score for an imbalance.

        Quality is based on gap size and percentage. Larger,
        more significant gaps score higher.

        Parameters
        ----------
        direction : str
            "Bullish" or "Bearish"
        gap_size : float
            Absolute gap size
        gap_percent : float
            Gap as percentage of reference
        reference_price : float
            Reference price for normalization

        Returns
        -------
        float
            Quality score 0-100.
        """
        if gap_size <= 0 or reference_price == 0:
            return 0.0

        # Size score: larger gaps score higher
        size_score = min(gap_size / reference_price * 100, 50.0)

        # Percent score: gaps > 5% are high quality
        percent_score = min(gap_percent / 5.0 * 50.0, 50.0)

        quality = size_score + percent_score
        return min(quality, 100.0)

    @staticmethod
    def _strength_label(quality: float) -> str:
        """Convert quality score to strength label.

        Parameters
        ----------
        quality : float
            Quality score 0-100.

        Returns
        -------
        str
            "Strong", "Moderate", or "Weak".
        """
        if quality >= 75.0:
            return "Strong"
        elif quality >= 50.0:
            return "Moderate"
        else:
            return "Weak"

    @staticmethod
    def _create_columns(df: pd.DataFrame) -> None:
        """Create all imbalance output columns with proper types.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame to populate with columns (modified in-place).
        """

        # Legacy detection flags
        if "bullish_imbalance" not in df.columns:
            df["bullish_imbalance"] = pd.Series(
                [False] * len(df), index=df.index, dtype=object
            )
        if "bearish_imbalance" not in df.columns:
            df["bearish_imbalance"] = pd.Series(
                [False] * len(df), index=df.index, dtype=object
            )

        # Gap metrics
        if "imbalance_high" not in df.columns:
            df["imbalance_high"] = pd.NA
        if "imbalance_low" not in df.columns:
            df["imbalance_low"] = pd.NA
        if "imbalance_size" not in df.columns:
            df["imbalance_size"] = 0.0
        if "imbalance_percent" not in df.columns:
            df["imbalance_percent"] = 0.0
        if "imbalance_type" not in df.columns:
            df["imbalance_type"] = ""

        # Lifecycle state
        if "imbalance_fresh" not in df.columns:
            df["imbalance_fresh"] = pd.Series(
                [False] * len(df), index=df.index, dtype=object
            )
        if "imbalance_mitigated" not in df.columns:
            df["imbalance_mitigated"] = pd.Series(
                [False] * len(df), index=df.index, dtype=object
            )
        if "imbalance_invalidated" not in df.columns:
            df["imbalance_invalidated"] = pd.Series(
                [False] * len(df), index=df.index, dtype=object
            )
        if "imbalance_age" not in df.columns:
            df["imbalance_age"] = 0
        if "imbalance_mitigation" not in df.columns:
            df["imbalance_mitigation"] = 0.0

        # Quality tracking
        if "imbalance_quality" not in df.columns:
            df["imbalance_quality"] = 0.0
        if "imbalance_strength" not in df.columns:
            df["imbalance_strength"] = "Weak"

        # Direction
        if "imbalance_direction" not in df.columns:
            df["imbalance_direction"] = ""

        # V5 Causal metadata
        if "imbalance_origin_index" not in df.columns:
            df["imbalance_origin_index"] = pd.NA
        if "imbalance_confirmation_index" not in df.columns:
            df["imbalance_confirmation_index"] = pd.NA
        if "imbalance_event_index" not in df.columns:
            df["imbalance_event_index"] = pd.NA

        # Forward lifecycle snapshots.  Legacy lifecycle fields above remain
        # event-row values so later candles can never rewrite event history.
        if "imbalance_state_event_index" not in df.columns:
            df["imbalance_state_event_index"] = pd.NA
        if "imbalance_state_age" not in df.columns:
            df["imbalance_state_age"] = pd.NA
        if "imbalance_state_mitigation" not in df.columns:
            df["imbalance_state_mitigation"] = pd.NA
        if "imbalance_state_fresh" not in df.columns:
            df["imbalance_state_fresh"] = pd.Series(
                [False] * len(df), index=df.index, dtype=object
            )
        if "imbalance_state_mitigated" not in df.columns:
            df["imbalance_state_mitigated"] = pd.Series(
                [False] * len(df), index=df.index, dtype=object
            )
        if "imbalance_state_invalidated" not in df.columns:
            df["imbalance_state_invalidated"] = pd.Series(
                [False] * len(df), index=df.index, dtype=object
            )
