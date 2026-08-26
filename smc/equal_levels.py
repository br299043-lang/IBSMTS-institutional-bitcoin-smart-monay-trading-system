"""
=========================================================
IBSMTS - Institutional Equal High / Equal Low Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

Detects Equal Highs (EQH) and Equal Lows (EQL) liquidity structures.

V5 Causal Invariants:
- Event is emitted strictly on the confirmation candle (second touch),
  never backfilled to the first touch candle.
- Origin swing candle remains immutable.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("EQUAL_LEVELS")


class EqualLevelsDetector:
    """Advanced Smart Money Equal Levels Engine V5."""

    def __init__(self, tolerance: float = 0.001, lookback: int = 50):
        self.tolerance = float(tolerance)
        self.lookback = int(lookback)

    def _create_columns(self, df: pd.DataFrame) -> None:
        df["equal_high"] = False
        df["equal_low"] = False
        df["equal_high_price"] = np.nan
        df["equal_low_price"] = np.nan
        df["eqh_origin_index"] = None
        df["eql_origin_index"] = None

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            logger.warning("Empty dataframe received.")
            df = df.copy()
            self._create_columns(df)
            return df

        if not isinstance(df, pd.DataFrame):
            return df

        df = df.copy()

        required = ["high", "low", "close"]
        for col in required:
            if col not in df.columns:
                logger.error(f"Missing column: {col}")
                self._create_columns(df)
                return df

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("EqualLevels Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        self._create_columns(df)

        eqh_count = 0
        eql_count = 0

        # Scan for Equal Highs causally
        swing_high_positions = [
            pos for pos, idx in enumerate(df.index)
            if ("swing_high" in df.columns and bool(df.at[idx, "swing_high"]))
        ]
        if not swing_high_positions:
            # Fallback: local peaks
            swing_high_positions = list(range(len(df)))

        for i, pos in enumerate(swing_high_positions):
            idx = df.index[pos]
            curr_high = float(df.at[idx, "high"])

            # Check past swing highs within lookback
            start_pos = max(0, pos - self.lookback)
            for prev_pos in swing_high_positions:
                if prev_pos >= pos or prev_pos < start_pos:
                    continue
                prev_idx = df.index[prev_pos]
                prev_high = float(df.at[prev_idx, "high"])

                diff = abs(curr_high - prev_high)
                if diff <= prev_high * self.tolerance:
                    df.at[idx, "equal_high"] = True
                    df.at[idx, "equal_high_price"] = prev_high
                    df.at[idx, "eqh_origin_index"] = prev_idx
                    eqh_count += 1
                    break

        # Scan for Equal Lows causally
        swing_low_positions = [
            pos for pos, idx in enumerate(df.index)
            if ("swing_low" in df.columns and bool(df.at[idx, "swing_low"]))
        ]
        if not swing_low_positions:
            swing_low_positions = list(range(len(df)))

        for i, pos in enumerate(swing_low_positions):
            idx = df.index[pos]
            curr_low = float(df.at[idx, "low"])

            start_pos = max(0, pos - self.lookback)
            for prev_pos in swing_low_positions:
                if prev_pos >= pos or prev_pos < start_pos:
                    continue
                prev_idx = df.index[prev_pos]
                prev_low = float(df.at[prev_idx, "low"])

                diff = abs(curr_low - prev_low)
                if diff <= prev_low * self.tolerance:
                    df.at[idx, "equal_low"] = True
                    df.at[idx, "equal_low_price"] = prev_low
                    df.at[idx, "eql_origin_index"] = prev_idx
                    eql_count += 1
                    break

        logger.info(
            f"Equal Levels V5 Complete | "
            f"EQH={eqh_count} | "
            f"EQL={eql_count}"
        )
        return df
