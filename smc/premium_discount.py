"""
=========================================================
IBSMTS - Institutional Premium / Discount Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

Identifies Premium, Discount, and Equilibrium zones relative to rolling dealing range.

V5 Causal Invariants:
- Uses rolling causal window up to candle i (no lookahead).
- Schema validation & index safety.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("PREMIUM_DISCOUNT")


class PremiumDiscountDetector:
    """Institutional Premium / Discount Engine V5."""

    def __init__(self, lookback: int = 50):
        self.lookback = int(lookback)

    def _create_columns(self, df: pd.DataFrame) -> None:
        df["range_high"] = np.nan
        df["range_low"] = np.nan
        df["equilibrium"] = np.nan
        df["premium_zone"] = False
        df["discount_zone"] = False
        df["equilibrium_zone"] = False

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
            logger.error("PremiumDiscount Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        self._create_columns(df)

        premium = 0
        discount = 0
        equilibrium = 0

        for i in range(len(df)):
            idx = df.index[i]
            start_i = max(0, i - self.lookback + 1)
            window = df.iloc[start_i : i + 1]

            range_high = float(window["high"].max())
            range_low = float(window["low"].min())
            eq = (range_high + range_low) / 2.0

            close = float(df.at[idx, "close"])

            df.at[idx, "range_high"] = range_high
            df.at[idx, "range_low"] = range_low
            df.at[idx, "equilibrium"] = eq

            tolerance = (range_high - range_low) * 0.01 if range_high > range_low else 0.0

            if close > eq + tolerance:
                df.at[idx, "premium_zone"] = True
                premium += 1
            elif close < eq - tolerance:
                df.at[idx, "discount_zone"] = True
                discount += 1
            else:
                df.at[idx, "equilibrium_zone"] = True
                equilibrium += 1

        logger.info(
            f"Premium/Discount V5 Complete | "
            f"Premium={premium} | "
            f"Discount={discount} | "
            f"EQ={equilibrium}"
        )
        return df
