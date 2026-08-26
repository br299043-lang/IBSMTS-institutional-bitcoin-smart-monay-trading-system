"""
=========================================================
IBSMTS - Institutional Liquidity Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

Tracks Buy-Side Liquidity (BSL) and Sell-Side Liquidity (SSL) pools,
calculates causal forward mitigation, and identifies sweep interactions.

V5 Causal Invariants:
- Origin event rows remain immutable at emission time.
- Forward state lifecycle tracks active and swept states without historical mutation.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("LIQUIDITY")


class LiquidityDetector:
    """Advanced Smart Money Liquidity Engine V5."""

    def __init__(
        self,
        sweep_buffer: float = 0.0005,
        max_age: int = 500,
    ):
        self.sweep_buffer = float(sweep_buffer)
        self.max_age = int(max_age)

    def _create_columns(self, df: pd.DataFrame) -> None:
        df["buy_side_liquidity"] = False
        df["sell_side_liquidity"] = False
        df["liquidity_type"] = ""
        df["liquidity_price"] = np.nan
        df["liquidity_strength"] = 0.0
        df["liquidity_age"] = 0
        df["liquidity_status"] = ""
        df["buy_side_sweep"] = False
        df["sell_side_sweep"] = False
        df["sweep_direction"] = ""
        df["sweep_price"] = np.nan
        df["sweep_strength"] = 0.0
        df["liquidity_reclaimed"] = False

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            logger.warning("Empty dataframe received.")
            df = df.copy()
            self._create_columns(df)
            return df

        if not isinstance(df, pd.DataFrame):
            return df

        df = df.copy()

        required = ["high", "low", "close", "swing_high", "swing_low"]
        for col in required:
            if col not in df.columns:
                logger.error(f"Missing column: {col}")
                self._create_columns(df)
                return df

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("Liquidity Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        if not df.index.is_unique or not df.index.is_monotonic_increasing:
            logger.error("Liquidity Invalid DataFrame: Index must be unique and sorted.")
            self._create_columns(df)
            return df

        self._create_columns(df)

        bsl_count = 0
        ssl_count = 0

        # Register liquidity origins
        for i in range(len(df)):
            idx = df.index[i]
            high = float(df.at[idx, "high"])
            low = float(df.at[idx, "low"])

            if bool(df.at[idx, "swing_high"]):
                df.at[idx, "buy_side_liquidity"] = True
                df.at[idx, "liquidity_type"] = "BSL"
                df.at[idx, "liquidity_price"] = high
                df.at[idx, "liquidity_strength"] = 50.0
                df.at[idx, "liquidity_status"] = "ACTIVE"
                bsl_count += 1

            if bool(df.at[idx, "swing_low"]):
                if not df.at[idx, "liquidity_type"]:
                    df.at[idx, "liquidity_type"] = "SSL"
                df.at[idx, "sell_side_liquidity"] = True
                if pd.isna(df.at[idx, "liquidity_price"]):
                    df.at[idx, "liquidity_price"] = low
                df.at[idx, "liquidity_strength"] = 50.0
                df.at[idx, "liquidity_status"] = "ACTIVE"
                ssl_count += 1

        # Causal forward sweep detection
        buy_sweeps, sell_sweeps = self._detect_sweeps_causal(df)

        logger.info(
            f"Liquidity V5 Complete | "
            f"BSL={bsl_count} | "
            f"SSL={ssl_count} | "
            f"Buy Sweeps={buy_sweeps} | "
            f"Sell Sweeps={sell_sweeps}"
        )
        return df

    def _detect_sweeps_causal(self, df: pd.DataFrame) -> tuple[int, int]:
        buy_sweeps = 0
        sell_sweeps = 0

        # Collect liquidity levels
        levels: list[dict[str, object]] = []
        for pos, idx in enumerate(df.index):
            if bool(df.at[idx, "buy_side_liquidity"]):
                levels.append({
                    "pos": pos,
                    "idx": idx,
                    "type": "BSL",
                    "price": float(df.at[idx, "liquidity_price"]),
                    "swept": False,
                })
            if bool(df.at[idx, "sell_side_liquidity"]):
                levels.append({
                    "pos": pos,
                    "idx": idx,
                    "type": "SSL",
                    "price": float(df.at[idx, "liquidity_price"]),
                    "swept": False,
                })

        for current_pos, current_idx in enumerate(df.index):
            curr_high = float(df.at[current_idx, "high"])
            curr_low = float(df.at[current_idx, "low"])
            curr_close = float(df.at[current_idx, "close"])

            for lvl in levels:
                if current_pos <= lvl["pos"] or lvl["swept"]:
                    continue

                price = float(lvl["price"])
                buffer = price * self.sweep_buffer

                if lvl["type"] == "BSL" and curr_high >= price + buffer and curr_close < price:
                    df.at[current_idx, "buy_side_sweep"] = True
                    df.at[current_idx, "sweep_direction"] = "BEARISH"
                    df.at[current_idx, "sweep_price"] = curr_high
                    df.at[current_idx, "sweep_strength"] = 75.0
                    lvl["swept"] = True
                    buy_sweeps += 1

                elif lvl["type"] == "SSL" and curr_low <= price - buffer and curr_close > price:
                    df.at[current_idx, "sell_side_sweep"] = True
                    df.at[current_idx, "sweep_direction"] = "BULLISH"
                    df.at[current_idx, "sweep_price"] = curr_low
                    df.at[current_idx, "sweep_strength"] = 75.0
                    lvl["swept"] = True
                    sell_sweeps += 1

        return buy_sweeps, sell_sweeps
