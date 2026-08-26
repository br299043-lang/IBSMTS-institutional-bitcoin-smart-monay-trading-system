"""
=========================================================
IBSMTS - Advanced Fair Value Gap Detection
Version: 5.0
=========================================================
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger("FVG")


class FairValueGapDetector:
    """Causal 3-candle Fair Value Gap detector V5.

    A valid FVG is only reported after all three candles in its formation are
    already known. The event is written on the right candle (the confirmation
    candle) and never backfilled on earlier rows.
    """

    def __init__(
        self,
        minimum_gap_percent: float = 0.0,
        fill_threshold: float = 1.0,
    ):
        self.minimum_gap_percent = maximum_gap = max(0.0, minimum_gap_percent)
        self.fill_threshold = fill_threshold

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        if df.empty:
            logger.warning("Empty dataframe received.")
            self._create_columns(df)
            return df

        if not isinstance(df, pd.DataFrame):
            return df

        required = ("open", "high", "low", "close")
        if any(column not in df.columns for column in required):
            logger.error("FVG Invalid DataFrame: Missing required columns.")
            self._create_columns(df)
            return df

        numeric = df.loc[:, required].apply(pd.to_numeric, errors="coerce")
        if not np.isfinite(numeric.to_numpy(dtype=float)).all():
            logger.error("FVG Invalid DataFrame: Required price columns must be finite numeric values.")
            self._create_columns(df)
            return df

        if not df.index.is_unique or not df.index.is_monotonic_increasing:
            logger.error("FVG Invalid DataFrame: Index must be unique and sorted in increasing order.")
            self._create_columns(df)
            return df

        if (numeric["high"] < numeric["low"]).any():
            logger.error("FVG Invalid DataFrame: Invalid OHLC bounds: expected high >= low.")
            self._create_columns(df)
            return df

        self._create_columns(df)

        bullish_count = 0
        bearish_count = 0
        seen_events: set[tuple] = set()
        last_direction = ""

        for right_position in range(2, len(df)):
            left_position = right_position - 2
            middle_position = right_position - 1

            left_index = df.index[left_position]
            middle_index = df.index[middle_position]
            right_index = df.index[right_position]

            left_high = float(df.at[left_index, "high"])
            left_low = float(df.at[left_index, "low"])
            middle_high = float(df.at[middle_index, "high"])
            middle_low = float(df.at[middle_index, "low"])
            right_high = float(df.at[right_index, "high"])
            right_low = float(df.at[right_index, "low"])
            middle_close = float(df.at[middle_index, "close"])

            if middle_close < right_low and left_high != right_low:
                gap_low = left_high
                gap_high = right_low
                gap_size = gap_high - gap_low
                if gap_size == 0:
                    continue

                if last_direction == "Bullish":
                    continue

                reference_price = abs(middle_close)
                gap_percent = (
                    (abs(gap_size) / reference_price) * 100
                    if reference_price != 0
                    else 0.0
                )
                if gap_percent < self.minimum_gap_percent:
                    continue

                event_key = (left_index, middle_index, right_index, "Bullish")
                if event_key in seen_events:
                    continue
                seen_events.add(event_key)

                df.at[right_index, "bullish_fvg"] = True
                df.at[right_index, "bearish_fvg"] = False
                df.at[right_index, "fvg_type"] = "Bullish"
                df.at[right_index, "fvg_direction"] = "Bullish"
                df.at[right_index, "fvg_high"] = gap_high
                df.at[right_index, "fvg_low"] = gap_low
                df.at[right_index, "fvg_mid"] = (gap_high + gap_low) / 2
                df.at[right_index, "fvg_size"] = round(gap_size, 8)
                df.at[right_index, "fvg_percent"] = round(gap_percent, 4)
                df.at[right_index, "fvg_strength"] = self._calculate_strength(
                    abs(gap_size), reference_price
                )
                df.at[right_index, "fvg_active"] = True
                df.at[right_index, "fvg_origin_index"] = left_index
                df.at[right_index, "fvg_middle_index"] = middle_index
                df.at[right_index, "fvg_confirmation_index"] = right_index
                df.at[right_index, "fvg_event_index"] = right_index
                bullish_count += 1
                last_direction = "Bullish"

            elif middle_close > right_high and middle_low != right_high:
                gap_high = middle_low
                gap_low = right_high
                gap_size = gap_high - gap_low
                if gap_size == 0:
                    continue

                if last_direction == "Bearish":
                    continue

                reference_price = abs(middle_close)
                gap_percent = (
                    (abs(gap_size) / reference_price) * 100
                    if reference_price != 0
                    else 0.0
                )
                if gap_percent < self.minimum_gap_percent:
                    continue

                event_key = (left_index, middle_index, right_index, "Bearish")
                if event_key in seen_events:
                    continue
                seen_events.add(event_key)

                df.at[right_index, "bearish_fvg"] = True
                df.at[right_index, "bullish_fvg"] = False
                df.at[right_index, "fvg_type"] = "Bearish"
                df.at[right_index, "fvg_direction"] = "Bearish"
                df.at[right_index, "fvg_high"] = gap_high
                df.at[right_index, "fvg_low"] = gap_low
                df.at[right_index, "fvg_mid"] = (gap_high + gap_low) / 2
                df.at[right_index, "fvg_size"] = round(gap_size, 8)
                df.at[right_index, "fvg_percent"] = round(gap_percent, 4)
                df.at[right_index, "fvg_strength"] = self._calculate_strength(
                    abs(gap_size), reference_price
                )
                df.at[right_index, "fvg_active"] = True
                df.at[right_index, "fvg_origin_index"] = left_index
                df.at[right_index, "fvg_middle_index"] = middle_index
                df.at[right_index, "fvg_confirmation_index"] = right_index
                df.at[right_index, "fvg_event_index"] = right_index
                bearish_count += 1
                last_direction = "Bearish"

        logger.info(
            "FVG V5 Complete | Bullish=%s Bearish=%s",
            bullish_count,
            bearish_count,
        )
        return df

    @staticmethod
    def _create_columns(df: pd.DataFrame) -> None:
        df["bullish_fvg"] = pd.Series([False] * len(df), index=df.index, dtype=object)
        df["bearish_fvg"] = pd.Series([False] * len(df), index=df.index, dtype=object)
        df["fvg_type"] = ""
        df["fvg_direction"] = ""
        df["fvg_high"] = pd.NA
        df["fvg_low"] = pd.NA
        df["fvg_mid"] = pd.NA
        df["fvg_size"] = 0.0
        df["fvg_percent"] = 0.0
        df["fvg_strength"] = 0.0
        df["fvg_filled"] = pd.Series([False] * len(df), index=df.index, dtype=object)
        df["fvg_mitigated"] = pd.Series([False] * len(df), index=df.index, dtype=object)
        df["fvg_active"] = pd.Series([False] * len(df), index=df.index, dtype=object)
        df["fvg_fill_percent"] = 0.0
        df["fvg_origin_index"] = pd.NA
        df["fvg_middle_index"] = pd.NA
        df["fvg_confirmation_index"] = pd.NA
        df["fvg_event_index"] = pd.NA

    @staticmethod
    def _calculate_strength(gap_size: float, reference_price: float) -> float:
        if reference_price <= 0:
            return 0.0
        strength = (gap_size / reference_price) * 10000
        return round(min(strength, 100.0), 2)

    def _track_fvg_fills(self, df: pd.DataFrame) -> pd.DataFrame:
        """Mitigation tracking is intentionally out of scope for Phase 4."""
        return df
