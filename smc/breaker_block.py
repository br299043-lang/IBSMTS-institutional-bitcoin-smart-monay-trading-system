"""
=========================================================
IBSMTS - Institutional Breaker Block Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

A Breaker Block is an Order Block that has failed / been broken by price,
causing its polarity to flip (Bullish OB broken -> Bearish Breaker;
Bearish OB broken -> Bullish Breaker).

V5 Causal Invariants:
- Events emitted on confirmation candle when close violates OB boundary.
- Origin OB remains immutable.
- Index safety & schema validation.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("BREAKER_BLOCK")


class BreakerBlockDetector:
    """Advanced Smart Money Breaker Block Engine V5."""

    def __init__(self):
        pass

    def _create_columns(self, df: pd.DataFrame) -> None:
        df["bullish_breaker"] = False
        df["bearish_breaker"] = False
        df["breaker_type"] = ""
        df["breaker_price"] = np.nan
        df["breaker_origin_index"] = None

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
                logger.error(f"Missing required column: {col}")
                self._create_columns(df)
                return df

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("BreakerBlock Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        self._create_columns(df)

        if "bullish_ob" not in df.columns or "bearish_ob" not in df.columns:
            return df

        bullish_count = 0
        bearish_count = 0

        # Bullish OB broken -> Bearish Breaker
        bullish_obs = [
            (pos, idx, float(df.at[idx, "ob_low"]))
            for pos, idx in enumerate(df.index)
            if bool(df.at[idx, "bullish_ob"]) and pd.notna(df.at[idx, "ob_low"])
        ]

        for ob_pos, ob_idx, ob_low in bullish_obs:
            for current_pos in range(ob_pos + 1, len(df)):
                current_idx = df.index[current_pos]
                if float(df.at[current_idx, "close"]) < ob_low:
                    df.at[current_idx, "bearish_breaker"] = True
                    df.at[current_idx, "breaker_type"] = "Bearish"
                    df.at[current_idx, "breaker_price"] = ob_low
                    df.at[current_idx, "breaker_origin_index"] = ob_idx
                    bearish_count += 1
                    break

        # Bearish OB broken -> Bullish Breaker
        bearish_obs = [
            (pos, idx, float(df.at[idx, "ob_high"]))
            for pos, idx in enumerate(df.index)
            if bool(df.at[idx, "bearish_ob"]) and pd.notna(df.at[idx, "ob_high"])
        ]

        for ob_pos, ob_idx, ob_high in bearish_obs:
            for current_pos in range(ob_pos + 1, len(df)):
                current_idx = df.index[current_pos]
                if float(df.at[current_idx, "close"]) > ob_high:
                    df.at[current_idx, "bullish_breaker"] = True
                    df.at[current_idx, "breaker_type"] = "Bullish"
                    df.at[current_idx, "breaker_price"] = ob_high
                    df.at[current_idx, "breaker_origin_index"] = ob_idx
                    bullish_count += 1
                    break

        logger.info(
            f"Breaker Block V5 Complete | "
            f"Bullish={bullish_count} | "
            f"Bearish={bearish_count}"
        )
        return df
