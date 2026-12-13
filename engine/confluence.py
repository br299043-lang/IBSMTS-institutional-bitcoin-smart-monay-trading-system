"""
=========================================================
IBSMTS - Institutional Confluence Engine
Version: 5.0 FINAL
=========================================================

Purpose
-------
Build a directional Smart Money Confluence score from the
outputs of the SMC / Liquidity pipeline.

Designed to interface with:

    liquidity.py
    liquidity_sweep.py
    signal_generator.py
    confirmation_engine.py

Core principles
---------------
1. Bullish and bearish evidence are scored separately.
2. Opposing evidence is treated as a conflict, not as support.
3. Liquidity sweep direction is interpreted correctly:
       BSL sweep -> bearish
       SSL sweep -> bullish
4. Recent events carry more weight than stale events.
5. Historical candles may be loaded for context, but only the
   configured confluence lookback contributes to the current score.
6. Scores are normalized to 0-100.
7. No score inflation from duplicated/overlapping liquidity events.
8. Missing optional columns never break the pipeline.
9. Boolean/string/NaN values are normalized safely.
10. Output columns remain compatible with downstream engines.

Important
---------
This module does NOT place trades.
It produces analytical evidence only.

Expected downstream columns
----------------------------
confluence_score
bullish_score
bearish_score
conflict_score
market_bias
signal_strength
confluence_direction
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger("CONFLUENCE")


# =========================================================
# CONFIGURATION
# =========================================================

@dataclass(frozen=True)
class ConfluenceConfig:
    """
    Central configuration for the Confluence Engine.

    lookback
        Number of most recent candles allowed to contribute
        to confluence context.

    decay
        Recency decay factor.

        Example:
            1.0  -> no decay
            0.95 -> older events gradually lose influence
            0.90 -> stronger decay

    minimum_direction_edge
        Minimum difference between bullish and bearish evidence
        before assigning a directional bias.

    conflict_penalty
        Maximum percentage of score removed when strong opposing
        evidence exists.
    """

    lookback: int = 100
    decay: float = 0.95
    minimum_direction_edge: float = 0.10
    conflict_penalty: float = 0.35

    strong_score: int = 80
    medium_score: int = 60
    weak_score: int = 40


# =========================================================
# DIRECTIONAL WEIGHTS
# =========================================================

# IMPORTANT:
#
# These weights are directional.
#
# We intentionally DO NOT simply add all SMC events together.
#
# Theoretical maximum directional evidence is normalized later.
#
# Some context factors have smaller weights because they should
# support a setup rather than independently create a signal.

BULLISH_WEIGHTS = {
    "bullish_bos": 18.0,
    "bullish_choch": 18.0,
    "bullish_ob": 12.0,
    "bullish_fvg": 10.0,
    "sell_side_sweep": 14.0,
    "bullish_liquidity_sweep": 14.0,
    "discount_zone": 6.0,
    "bullish_imbalance": 6.0,
}

BEARISH_WEIGHTS = {
    "bearish_bos": 18.0,
    "bearish_choch": 18.0,
    "bearish_ob": 12.0,
    "bearish_fvg": 10.0,
    "buy_side_sweep": 14.0,
    "bearish_liquidity_sweep": 14.0,
    "premium_zone": 6.0,
    "bearish_imbalance": 6.0,
}


# Maximum raw directional evidence.

MAX_BULLISH_SCORE = float(sum(BULLISH_WEIGHTS.values()))
MAX_BEARISH_SCORE = float(sum(BEARISH_WEIGHTS.values()))


# =========================================================
# ENGINE
# =========================================================

class ConfluenceEngine:
    """
    Institutional Confluence Engine V5 FINAL.

    The engine evaluates directional evidence rather than
    simply counting every SMC event as a positive point.

    Example:

        Bullish BOS
        + SSL sweep
        + discount
        + bullish OB

    produces bullish evidence.

    While:

        Bullish BOS
        + BSL sweep
        + premium

    produces mixed/conflicted evidence rather than blindly
    increasing the score.
    """

    def __init__(
        self,
        max_score: int = 100,
        config: ConfluenceConfig | None = None,
    ) -> None:

        self.max_score = int(max_score)
        self.config = config or ConfluenceConfig()

        self._validate_config()

    # =====================================================
    # PUBLIC API
    # =====================================================

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate directional confluence for every candle.

        Parameters
        ----------
        df:
            SMC + liquidity annotated DataFrame.

        Returns
        -------
        DataFrame
            Original data plus:

                bullish_score
                bearish_score
                conflict_score
                confluence_score
                confluence_direction
                market_bias
                signal_strength
        """

        if not isinstance(df, pd.DataFrame):
            logger.error(
                "ConfluenceEngine expected pandas.DataFrame, got %s",
                type(df).__name__,
            )
            return df

        if df.empty:
            logger.warning("Empty DataFrame received.")
            return self._empty_output(df.copy())

        work = df.copy()

        # -------------------------------------------------
        # Validate index
        # -------------------------------------------------

        if not work.index.is_unique:
            logger.error(
                "ConfluenceEngine requires a unique DataFrame index."
            )
            return self._empty_output(work)

        if not work.index.is_monotonic_increasing:
            logger.warning(
                "DataFrame index is not monotonic increasing. "
                "Sorting before analysis."
            )
            work = work.sort_index()

        # -------------------------------------------------
        # Validate basic OHLC when available
        # -------------------------------------------------

        required_ohlc = {"high", "low", "close"}

        if not required_ohlc.issubset(work.columns):
            missing = required_ohlc - set(work.columns)

            logger.error(
                "ConfluenceEngine missing OHLC columns: %s",
                sorted(missing),
            )

            return self._empty_output(work)

        # -------------------------------------------------
        # Normalize input flags
        # -------------------------------------------------

        normalized = self._normalize_inputs(work)

        # -------------------------------------------------
        # Calculate directional raw evidence
        # -------------------------------------------------

        bullish_raw = self._calculate_directional_score(
            normalized,
            direction="bullish",
        )

        bearish_raw = self._calculate_directional_score(
            normalized,
            direction="bearish",
        )

        # -------------------------------------------------
        # Normalize directional scores independently
        # -------------------------------------------------

        bullish_score = (
            bullish_raw / MAX_BULLISH_SCORE * self.max_score
        )

        bearish_score = (
            bearish_raw / MAX_BEARISH_SCORE * self.max_score
        )

        bullish_score = bullish_score.clip(
            lower=0,
            upper=self.max_score,
        )

        bearish_score = bearish_score.clip(
            lower=0,
            upper=self.max_score,
        )

        # -------------------------------------------------
        # Conflict
        # -------------------------------------------------

        conflict_score = self._calculate_conflict(
            bullish_score,
            bearish_score,
        )

        # -------------------------------------------------
        # Directional score
        # -------------------------------------------------

        confluence_score = self._calculate_final_score(
            bullish_score=bullish_score,
            bearish_score=bearish_score,
            conflict_score=conflict_score,
        )

        # -------------------------------------------------
        # Bias
        # -------------------------------------------------

        market_bias = self._calculate_market_bias(
            bullish_score=bullish_score,
            bearish_score=bearish_score,
        )
        # =====================================================
        # MARKET BIAS TYPE SAFETY
        # =====================================================
        # _calculate_market_bias() must return a pandas Series.
        # This defensive conversion prevents NumPy ndarray
        # from reaching downstream .eq(), .loc(), and alignment
        # operations.

        if isinstance(market_bias, np.ndarray):
            market_bias = pd.Series(
                market_bias,
                index=df.index,
                dtype="string",
                name="market_bias",
        )
        elif not isinstance(market_bias, pd.Series):
            market_bias = pd.Series(
                market_bias,
                index=df.index,
                dtype="string",
                name="market_bias",
        )
        else:
            market_bias = (
            market_bias
            .reindex(df.index)
            .astype("string")
            .fillna("Neutral")
        )
        # -------------------------------------------------
        # Strength
        # -------------------------------------------------

        signal_strength = self._calculate_signal_strength(
            confluence_score
        )

        # =====================================================
        # CONFLUENCE DIRECTION
        # =====================================================

        # Ensure market_bias is ALWAYS a pandas Series.
        # This protects the engine even if an upstream method
        # accidentally returns a NumPy ndarray in the future.

        if not isinstance(market_bias, pd.Series):
            market_bias = pd.Series(
                market_bias,
                index=df.index,
                dtype="string",
                name="market_bias",
            )
        else:
            market_bias = market_bias.reindex(df.index).astype("string")

        # -----------------------------------------------------
        # Normalize missing values
        # -----------------------------------------------------

        market_bias = market_bias.fillna("Neutral")

        # -----------------------------------------------------
        # Convert market bias into normalized direction
        # -----------------------------------------------------

        confluence_direction = np.select(
            [
                market_bias.eq("Bullish"),
                market_bias.eq("Bearish"),
            ],
            [
                "BULLISH",
                "BEARISH",
            ],
            default="NEUTRAL",
        )
        df["confluence_direction"] = pd.Series(
            confluence_direction,
            index=df.index,
            dtype="string",
        )
        # -----------------------------------------------------
        # Store as pandas Series to preserve DataFrame alignment
        # -----------------------------------------------------

        df["confluence_direction"] = pd.Series(
            confluence_direction,
            index=df.index,
            dtype="string",
        )

        # -------------------------------------------------
        # Output
        # -------------------------------------------------

        work["bullish_score"] = bullish_score.round(2)
        work["bearish_score"] = bearish_score.round(2)
        work["conflict_score"] = conflict_score.round(2)

        work["confluence_score"] = (
            confluence_score
            .clip(0, self.max_score)
            .round()
            .astype(int)
        )

        work["confluence_direction"] = confluence_direction
        work["market_bias"] = market_bias
        work["signal_strength"] = signal_strength

        # -------------------------------------------------
        # Diagnostic columns
        # -------------------------------------------------

        work["bullish_evidence"] = (
            bullish_score.round(2)
        )

        work["bearish_evidence"] = (
            bearish_score.round(2)
        )

        work["is_conflicted"] = (
            conflict_score >= 20.0
        )

        self._log_summary(work)

        return work

    # =====================================================
    # INPUT NORMALIZATION
    # =====================================================

    def _normalize_inputs(
        self,
        df: pd.DataFrame,
    ) -> pd.DataFrame:

        work = df.copy()

        boolean_columns = [
            "bullish_ob",
            "bearish_ob",
            "bullish_fvg",
            "bearish_fvg",
            "buy_side_sweep",
            "sell_side_sweep",
            "discount_zone",
            "premium_zone",
            "swing_high",
            "swing_low",
            "sweep_confirmed",
            "liquidity_sweep",
            "bullish_imbalance",
            "bearish_imbalance",
        ]

        for column in boolean_columns:

            if column in work.columns:
                work[column] = self._safe_bool(
                    work[column]
                )

        # -------------------------------------------------
        # BOS
        # -------------------------------------------------

        if "bos" in work.columns:
            work["bos"] = (
                work["bos"]
                .fillna("")
                .astype(str)
                .str.strip()
            )
        else:
            work["bos"] = ""

        # -------------------------------------------------
        # CHoCH
        # -------------------------------------------------

        if "choch" in work.columns:
            work["choch"] = (
                work["choch"]
                .fillna("")
                .astype(str)
                .str.strip()
            )
        else:
            work["choch"] = ""

        # -------------------------------------------------
        # Sweep direction
        # -------------------------------------------------

        if "sweep_direction" in work.columns:
            work["sweep_direction"] = (
                work["sweep_direction"]
                .fillna("")
                .astype(str)
                .str.upper()
                .str.strip()
            )
        else:
            work["sweep_direction"] = ""

        # -------------------------------------------------
        # Sweep confirmation
        # -------------------------------------------------

        if "sweep_confirmed" not in work.columns:
            work["sweep_confirmed"] = False

        work["sweep_confirmed"] = self._safe_bool(
            work["sweep_confirmed"]
        )

        return work

    # =====================================================
    # DIRECTIONAL SCORE
    # =====================================================

    def _calculate_directional_score(
        self,
        df: pd.DataFrame,
        direction: str,
    ) -> pd.Series:

        score = pd.Series(
            0.0,
            index=df.index,
            dtype=float,
        )

        if direction == "bullish":
            weights = BULLISH_WEIGHTS

            score += self._event_score(
                df,
                self._flag(df, "bos", "Bullish BOS"),
                weights["bullish_bos"],
            )

            score += self._event_score(
                df,
                self._contains(
                    df["choch"],
                    "bullish",
                ),
                weights["bullish_choch"],
            )

            score += self._event_score(
                df,
                self._flag(df, "bullish_ob"),
                weights["bullish_ob"],
            )

            score += self._event_score(
                df,
                self._flag(df, "bullish_fvg"),
                weights["bullish_fvg"],
            )

            # SSL sweep = bullish liquidity event.
            score += self._event_score(
                df,
                self._flag(df, "sell_side_sweep"),
                weights["sell_side_sweep"],
            )

            # Explicit sweep direction support.
            score += self._event_score(
                df,
                df["sweep_direction"].eq("BULLISH"),
                weights["bullish_liquidity_sweep"],
                avoid_duplicate="sell_side_sweep",
            )

            score += self._event_score(
                df,
                self._flag(df, "discount_zone"),
                weights["discount_zone"],
            )

            score += self._event_score(
                df,
                self._flag(df, "bullish_imbalance"),
                weights["bullish_imbalance"],
            )

        else:
            weights = BEARISH_WEIGHTS

            score += self._event_score(
                df,
                self._flag(df, "bos", "Bearish BOS"),
                weights["bearish_bos"],
            )

            score += self._event_score(
                df,
                self._contains(
                    df["choch"],
                    "bearish",
                ),
                weights["bearish_choch"],
            )

            score += self._event_score(
                df,
                self._flag(df, "bearish_ob"),
                weights["bearish_ob"],
            )

            score += self._event_score(
                df,
                self._flag(df, "bearish_fvg"),
                weights["bearish_fvg"],
            )

            # BSL sweep = bearish liquidity event.
            score += self._event_score(
                df,
                self._flag(df, "buy_side_sweep"),
                weights["buy_side_sweep"],
            )

            score += self._event_score(
                df,
                df["sweep_direction"].eq("BEARISH"),
                weights["bearish_liquidity_sweep"],
                avoid_duplicate="buy_side_sweep",
            )

            score += self._event_score(
                df,
                self._flag(df, "premium_zone"),
                weights["premium_zone"],
            )

            score += self._event_score(
                df,
                self._flag(df, "bearish_imbalance"),
                weights["bearish_imbalance"],
            )

        return score.clip(
            lower=0,
            upper=max(
                MAX_BULLISH_SCORE,
                MAX_BEARISH_SCORE,
            ),
        )

    # =====================================================
    # EVENT SCORING
    # =====================================================

    def _event_score(
        self,
        df: pd.DataFrame,
        mask: pd.Series,
        weight: float,
        avoid_duplicate: str | None = None,
    ) -> pd.Series:

        mask = mask.reindex(df.index, fill_value=False)
        mask = mask.astype(bool)

        # Avoid double counting the same sweep when both:
        #
        # sell_side_sweep == True
        # sweep_direction == BULLISH
        #
        # are present.

        if avoid_duplicate is not None:
            if avoid_duplicate in df.columns:
                duplicate = self._safe_bool(
                    df[avoid_duplicate]
                )
                mask = mask & ~duplicate

        # -------------------------------------------------
        # Only recent candles contribute.
        # -------------------------------------------------

        recent_mask = self._recent_window_mask(df)

        active = mask & recent_mask

        if not active.any():
            return pd.Series(
                0.0,
                index=df.index,
            )

        # -------------------------------------------------
        # Recency weighting.
        #
        # Current candle:
        #     decay^0 = 1.0
        #
        # One candle old:
        #     decay^1
        #
        # etc.
        # -------------------------------------------------

        positions = np.arange(len(df))

        latest_position = len(df) - 1

        age = latest_position - positions

        decay_weights = np.power(
            self.config.decay,
            np.maximum(age, 0),
        )

        decay_series = pd.Series(
            decay_weights,
            index=df.index,
            dtype=float,
        )

        result = (
            active.astype(float)
            * decay_series
            * float(weight)
        )

        return result

    # =====================================================
    # FINAL SCORE
    # =====================================================

    def _calculate_final_score(
        self,
        bullish_score: pd.Series,
        bearish_score: pd.Series,
        conflict_score: pd.Series,
    ) -> pd.Series:

        strongest = pd.concat(
            [
                bullish_score,
                bearish_score,
            ],
            axis=1,
        ).max(axis=1)

        # Conflict reduces the usable score.
        #
        # Example:
        #
        # Bullish = 80
        # Bearish = 60
        #
        # This should NOT remain 80 because the market is
        # materially conflicted.

        penalty = (
            conflict_score
            / self.max_score
            * self.config.conflict_penalty
        )

        final_score = strongest * (
            1.0 - penalty
        )

        return final_score.clip(
            lower=0,
            upper=self.max_score,
        )

    # =====================================================
    # CONFLICT
    # =====================================================

    def _calculate_conflict(
        self,
        bullish_score: pd.Series,
        bearish_score: pd.Series,
    ) -> pd.Series:

        strongest = pd.concat(
            [
                bullish_score,
                bearish_score,
            ],
            axis=1,
        ).max(axis=1)

        weakest = pd.concat(
            [
                bullish_score,
                bearish_score,
            ],
            axis=1,
        ).min(axis=1)

        conflict = pd.Series(
            0.0,
            index=bullish_score.index,
        )

        valid = strongest > 0

        conflict.loc[valid] = (
            weakest.loc[valid]
            / strongest.loc[valid]
            * self.max_score
        )

        return conflict.clip(
            0,
            self.max_score,
        )

    # =====================================================
    # MARKET BIAS
    # =====================================================

    def _calculate_market_bias(
        self,
            bullish_score: pd.Series,
            bearish_score: pd.Series,
    ) -> pd.Series:
        """
    Calculate directional market bias.

    IMPORTANT:
    np.select() returns a NumPy ndarray.
    This method explicitly converts the result back
    into a pandas Series so downstream code can safely
    use .eq(), .loc(), .index, etc.
    """

        # -------------------------------------------------
        # Total directional score
        # -------------------------------------------------

        total = (
            bullish_score.fillna(0.0)
            + bearish_score.fillna(0.0)
        )

        # -------------------------------------------------
        # Initialize ratios
        # -------------------------------------------------

        bullish_ratio = pd.Series(
            0.0,
            index=bullish_score.index,
            dtype=float,
        )

        bearish_ratio = pd.Series(
            0.0,
            index=bearish_score.index,
            dtype=float,
        )

        # -------------------------------------------------
        # Calculate ratios only where score exists
        # -------------------------------------------------

        valid = total.gt(0)

        bullish_ratio.loc[valid] = (
            bullish_score.loc[valid]
            / total.loc[valid]
        )

        bearish_ratio.loc[valid] = (
            bearish_score.loc[valid]
           / total.loc[valid]
        )

        # -------------------------------------------------
        # Directional edge
        # -------------------------------------------------

        edge = bullish_ratio - bearish_ratio

        # -------------------------------------------------
        # Calculate bias
        # -------------------------------------------------

        bias_values = np.select(
            [
                edge.ge(self.config.minimum_direction_edge),
                edge.le(-self.config.minimum_direction_edge),
            ],
            [
                "Bullish",
                "Bearish",
            ],
            default="Neutral",
        )
        return pd.Series(bias_values, index=bullish_score.index, dtype="string", name="market_bias")

    def _calculate_signal_strength(self, score: pd.Series) -> pd.Series:
        """Map normalized confluence scores into readable strength labels."""
        values = np.select(
            [score >= self.config.strong_score, score >= self.config.medium_score, score >= self.config.weak_score],
            ["Very Strong", "Strong", "Medium"],
            default="Weak",
        )
        return pd.Series(values, index=score.index, dtype="string", name="signal_strength")

    # =====================================================
    # RECENT WINDOW
    # =====================================================

    def _recent_window_mask(
        self,
        df: pd.DataFrame,
    ) -> pd.Series:

        mask = pd.Series(
            False,
            index=df.index,
        )

        lookback = min(
            max(self.config.lookback, 1),
            len(df),
        )

        mask.iloc[-lookback:] = True

        return mask

    # =====================================================
    # HELPERS
    # =====================================================

    @staticmethod
    def _flag(
        df: pd.DataFrame,
        column: str,
        expected: str | None = None,
    ) -> pd.Series:

        if column not in df.columns:
            return pd.Series(
                False,
                index=df.index,
            )

        if expected is None:
            return ConfluenceEngine._safe_bool(
                df[column]
            )

        return (
            df[column]
            .fillna("")
            .astype(str)
            .str.strip()
            .eq(expected)
        )

    @staticmethod
    def _contains(
        series: pd.Series,
        text: str,
    ) -> pd.Series:

        return (
            series
            .fillna("")
            .astype(str)
            .str.contains(
                text,
                case=False,
                regex=False,
            )
        )

    @staticmethod
    def _safe_bool(
        series: pd.Series,
    ) -> pd.Series:

        if pd.api.types.is_bool_dtype(series):
            return series.fillna(False)

        if pd.api.types.is_numeric_dtype(series):
            return (
                pd.to_numeric(
                    series,
                    errors="coerce",
                )
                .fillna(0)
                .ne(0)
            )

        normalized = (
            series
            .fillna("")
            .astype(str)
            .str.strip()
            .str.lower()
        )

        return normalized.isin(
            {
                "true",
                "1",
                "yes",
                "y",
                "on",
            }
        )

    # =====================================================
    # VALIDATION
    # =====================================================

    def _validate_config(self) -> None:

        if self.max_score <= 0:
            raise ValueError(
                "max_score must be greater than zero."
            )

        if self.config.lookback <= 0:
            raise ValueError(
                "Confluence lookback must be greater than zero."
            )

        if not 0 < self.config.decay <= 1:
            raise ValueError(
                "Confluence decay must be in (0, 1]."
            )

        if not 0 <= self.config.conflict_penalty <= 1:
            raise ValueError(
                "conflict_penalty must be between 0 and 1."
            )

        if not 0 <= self.config.minimum_direction_edge <= 1:
            raise ValueError(
                "minimum_direction_edge must be between 0 and 1."
            )

    # =====================================================
    # EMPTY OUTPUT
    # =====================================================

    def _empty_output(
        self,
        df: pd.DataFrame,
    ) -> pd.DataFrame:

        work = df.copy()

        work["bullish_score"] = 0.0
        work["bearish_score"] = 0.0
        work["conflict_score"] = 0.0
        work["confluence_score"] = 0
        work["confluence_direction"] = "NEUTRAL"
        work["market_bias"] = "Neutral"
        work["signal_strength"] = "Weak"
        work["bullish_evidence"] = 0.0
        work["bearish_evidence"] = 0.0
        work["is_conflicted"] = False

        return work

    # =====================================================
    # LOGGING
    # =====================================================

    def _log_summary(
        self,
        df: pd.DataFrame,
    ) -> None:

        bullish = int(
            (df["market_bias"] == "Bullish").sum()
        )

        bearish = int(
            (df["market_bias"] == "Bearish").sum()
        )

        neutral = int(
            (df["market_bias"] == "Neutral").sum()
        )

        conflicted = int(
            df["is_conflicted"].sum()
        )

        max_score = int(
            df["confluence_score"].max()
        )

        avg_score = float(
            df["confluence_score"].mean()
        )

        latest = df.iloc[-1]

        logger.info(
            "Confluence Engine V5 Complete | "
            "Bullish=%d | Bearish=%d | Neutral=%d | "
            "Conflicted=%d | MaxScore=%d | AvgScore=%.2f",
            bullish,
            bearish,
            neutral,
            conflicted,
            max_score,
            avg_score,
        )

        logger.info(
            "Latest Confluence | "
            "Bias=%s | Score=%d | Bullish=%.2f | "
            "Bearish=%.2f | Conflict=%.2f | Strength=%s",
            latest["market_bias"],
            int(latest["confluence_score"]),
            float(latest["bullish_score"]),
            float(latest["bearish_score"]),
            float(latest["conflict_score"]),
            latest["signal_strength"],
        )