"""
=========================================================
IBSMTS - Institutional Stop Hunt Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

Detects Stop Hunt price action manipulation following confirmed liquidity sweeps.

V5 Causal Invariants:
- Evaluates confirmation strictly on the current closed candle.
- Full schema validation & backward compatibility.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("STOP_HUNT")


class StopHuntDetector:
    """Advanced Smart Money Stop Hunt Engine V5."""

    def __init__(
        self,
        rejection_ratio: float = 0.60,
        minimum_strength: float = 60.0,
        minimum_body_ratio: float = 0.15,
        minimum_range: float = 0.0,
    ):
        self.rejection_ratio = float(rejection_ratio)
        self.minimum_strength = float(minimum_strength)
        self.minimum_body_ratio = float(minimum_body_ratio)
        self.minimum_range = float(minimum_range)

    def _create_columns(self, df: pd.DataFrame) -> None:
        df["stop_hunt"] = False
        df["stop_hunt_type"] = ""
        df["stop_hunt_direction"] = ""
        df["stop_hunt_strength"] = 0.0
        df["stop_hunt_quality"] = ""
        df["stop_hunt_confirmed"] = False
        df["stop_hunt_rejection"] = 0.0
        df["stop_hunt_body_ratio"] = 0.0
        df["stop_hunt_wick_ratio"] = 0.0

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            logger.warning("Empty dataframe received.")
            df = df.copy()
            self._create_columns(df)
            return df

        if not isinstance(df, pd.DataFrame):
            return df

        df = df.copy()

        required = ["open", "high", "low", "close"]
        for col in required:
            if col not in df.columns:
                logger.error(f"Missing column: {col}")
                self._create_columns(df)
                return df

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("StopHunt Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        self._create_columns(df)

        hunts = 0

        for i in range(len(df)):
            idx = df.index[i]
            high = float(df.at[idx, "high"])
            low = float(df.at[idx, "low"])
            open_p = float(df.at[idx, "open"])
            close = float(df.at[idx, "close"])

            candle_range = high - low
            if candle_range <= 0 or candle_range < self.minimum_range:
                continue

            body = abs(close - open_p)
            body_ratio = body / candle_range

            buy_sweep = bool(df.at[idx, "buy_side_sweep"]) if "buy_side_sweep" in df.columns else False
            sell_sweep = bool(df.at[idx, "sell_side_sweep"]) if "sell_side_sweep" in df.columns else False

            # Sell-Side Stop Hunt (Price swept SSL, strong rejection wick up)
            if sell_sweep or (close > open_p and (min(open_p, close) - low) / candle_range >= self.rejection_ratio):
                lower_wick = min(open_p, close) - low
                rejection = lower_wick / candle_range

                if rejection >= self.rejection_ratio:
                    strength = min(100.0, rejection * 100.0)
                    if strength >= self.minimum_strength:
                        df.at[idx, "stop_hunt"] = True
                        df.at[idx, "stop_hunt_type"] = "Sell Side"
                        df.at[idx, "stop_hunt_direction"] = "BULLISH"
                        df.at[idx, "stop_hunt_strength"] = round(strength, 2)
                        df.at[idx, "stop_hunt_quality"] = "High" if strength >= 80 else "Medium"
                        df.at[idx, "stop_hunt_confirmed"] = True
                        df.at[idx, "stop_hunt_rejection"] = round(rejection, 2)
                        df.at[idx, "stop_hunt_body_ratio"] = round(body_ratio, 2)
                        df.at[idx, "stop_hunt_wick_ratio"] = round(lower_wick / candle_range, 2)
                        hunts += 1

            # Buy-Side Stop Hunt (Price swept BSL, strong rejection wick down)
            elif buy_sweep or (close < open_p and (high - max(open_p, close)) / candle_range >= self.rejection_ratio):
                upper_wick = high - max(open_p, close)
                rejection = upper_wick / candle_range

                if rejection >= self.rejection_ratio:
                    strength = min(100.0, rejection * 100.0)
                    if strength >= self.minimum_strength:
                        df.at[idx, "stop_hunt"] = True
                        df.at[idx, "stop_hunt_type"] = "Buy Side"
                        df.at[idx, "stop_hunt_direction"] = "BEARISH"
                        df.at[idx, "stop_hunt_strength"] = round(strength, 2)
                        df.at[idx, "stop_hunt_quality"] = "High" if strength >= 80 else "Medium"
                        df.at[idx, "stop_hunt_confirmed"] = True
                        df.at[idx, "stop_hunt_rejection"] = round(rejection, 2)
                        df.at[idx, "stop_hunt_body_ratio"] = round(body_ratio, 2)
                        df.at[idx, "stop_hunt_wick_ratio"] = round(upper_wick / candle_range, 2)
                        hunts += 1

        logger.info(f"Stop Hunt V5 Complete | Hunts={hunts}")
        return df
