"""
=========================================================
IBSMTS - Institutional Liquidity Sweep Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

A Liquidity Sweep occurs when price breaches a key liquidity level
(BSL/SSL/Swing High/Low/Equal High/Low) to grab stop orders, then
aggressively rejects and closes back within range.

V5 Causal Invariants:
- Only past closed liquidity levels (j < i) within the lookback window are used.
- Event is emitted strictly on the sweep confirmation candle i.
- Historical event rows remain immutable.
- Full index safety & schema validation.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("LIQUIDITY_SWEEP")


class LiquiditySweepDetector:
    """Advanced Smart Money Liquidity Sweep Engine V5."""

    def __init__(
        self,
        tolerance: float = 0.001,
        min_rejection_ratio: float = 0.30,
        min_strength: float = 0.0,
        lookback: int = 20,
    ):
        self.tolerance = float(tolerance)
        self.min_rejection_ratio = float(min_rejection_ratio)
        self.min_strength = float(min_strength)
        self.lookback = int(lookback)

    def _create_columns(self, df: pd.DataFrame) -> None:
        """Initialize all output columns with safe defaults."""
        df["buy_side_sweep"] = False
        df["sell_side_sweep"] = False
        df["liquidity_sweep"] = False
        df["sweep_type"] = ""
        df["sweep_direction"] = ""
        df["sweep_level"] = np.nan
        df["sweep_price"] = np.nan
        df["sweep_distance"] = 0.0
        df["sweep_strength"] = 0.0
        df["sweep_rejection"] = 0.0
        df["sweep_confirmed"] = False
        df["sweep_source"] = ""
        df["sweep_liquidity_type"] = ""
        df["sweep_bos_context"] = ""
        df["sweep_choch_context"] = ""

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect causal liquidity sweeps."""
        if df.empty:
            logger.warning("Empty dataframe received.")
            df = df.copy()
            self._create_columns(df)
            return df

        if not isinstance(df, pd.DataFrame):
            return df

        df = df.copy()

        required = ["high", "low", "close"]
        for column in required:
            if column not in df.columns:
                logger.error(f"Missing required column: {column}")
                self._create_columns(df)
                return df

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("LiquiditySweep Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        if not df.index.is_unique or not df.index.is_monotonic_increasing:
            logger.error("LiquiditySweep Invalid DataFrame: Index must be unique and sorted.")
            self._create_columns(df)
            return df

        self._create_columns(df)

        buy_sweeps = 0
        sell_sweeps = 0
        confirmed_buy = 0
        confirmed_sell = 0

        for i in range(len(df)):
            idx = df.index[i]

            high = float(df.at[idx, "high"])
            low = float(df.at[idx, "low"])
            close = float(df.at[idx, "close"])
            open_price = float(df.at[idx, "open"]) if "open" in df.columns else close

            candle_range = high - low
            if candle_range <= 0:
                continue

            buy_levels = self._get_buy_side_levels(df, i)
            sell_levels = self._get_sell_side_levels(df, i)

            # Buy-Side Sweep (Price grabs liquidity ABOVE highs)
            buy_result = self._detect_buy_side_sweep(
                high=high,
                close=close,
                open_price=open_price,
                candle_range=candle_range,
                levels=buy_levels,
            )

            if buy_result is not None:
                level, source, strength, rejection, distance = buy_result

                if strength >= self.min_strength and rejection >= self.min_rejection_ratio:
                    df.at[idx, "buy_side_sweep"] = True
                    df.at[idx, "liquidity_sweep"] = True
                    df.at[idx, "sweep_type"] = "Buy Side Liquidity Sweep"
                    df.at[idx, "sweep_direction"] = "BEARISH"
                    df.at[idx, "sweep_level"] = level
                    df.at[idx, "sweep_price"] = high
                    df.at[idx, "sweep_distance"] = distance
                    df.at[idx, "sweep_strength"] = strength
                    df.at[idx, "sweep_rejection"] = rejection
                    df.at[idx, "sweep_source"] = source
                    df.at[idx, "sweep_liquidity_type"] = "BSL"

                    confirmed = self._confirm_sweep(rejection, strength)
                    df.at[idx, "sweep_confirmed"] = confirmed

                    buy_sweeps += 1
                    if confirmed:
                        confirmed_sell += 1

            # Sell-Side Sweep (Price grabs liquidity BELOW lows)
            sell_result = self._detect_sell_side_sweep(
                low=low,
                close=close,
                open_price=open_price,
                candle_range=candle_range,
                levels=sell_levels,
            )

            if sell_result is not None:
                level, source, strength, rejection, distance = sell_result

                if strength >= self.min_strength and rejection >= self.min_rejection_ratio:
                    df.at[idx, "sell_side_sweep"] = True
                    df.at[idx, "liquidity_sweep"] = True
                    df.at[idx, "sweep_type"] = "Sell Side Liquidity Sweep"
                    df.at[idx, "sweep_direction"] = "BULLISH"
                    df.at[idx, "sweep_level"] = level
                    df.at[idx, "sweep_price"] = low
                    df.at[idx, "sweep_distance"] = distance
                    df.at[idx, "sweep_strength"] = strength
                    df.at[idx, "sweep_rejection"] = rejection
                    df.at[idx, "sweep_source"] = source
                    df.at[idx, "sweep_liquidity_type"] = "SSL"

                    confirmed = self._confirm_sweep(rejection, strength)
                    df.at[idx, "sweep_confirmed"] = confirmed

                    sell_sweeps += 1
                    if confirmed:
                        confirmed_buy += 1

            if "bos" in df.columns:
                bos = str(df.at[idx, "bos"])
                if bos:
                    df.at[idx, "sweep_bos_context"] = bos

            if "choch" in df.columns:
                choch = str(df.at[idx, "choch"])
                if choch:
                    df.at[idx, "sweep_choch_context"] = choch

        logger.info(
            f"Liquidity Sweep V5 Complete | "
            f"BSL Sweeps={buy_sweeps} | "
            f"SSL Sweeps={sell_sweeps} | "
            f"Total={buy_sweeps + sell_sweeps} | "
            f"Confirmed={confirmed_buy + confirmed_sell}"
        )
        return df

    def _get_buy_side_levels(self, df: pd.DataFrame, position: int) -> list[tuple[float, str]]:
        levels = []
        if position <= 0:
            return levels

        start = max(0, position - self.lookback)

        if "swing_high" in df.columns:
            for j in range(start, position):
                idx = df.index[j]
                if bool(df.at[idx, "swing_high"]):
                    levels.append((float(df.at[idx, "high"]), "Swing High"))

        if "equal_high" in df.columns:
            for j in range(start, position):
                idx = df.index[j]
                if bool(df.at[idx, "equal_high"]):
                    price = df.at[idx, "equal_high_price"] if "equal_high_price" in df.columns else None
                    if pd.notna(price):
                        levels.append((float(price), "Equal High"))

        if "buy_side_liquidity" in df.columns:
            for j in range(start, position):
                idx = df.index[j]
                if bool(df.at[idx, "buy_side_liquidity"]):
                    levels.append((float(df.at[idx, "high"]), "BSL"))

        # Fallback: historical local highs if no explicit flags present
        if not levels:
            for j in range(start, position):
                idx = df.index[j]
                levels.append((float(df.at[idx, "high"]), "High"))

        return self._unique_levels(levels)

    def _get_sell_side_levels(self, df: pd.DataFrame, position: int) -> list[tuple[float, str]]:
        levels = []
        if position <= 0:
            return levels

        start = max(0, position - self.lookback)

        if "swing_low" in df.columns:
            for j in range(start, position):
                idx = df.index[j]
                if bool(df.at[idx, "swing_low"]):
                    levels.append((float(df.at[idx, "low"]), "Swing Low"))

        if "equal_low" in df.columns:
            for j in range(start, position):
                idx = df.index[j]
                if bool(df.at[idx, "equal_low"]):
                    price = df.at[idx, "equal_low_price"] if "equal_low_price" in df.columns else None
                    if pd.notna(price):
                        levels.append((float(price), "Equal Low"))

        if "sell_side_liquidity" in df.columns:
            for j in range(start, position):
                idx = df.index[j]
                if bool(df.at[idx, "sell_side_liquidity"]):
                    levels.append((float(df.at[idx, "low"]), "SSL"))

        if not levels:
            for j in range(start, position):
                idx = df.index[j]
                levels.append((float(df.at[idx, "low"]), "Low"))

        return self._unique_levels(levels)

    def _unique_levels(self, levels: list[tuple[float, str]]) -> list[tuple[float, str]]:
        unique = []
        seen = set()
        for price, name in levels:
            rounded = round(price, 6)
            if rounded not in seen:
                seen.add(rounded)
                unique.append((price, name))
        return unique

    def _detect_buy_side_sweep(
        self,
        high: float,
        close: float,
        open_price: float,
        candle_range: float,
        levels: list[tuple[float, str]],
    ):
        for level, source in levels:
            if level <= 0:
                continue
            threshold = level * (1.0 + self.tolerance)
            if high >= threshold and close < level:
                rejection = (high - max(open_price, close)) / candle_range
                distance = high - level
                strength = min(100.0, max(0.0, rejection * 100.0))
                return level, source, strength, rejection, distance
        return None

    def _detect_sell_side_sweep(
        self,
        low: float,
        close: float,
        open_price: float,
        candle_range: float,
        levels: list[tuple[float, str]],
    ):
        for level, source in levels:
            if level <= 0:
                continue
            threshold = level * (1.0 - self.tolerance)
            if low <= threshold and close > level:
                rejection = (min(open_price, close) - low) / candle_range
                distance = level - low
                strength = min(100.0, max(0.0, rejection * 100.0))
                return level, source, strength, rejection, distance
        return None

    def _confirm_sweep(self, rejection: float, strength: float) -> bool:
        return rejection >= self.min_rejection_ratio and strength >= 40.0
