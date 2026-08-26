"""
=========================================================
IBSMTS - Institutional Change of Character Engine
Version: 5.0 (Full Institutional Suite)
=========================================================
"""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("CHOCH")


class ChangeOfCharacter:
    """Causal Change of Character engine V5."""

    def __init__(
        self,
        min_reversal_percent: float = 0.0,
        require_close_confirmation: bool = True,
        volume_threshold: float = 1.2,
    ):
        self.min_reversal_percent = max(0.0, min_reversal_percent)
        self.require_close_confirmation = require_close_confirmation
        self.volume_threshold = float(volume_threshold)

    def _create_columns(self, df: pd.DataFrame) -> None:
        df["choch"] = ""
        df["choch_direction"] = ""
        df["choch_price"] = np.nan
        df["choch_level"] = np.nan
        df["choch_strength"] = 0.0
        df["choch_confirmed"] = False
        df["choch_type"] = ""
        df["previous_trend"] = ""
        df["new_trend"] = ""
        df["reversal_signal"] = ""
        df["last_choch"] = ""
        df["last_choch_direction"] = ""
        df["choch_origin_index"] = None
        df["choch_swing_confirmation_index"] = None
        df["choch_event_index"] = None
        df["choch_swing_type"] = ""
        df["choch_volume_confirmed"] = False
        df["choch_displacement_confirmed"] = False
        df["choch_quality_score"] = 0.0

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            logger.warning("Empty dataframe received.")
            df = df.copy()
            self._create_columns(df)
            return df

        df = df.copy()

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("CHoCH Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        self._create_columns(df)

        required_dependencies = ("trend", "structure", "bos", "bos_direction")
        missing = [col for col in required_dependencies if col not in df.columns]
        if missing:
            logger.error(f"CHoCH requires confirmed dependencies: {missing}")
            return df

        bullish_count = 0
        bearish_count = 0
        last_choch_text = ""
        last_choch_dir = ""
        last_emitted_direction = ""

        for position in range(len(df)):
            idx = df.index[position]
            current_bos = str(df.at[idx, "bos"])
            current_direction = str(df.at[idx, "bos_direction"])
            previous_trend = self._prior_trend(df, position)

            df.at[idx, "last_choch"] = last_choch_text
            df.at[idx, "last_choch_direction"] = last_choch_dir

            if not current_bos or current_direction not in ("Bullish", "Bearish"):
                continue

            expected_prior = "Bearish" if current_direction == "Bullish" else "Bullish"
            if previous_trend != expected_prior:
                continue

            if last_emitted_direction == current_direction:
                continue

            level_price = float(df.at[idx, "bos_level"]) if "bos_level" in df.columns and pd.notna(df.at[idx, "bos_level"]) else float(df.at[idx, "close"])
            event_price = float(df.at[idx, "bos_price"]) if "bos_price" in df.columns and pd.notna(df.at[idx, "bos_price"]) else float(df.at[idx, "close"])
            origin_idx = df.at[idx, "bos_origin_index"] if "bos_origin_index" in df.columns else idx
            swing_conf_idx = df.at[idx, "bos_swing_confirmation_index"] if "bos_swing_confirmation_index" in df.columns else idx

            is_bullish = current_direction == "Bullish"
            df.at[idx, "choch"] = "Bullish CHoCH" if is_bullish else "Bearish CHoCH"
            df.at[idx, "choch_direction"] = current_direction
            df.at[idx, "choch_price"] = event_price
            df.at[idx, "choch_level"] = level_price
            df.at[idx, "choch_strength"] = self._break_strength(event_price, level_price)
            df.at[idx, "choch_confirmed"] = True
            df.at[idx, "choch_type"] = "MAJOR"
            df.at[idx, "previous_trend"] = previous_trend
            df.at[idx, "new_trend"] = current_direction
            df.at[idx, "reversal_signal"] = "BUY" if is_bullish else "SELL"
            df.at[idx, "choch_origin_index"] = origin_idx
            df.at[idx, "choch_swing_confirmation_index"] = swing_conf_idx
            df.at[idx, "choch_event_index"] = idx
            df.at[idx, "choch_swing_type"] = "HIGH" if is_bullish else "LOW"

            last_choch_text = str(df.at[idx, "choch"])
            last_choch_dir = current_direction
            last_emitted_direction = current_direction

            df.at[idx, "last_choch"] = last_choch_text
            df.at[idx, "last_choch_direction"] = last_choch_dir

            if is_bullish:
                bullish_count += 1
            else:
                bearish_count += 1

        logger.info(f"CHoCH V5 Complete | Bullish={bullish_count} | Bearish={bearish_count}")
        return df

    @staticmethod
    def _break_strength(price: float, level: float) -> float:
        if level == 0:
            return 0.0
        return round((abs(price - level) / abs(level)) * 100, 4)

    @staticmethod
    def _prior_trend(df: pd.DataFrame, position: int) -> str:
        if position == 0:
            return ""
        if "trend" in df.columns:
            t = df.iloc[position - 1]["trend"]
            if t in ("Bullish", "Bearish"):
                return str(t)
        if "structure" in df.columns:
            s = df.iloc[position - 1]["structure"]
            if s in ("HH", "HL"):
                return "Bullish"
            if s in ("LH", "LL"):
                return "Bearish"
        return ""

    def reversal_quality(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        df["reversal_quality"] = df["choch_strength"].clip(lower=0, upper=100)
        return df

    def internal_choch(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        df["is_internal_choch"] = df["choch_type"] == "MINOR"
        return df

    def external_choch(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        df["is_external_choch"] = df["choch_type"] == "MAJOR"
        return df

    def volume_confirmation(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        return df[df["choch_volume_confirmed"]].copy()

    def displacement_confirmation(self, df: pd.DataFrame) -> pd.DataFrame:
        df = self.detect(df)
        return df[df["choch_displacement_confirmed"]].copy()
