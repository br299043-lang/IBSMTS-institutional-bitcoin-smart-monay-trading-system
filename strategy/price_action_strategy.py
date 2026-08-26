"""
=========================================================
IBSMTS - Advanced Price Action Strategy
Version: 5.0
=========================================================

Purpose
-------
Combines existing SMC / Price Action modules into one
strategy decision layer.

Compatible With
---------------
- Market Structure
- BOS
- CHoCH
- Swing
- Order Block
- Breaker Block
- FVG
- Imbalance
- Liquidity
- Liquidity Pool
- Equal High / Equal Low
- Premium / Discount
- Stop Hunt
- Mitigation

Important
---------
This module generates signals only.
It does NOT place live exchange orders.
=========================================================
"""

from __future__ import annotations

import pandas as pd

from utils.logger import get_logger

logger = get_logger("STRATEGY_V5")


class PriceActionStrategyV5:
    """
    Advanced SMC / Price Action Strategy Engine.

    Output
    ------
    signal
    signal_score
    market_bias
    setup_type
    entry_ready
    strategy_reason
    """

    def __init__(
        self,
        minimum_score: int = 70,
        strong_score: int = 85,
    ):

        self.minimum_score = minimum_score
        self.strong_score = strong_score

    # ==================================================
    # Main
    # ==================================================

    def generate(self, df: pd.DataFrame) -> pd.DataFrame:

        if df.empty:
            logger.warning("Empty dataframe received.")
            return df

        df = df.copy()

        self._prepare_columns(df)

        signals = 0
        strong = 0

        for idx in df.index:

            result = self._evaluate_row(df, idx)

            df.loc[idx, "market_bias"] = result["bias"]
            df.loc[idx, "signal"] = result["signal"]
            df.loc[idx, "signal_score"] = result["score"]
            df.loc[idx, "setup_type"] = result["setup"]
            df.loc[idx, "strategy_reason"] = result["reason"]

            if result["score"] >= self.minimum_score:
                df.loc[idx, "entry_ready"] = True
                signals += 1

            if result["score"] >= self.strong_score:
                df.loc[idx, "signal_strength"] = "STRONG"
                strong += 1
            elif result["score"] >= self.minimum_score:
                df.loc[idx, "signal_strength"] = "VALID"
            else:
                df.loc[idx, "signal_strength"] = "WEAK"

        logger.info(
            f"Strategy V5 Complete | "
            f"Valid Signals={signals} | "
            f"Strong={strong}"
        )

        return df

    # ==================================================
    # Prepare Columns
    # ==================================================

    def _prepare_columns(self, df: pd.DataFrame) -> None:

        defaults = {

            # SMC
            "structure": "",
            "bos": "",
            "choch": "",

            # Zones
            "premium_zone": False,
            "discount_zone": False,
            "equilibrium_zone": False,

            # Order Blocks
            "bullish_ob": False,
            "bearish_ob": False,

            # Breakers
            "bullish_breaker": False,
            "bearish_breaker": False,

            # FVG
            "bullish_fvg": False,
            "bearish_fvg": False,

            # Imbalance
            "bullish_imbalance": False,
            "bearish_imbalance": False,

            # Liquidity
            "buy_side_liquidity": False,
            "sell_side_liquidity": False,

            # Liquidity Pools
            "buy_liquidity_pool": False,
            "sell_liquidity_pool": False,

            # Equal Levels
            "equal_high": False,
            "equal_low": False,

            # Stop Hunt
            "stop_hunt": False,
            "stop_hunt_type": "",

            # Mitigation
            "bullish_ob_mitigated": False,
            "bearish_ob_mitigated": False,
            "bullish_fvg_mitigated": False,
            "bearish_fvg_mitigated": False,

            # Previous strategy compatibility
            "confirmed": False,
            "confirmation_score": 0,
        }

        for column, default in defaults.items():

            if column not in df.columns:
                df[column] = default

        # Strategy outputs

        df["market_bias"] = ""
        df["signal"] = "WAIT"
        df["signal_score"] = 0
        df["signal_strength"] = "WEAK"
        df["setup_type"] = ""
        df["entry_ready"] = False
        df["strategy_reason"] = ""

    # ==================================================
    # Row Evaluation
    # ==================================================

    def _evaluate_row(
        self,
        df: pd.DataFrame,
        idx,
    ) -> dict:

        score_buy = 0
        score_sell = 0

        buy_reasons = []
        sell_reasons = []

        # ------------------------------------------------
        # Market Structure
        # ------------------------------------------------

        structure = str(df.at[idx, "structure"])
        bos = str(df.at[idx, "bos"])
        choch = str(df.at[idx, "choch"])

        if structure in ("HH", "HL"):
            score_buy += 15
            buy_reasons.append("Bullish Structure")

        elif structure in ("LH", "LL"):
            score_sell += 15
            sell_reasons.append("Bearish Structure")

        # ------------------------------------------------
        # BOS
        # ------------------------------------------------

        if bos == "Bullish BOS":
            score_buy += 20
            buy_reasons.append("Bullish BOS")

        elif bos == "Bearish BOS":
            score_sell += 20
            sell_reasons.append("Bearish BOS")

        # ------------------------------------------------
        # CHoCH
        # ------------------------------------------------

        if choch == "Bullish CHoCH":
            score_buy += 20
            buy_reasons.append("Bullish CHoCH")

        elif choch == "Bearish CHoCH":
            score_sell += 20
            sell_reasons.append("Bearish CHoCH")

        # ------------------------------------------------
        # Premium / Discount
        # ------------------------------------------------

        if bool(df.at[idx, "discount_zone"]):
            score_buy += 10
            buy_reasons.append("Discount")

        if bool(df.at[idx, "premium_zone"]):
            score_sell += 10
            sell_reasons.append("Premium")

        # ------------------------------------------------
        # Order Block
        # ------------------------------------------------

        if bool(df.at[idx, "bullish_ob"]):
            score_buy += 15
            buy_reasons.append("Bullish OB")

        if bool(df.at[idx, "bearish_ob"]):
            score_sell += 15
            sell_reasons.append("Bearish OB")

        # ------------------------------------------------
        # Breaker Block
        # ------------------------------------------------

        if bool(df.at[idx, "bullish_breaker"]):
            score_buy += 10
            buy_reasons.append("Bullish Breaker")

        if bool(df.at[idx, "bearish_breaker"]):
            score_sell += 10
            sell_reasons.append("Bearish Breaker")

        # ------------------------------------------------
        # FVG
        # ------------------------------------------------

        if bool(df.at[idx, "bullish_fvg"]):
            score_buy += 10
            buy_reasons.append("Bullish FVG")

        if bool(df.at[idx, "bearish_fvg"]):
            score_sell += 10
            sell_reasons.append("Bearish FVG")

        # ------------------------------------------------
        # Imbalance
        # ------------------------------------------------

        if bool(df.at[idx, "bullish_imbalance"]):
            score_buy += 5
            buy_reasons.append("Bullish Imbalance")

        if bool(df.at[idx, "bearish_imbalance"]):
            score_sell += 5
            sell_reasons.append("Bearish Imbalance")

        # ------------------------------------------------
        # Liquidity
        # ------------------------------------------------

        if bool(df.at[idx, "sell_side_liquidity"]):
            score_buy += 5
            buy_reasons.append("Sell-side Liquidity")

        if bool(df.at[idx, "buy_side_liquidity"]):
            score_sell += 5
            sell_reasons.append("Buy-side Liquidity")

        # ------------------------------------------------
        # Liquidity Pools
        # ------------------------------------------------

        if bool(df.at[idx, "sell_liquidity_pool"]):
            score_buy += 5
            buy_reasons.append("SSL Pool")

        if bool(df.at[idx, "buy_liquidity_pool"]):
            score_sell += 5
            sell_reasons.append("BSL Pool")

        # ------------------------------------------------
        # Stop Hunt
        # ------------------------------------------------

        if bool(df.at[idx, "stop_hunt"]):

            hunt_type = str(df.at[idx, "stop_hunt_type"])

            if hunt_type == "Sell Side":
                score_buy += 15
                buy_reasons.append("Sell-side Stop Hunt")

            elif hunt_type == "Buy Side":
                score_sell += 15
                sell_reasons.append("Buy-side Stop Hunt")

        # ------------------------------------------------
        # Mitigation
        # ------------------------------------------------

        if bool(df.at[idx, "bullish_ob_mitigated"]):
            score_buy += 10
            buy_reasons.append("Bullish OB Mitigation")

        if bool(df.at[idx, "bearish_ob_mitigated"]):
            score_sell += 10
            sell_reasons.append("Bearish OB Mitigation")

        if bool(df.at[idx, "bullish_fvg_mitigated"]):
            score_buy += 10
            buy_reasons.append("Bullish FVG Mitigation")

        if bool(df.at[idx, "bearish_fvg_mitigated"]):
            score_sell += 10
            sell_reasons.append("Bearish FVG Mitigation")

        # =================================================
        # Final Decision
        # =================================================

        if score_buy > score_sell and score_buy >= self.minimum_score:

            return {
                "bias": "Bullish",
                "signal": "BUY",
                "score": score_buy,
                "setup": self._setup_name(
                    buy_reasons,
                    "BUY"
                ),
                "reason": " | ".join(buy_reasons),
            }

        if score_sell > score_buy and score_sell >= self.minimum_score:

            return {
                "bias": "Bearish",
                "signal": "SELL",
                "score": score_sell,
                "setup": self._setup_name(
                    sell_reasons,
                    "SELL"
                ),
                "reason": " | ".join(sell_reasons),
            }

        # No valid setup

        if score_buy > score_sell:

            bias = "Bullish"

        elif score_sell > score_buy:

            bias = "Bearish"

        else:

            bias = "Neutral"

        return {
            "bias": bias,
            "signal": "WAIT",
            "score": max(score_buy, score_sell),
            "setup": "NO_VALID_SETUP",
            "reason": "",
        }

    # ==================================================
    # Setup Classification
    # ==================================================

    def _setup_name(
        self,
        reasons: list[str],
        direction: str,
    ) -> str:

        reason_set = set(reasons)

        if (
            direction == "BUY"
            and "Bullish CHoCH" in reason_set
            and "Bullish OB Mitigation" in reason_set
        ):
            return "CHOCH_OB_RETEST"

        if (
            direction == "SELL"
            and "Bearish CHoCH" in reason_set
            and "Bearish OB Mitigation" in reason_set
        ):
            return "CHOCH_OB_RETEST"

        if (
            "Bullish BOS" in reason_set
            or "Bearish BOS" in reason_set
        ):
            return "BOS_CONTINUATION"

        if (
            "Bullish FVG" in reason_set
            or "Bearish FVG" in reason_set
        ):
            return "FVG_SETUP"

        if (
            "Bullish Breaker" in reason_set
            or "Bearish Breaker" in reason_set
        ):
            return "BREAKER_SETUP"

        if "Stop Hunt" in " ".join(reasons):
            return "LIQUIDITY_SWEEP"

        return "SMC_CONFLUENCE"