"""
=========================================================
IBSMTS - Institutional Break of Structure Engine
Version: 5.0 (Full Institutional Suite)
=========================================================
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("BOS")


@dataclass(frozen=True)
class _ConfirmedSwingLevel:
    price: float
    origin_index: Any
    confirmation_index: Any


class BreakOfStructure:
    """Causal Break of Structure engine V5."""

    def __init__(
        self,
        min_break_percent: float = 0.0,
        close_confirmation: bool = True,
        volume_threshold: float = 1.2,
    ):
        self.min_break_percent = max(0.0, min_break_percent)
        self.close_confirmation = close_confirmation
        self.volume_threshold = float(volume_threshold)

    def _create_columns(self, df: pd.DataFrame) -> None:
        df["bos"] = ""
        df["bos_direction"] = ""
        df["bos_price"] = np.nan
        df["bos_level"] = np.nan
        df["bos_strength"] = 0.0
        df["bos_confirmed"] = False
        df["bos_type"] = ""
        df["last_bos"] = ""
        df["last_bos_direction"] = ""
        df["bos_origin_index"] = None
        df["bos_swing_confirmation_index"] = None
        df["bos_event_index"] = None
        df["bos_swing_type"] = ""
        df["bos_volume_confirmed"] = False
        df["bos_displacement_confirmed"] = False
        df["bos_quality_score"] = 0.0

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            logger.warning("Empty dataframe received.")
            df = df.copy()
            self._create_columns(df)
            return df

        df = df.copy()

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("BOS Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        self._create_columns(df)

        missing_swings = [
            column for column in ("swing_high", "swing_low", "swing_high_price", "swing_low_price")
            if column not in df.columns
        ]
        if missing_swings:
            logger.error("BOS requires confirmed SwingDetector output: " + ", ".join(missing_swings))
            return df

        swing_validation_error = self._validate_swing_columns(df)
        if swing_validation_error:
            logger.error("BOS Invalid Swing Data: " + swing_validation_error)
            return df

        bullish_count = 0
        bearish_count = 0
        last_swing_high: _ConfirmedSwingLevel | None = None
        last_swing_low: _ConfirmedSwingLevel | None = None
        high_level_broken = False
        low_level_broken = False
        last_bos_text = ""
        last_bos_dir = ""

        for position, idx in enumerate(df.index):
            if bool(df.at[idx, "swing_high"]):
                last_swing_high = self._level_from_swing(
                    df, idx, "swing_high_price", "swing_high_origin"
                )
                high_level_broken = False

            if bool(df.at[idx, "swing_low"]):
                last_swing_low = self._level_from_swing(
                    df, idx, "swing_low_price", "swing_low_origin"
                )
                low_level_broken = False

            high = float(df.at[idx, "high"])
            low = float(df.at[idx, "low"])
            close = float(df.at[idx, "close"])
            open_p = float(df.at[idx, "open"])

            df.at[idx, "last_bos"] = last_bos_text
            df.at[idx, "last_bos_direction"] = last_bos_dir

            # Bullish BOS Check
            if last_swing_high is not None and not high_level_broken:
                target_level = last_swing_high.price
                break_threshold = target_level * (1.0 + (self.min_break_percent / 100.0))
                is_broken = self._bullish_break_confirmed(close, break_threshold)

                if is_broken:
                    high_level_broken = True
                    bos_type = self._get_bos_type(self._prior_trend(df, position), "Bullish")
                    self._record_bos(
                        df, idx, "Bullish", close, last_swing_high, bos_type, position, open_p, high, low
                    )
                    last_bos_text = "Bullish BOS"
                    last_bos_dir = "Bullish"
                    df.at[idx, "last_bos"] = last_bos_text
                    df.at[idx, "last_bos_direction"] = last_bos_dir
                    bullish_count += 1
                    continue

            # Bearish BOS Check
            if last_swing_low is not None and not low_level_broken:
                target_level = last_swing_low.price
                break_threshold = target_level * (1.0 - (self.min_break_percent / 100.0))
                is_broken = self._bearish_break_confirmed(close, break_threshold)

                if is_broken:
                    low_level_broken = True
                    bos_type = self._get_bos_type(self._prior_trend(df, position), "Bearish")
                    self._record_bos(
                        df, idx, "Bearish", close, last_swing_low, bos_type, position, open_p, high, low
                    )
                    last_bos_text = "Bearish BOS"
                    last_bos_dir = "Bearish"
                    df.at[idx, "last_bos"] = last_bos_text
                    df.at[idx, "last_bos_direction"] = last_bos_dir
                    bearish_count += 1

        logger.info(f"BOS V5 Complete | Bullish={bullish_count} | Bearish={bearish_count}")
        return df

    def _record_bos(
        self,
        df: pd.DataFrame,
        event_index: Any,
        direction: str,
        price: float,
        level: _ConfirmedSwingLevel,
        bos_type: str,
        position: int,
        open_p: float,
        high: float,
        low: float,
    ) -> None:
        is_bullish = direction == "Bullish"
        df.at[event_index, "bos"] = "Bullish BOS" if is_bullish else "Bearish BOS"
        df.at[event_index, "bos_direction"] = direction
        df.at[event_index, "bos_price"] = price
        df.at[event_index, "bos_level"] = level.price
        strength = self._break_strength(price, level.price)
        df.at[event_index, "bos_strength"] = strength
        df.at[event_index, "bos_confirmed"] = True
        df.at[event_index, "bos_type"] = bos_type
        df.at[event_index, "bos_origin_index"] = level.origin_index
        df.at[event_index, "bos_swing_confirmation_index"] = level.confirmation_index
        df.at[event_index, "bos_event_index"] = event_index
        df.at[event_index, "bos_swing_type"] = "HIGH" if is_bullish else "LOW"

        # Volume Confirmation
        vol_conf = False
        if "volume" in df.columns:
            curr_vol = float(df.at[event_index, "volume"])
            start_p = max(0, position - 20)
            avg_vol = float(df.iloc[start_p:position + 1]["volume"].mean())
            if avg_vol > 0 and curr_vol >= avg_vol * self.volume_threshold:
                vol_conf = True
        df.at[event_index, "bos_volume_confirmed"] = vol_conf

        # Displacement Confirmation
        candle_range = high - low
        body = abs(price - open_p)
        disp_conf = (body / candle_range >= 0.60) if candle_range > 0 else False
        df.at[event_index, "bos_displacement_confirmed"] = disp_conf

        # Composite Quality Score
        quality = min(100.0, strength * 20.0 + (30.0 if vol_conf else 0.0) + (30.0 if disp_conf else 0.0) + 20.0)
        df.at[event_index, "bos_quality_score"] = round(quality, 2)

    def _validate_swing_columns(self, df: pd.DataFrame) -> str | None:
        for flag_col, price_col in (("swing_high", "swing_high_price"), ("swing_low", "swing_low_price")):
            if flag_col in df.columns and price_col in df.columns:
                active_rows = df[df[flag_col].fillna(False).astype(bool)]
                for idx in active_rows.index:
                    val = df.at[idx, price_col]
                    if pd.isna(val):
                        return f"Missing numeric price in {price_col} at index {idx}"
                    try:
                        float(val)
                    except (ValueError, TypeError):
                        return f"Invalid numeric price in {price_col} at index {idx}"
        return None

    def _level_from_swing(
        self,
        df: pd.DataFrame,
        confirmation_index: Any,
        price_column: str,
        origin_column: str,
    ) -> _ConfirmedSwingLevel:
        origin_index = (
            df.at[confirmation_index, origin_column]
            if origin_column in df.columns and pd.notna(df.at[confirmation_index, origin_column])
            else confirmation_index
        )
        return _ConfirmedSwingLevel(
            price=float(df.at[confirmation_index, price_column]),
            origin_index=origin_index,
            confirmation_index=confirmation_index,
        )

    def _bullish_break_confirmed(self, close: float, level: float) -> bool:
        return close > level

    def _bearish_break_confirmed(self, close: float, level: float) -> bool:
        return close < level

    @staticmethod
    def _break_strength(price: float, level: float) -> float:
        if level == 0:
            return 0.0
        return round((abs(price - level) / abs(level)) * 100, 4)

    @staticmethod
    def _prior_trend(df: pd.DataFrame, position: int) -> str:
        if position == 0 or "trend" not in df.columns:
            return ""
        value = df.iloc[position - 1]["trend"]
        return str(value) if value in ("Bullish", "Bearish") else ""

    @staticmethod
    def _get_bos_type(previous_trend: str, direction: str) -> str:
        if previous_trend == direction:
            return "CONTINUATION"
        if previous_trend and previous_trend != direction:
            return "REVERSAL"
        return "STRUCTURAL"

    def internal_bos(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        df["is_internal_bos"] = df["bos_type"] == "STRUCTURAL"
        return df

    def external_bos(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        df["is_external_bos"] = df["bos_type"] == "CONTINUATION"
        return df

    def volume_bos(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        return df[df["bos_volume_confirmed"]].copy()

    def displacement_bos(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        return df[df["bos_displacement_confirmed"]].copy()
