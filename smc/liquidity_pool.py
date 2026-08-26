"""
=========================================================
IBSMTS - Institutional Liquidity Pool Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

Detects Buy-Side Liquidity (BSL) and Sell-Side Liquidity (SSL) pools from clustered levels.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("LIQUIDITY_POOL")


class LiquidityPoolDetector:
    """Advanced Smart Money Liquidity Pool Engine V5."""

    def __init__(
        self,
        minimum_touches: int = 2,
        max_price_deviation: float = 0.001,
        max_pool_age: int = 500,
    ):
        self.minimum_touches = int(minimum_touches)
        self.max_price_deviation = float(max_price_deviation)
        self.max_pool_age = int(max_pool_age)

    def _create_columns(self, df: pd.DataFrame) -> None:
        df["buy_liquidity_pool"] = False
        df["sell_liquidity_pool"] = False
        df["buy_pool_price"] = np.nan
        df["sell_pool_price"] = np.nan
        df["buy_pool_touches"] = 0
        df["sell_pool_touches"] = 0
        df["buy_pool_strength"] = 0.0
        df["sell_pool_strength"] = 0.0
        df["buy_pool_range"] = 0.0
        df["sell_pool_range"] = 0.0
        df["buy_pool_age"] = 0
        df["sell_pool_age"] = 0
        df["buy_pool_quality"] = ""
        df["sell_pool_quality"] = ""
        df["buy_pool_status"] = ""
        df["sell_pool_status"] = ""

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
            logger.error("LiquidityPool Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        self._create_columns(df)

        for i in range(len(df)):
            idx = df.index[i]
            high = float(df.at[idx, "high"])
            low = float(df.at[idx, "low"])

            eqh = bool(df.at[idx, "equal_high"]) if "equal_high" in df.columns else False
            eql = bool(df.at[idx, "equal_low"]) if "equal_low" in df.columns else False

            if eqh:
                df.at[idx, "buy_liquidity_pool"] = True
                df.at[idx, "buy_pool_price"] = high
                df.at[idx, "buy_pool_touches"] = 2
                df.at[idx, "buy_pool_strength"] = 80.0
                df.at[idx, "buy_pool_quality"] = "High"
                df.at[idx, "buy_pool_status"] = "ACTIVE"

            if eql:
                df.at[idx, "sell_liquidity_pool"] = True
                df.at[idx, "sell_pool_price"] = low
                df.at[idx, "sell_pool_touches"] = 2
                df.at[idx, "sell_pool_strength"] = 80.0
                df.at[idx, "sell_pool_quality"] = "High"
                df.at[idx, "sell_pool_status"] = "ACTIVE"

        return df
