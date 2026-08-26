"""
=========================================================
IBSMTS - Institutional Signal Generator
Version: 5.0
=========================================================

Generates BUY / SELL / WAIT signals from Confluence Engine output.

V5 Changes:
- Fully vectorized (no row-by-row Python loops)
- Learnable thresholds via load_learned_thresholds()
- Reads market_bias column (fixed from trade_bias bug)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger("SIGNAL")

_DEFAULT_BUY_THRESHOLD: float = 70.0
_DEFAULT_SELL_THRESHOLD: float = 70.0


class SignalGenerator:
    """
    Institutional Signal Generator V5.

    Generates BUY / SELL / WAIT signals using vectorized operations.
    Thresholds can be loaded from AdaptiveLearner output (learned_params.json)
    for continuous improvement.
    """

    def __init__(
        self,
        buy_threshold: float = _DEFAULT_BUY_THRESHOLD,
        sell_threshold: float = _DEFAULT_SELL_THRESHOLD,
    ) -> None:
        """
        Initialise Signal Generator.

        Parameters
        ----------
        buy_threshold : float
            Minimum confluence score to emit a BUY signal (0–100).
        sell_threshold : float
            Minimum confluence score to emit a SELL signal (0–100).
        """
        self.buy_threshold = float(buy_threshold)
        self.sell_threshold = float(sell_threshold)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate BUY / SELL / WAIT signals from confluence output.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame containing ``confluence_score`` and ``market_bias``
            columns (output of ConfluenceEngine.detect).

        Returns
        -------
        pd.DataFrame
            Copy of df with added columns:
            ``signal``, ``signal_confidence``, ``entry_type``.
        """
        try:
            if df.empty:
                logger.warning("Empty DataFrame received.")
                return df

            required = {"confluence_score", "market_bias"}
            missing = required - set(df.columns)
            if missing:
                logger.error(
                    "SignalGenerator missing required columns: %s", missing
                )
                df = df.copy()
                df["signal"] = "WAIT"
                df["signal_confidence"] = 0
                df["entry_type"] = "None"
                return df

            df = df.copy()

            score: pd.Series = df["confluence_score"].fillna(0).astype(float)
            bias: pd.Series = df["market_bias"].fillna("Neutral").astype(str)

            # ----------------------------------------------------------
            # Vectorized signal assignment
            # ----------------------------------------------------------
            is_bullish = bias.eq("Bullish")
            is_bearish = bias.eq("Bearish")
            buy_cond = is_bullish & (score >= self.buy_threshold)
            sell_cond = is_bearish & (score >= self.sell_threshold)

            df["signal"] = np.select(
                [buy_cond, sell_cond],
                ["BUY", "SELL"],
                default="WAIT",
            )
            df["signal_confidence"] = np.where(
                buy_cond | sell_cond, score, 0
            )

            # entry_type: Aggressive (score >= 90), Conservative otherwise
            df["entry_type"] = np.select(
                [
                    (buy_cond | sell_cond) & (score >= 90),
                    buy_cond | sell_cond,
                ],
                ["Aggressive", "Conservative"],
                default="None",
            )

            buy_count = int(buy_cond.sum())
            sell_count = int(sell_cond.sum())

            logger.info(
                "Signal Generator Complete | BUY=%d SELL=%d WAIT=%d",
                buy_count,
                sell_count,
                len(df) - buy_count - sell_count,
            )
            return df

        except Exception:
            logger.exception("SignalGenerator.generate failed.")
            return df

    def load_learned_thresholds(self, path: str | Path) -> None:
        """
        Load optimised thresholds from AdaptiveLearner output file.

        Parameters
        ----------
        path : str or Path
            Path to ``learned_params.json`` produced by AdaptiveLearner.
        """
        try:
            params: dict[str, Any] = json.loads(Path(path).read_text())
            self.buy_threshold = float(
                params.get("buy_threshold", self.buy_threshold)
            )
            self.sell_threshold = float(
                params.get("sell_threshold", self.sell_threshold)
            )
            logger.info(
                "Loaded learned thresholds | BUY=%.1f SELL=%.1f",
                self.buy_threshold,
                self.sell_threshold,
            )
        except FileNotFoundError:
            logger.warning("Learned params file not found: %s", path)
        except Exception:
            logger.exception(
                "Failed to load learned thresholds from %s.", path
            )

    def save_thresholds(self, path: str | Path) -> None:
        """
        Persist current thresholds to JSON.

        Parameters
        ----------
        path : str or Path
            Destination file path.
        """
        try:
            data = {
                "buy_threshold": self.buy_threshold,
                "sell_threshold": self.sell_threshold,
            }
            Path(path).write_text(json.dumps(data, indent=2))
            logger.info("Thresholds saved to %s.", path)
        except Exception:
            logger.exception("Failed to save thresholds to %s.", path)