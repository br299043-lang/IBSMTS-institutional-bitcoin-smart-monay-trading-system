"""
=========================================================
IBSMTS - Institutional Confluence Engine
Version: 5.0
=========================================================
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger("CONFLUENCE")

_WEIGHTS = {
    "bos": 15,
    "choch": 15,
    "bullish_ob": 12,
    "bearish_ob": 12,
    "bullish_fvg": 10,
    "bearish_fvg": 10,
    "buy_side_sweep": 10,
    "sell_side_sweep": 10,
    "discount_zone": 8,
    "premium_zone": 8,
    "swing_high": 5,
    "swing_low": 5,
}


class ConfluenceEngine:
    """Institutional Confluence Engine (Vectorized V5).

    Scores each candle across all SMC factors to produce a
    confluence_score (0-100), market_bias, and signal_strength.
    """

    def __init__(self, max_score: int = 100) -> None:
        self.max_score = max_score

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """Score each candle for SMC confluence.

        Parameters
        ----------
        df : pd.DataFrame
            Full SMC-annotated DataFrame (output of SMC pipeline).

        Returns
        -------
        pd.DataFrame
            Copy with added: confluence_score, market_bias, signal_strength.
        """
        if df.empty:
            logger.warning("Empty DataFrame received.")
            return df

        df = df.copy()
        cols = set(df.columns)
        score = pd.Series(0.0, index=df.index)

        if "bos" in cols:
            score += df["bos"].isin(["Bullish BOS", "Bearish BOS"]).astype(int) * _WEIGHTS["bos"]
        if "choch" in cols:
            score += (df["choch"].astype(str).str.strip() != "").astype(int) * _WEIGHTS["choch"]
        for col in ("bullish_ob", "bearish_ob", "bullish_fvg", "bearish_fvg",
                    "buy_side_sweep", "sell_side_sweep", "discount_zone",
                    "premium_zone", "swing_high", "swing_low"):
            if col in cols:
                score += df[col].fillna(False).astype(bool).astype(int) * _WEIGHTS.get(col, 0)

        df["confluence_score"] = score.clip(upper=self.max_score).astype(int)

        df["signal_strength"] = pd.cut(
            df["confluence_score"],
            bins=[-1, 39, 59, 79, 100],
            labels=["Weak", "Medium", "Strong", "Very Strong"],
        ).astype(str)

        bullish_pts = pd.Series(0, index=df.index)
        bearish_pts = pd.Series(0, index=df.index)

        if "bos" in cols:
            bullish_pts += df["bos"].eq("Bullish BOS").astype(int)
            bearish_pts += df["bos"].eq("Bearish BOS").astype(int)
        if "choch" in cols:
            bullish_pts += df["choch"].astype(str).str.contains("Bullish", case=False, na=False).astype(int)
            bearish_pts += df["choch"].astype(str).str.contains("Bearish", case=False, na=False).astype(int)
        if "discount_zone" in cols:
            bullish_pts += df["discount_zone"].fillna(False).astype(bool).astype(int)
        if "premium_zone" in cols:
            bearish_pts += df["premium_zone"].fillna(False).astype(bool).astype(int)
        if "bullish_ob" in cols:
            bullish_pts += df["bullish_ob"].fillna(False).astype(bool).astype(int)
        if "bearish_ob" in cols:
            bearish_pts += df["bearish_ob"].fillna(False).astype(bool).astype(int)

        df["market_bias"] = np.select(
            [bullish_pts > bearish_pts, bearish_pts > bullish_pts],
            ["Bullish", "Bearish"],
            default="Neutral",
        )

        logger.info(
            f"Confluence Engine Complete | "
            f"Bullish={int((df['market_bias']=='Bullish').sum())} | "
            f"Bearish={int((df['market_bias']=='Bearish').sum())} | "
            f"MaxScore={int(df['confluence_score'].max())}"
        )
        return df
