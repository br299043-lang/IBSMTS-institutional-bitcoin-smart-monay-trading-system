"""
=========================================================
IBSMTS - Institutional Exit Engine
Version: 4.0
=========================================================
"""

from __future__ import annotations

from typing import Dict

import pandas as pd

from utils.logger import get_logger

logger = get_logger("EXIT")


class ExitEngine:
    """
    Institutional Exit Engine

    Purpose
    -------
    Determines when an active trade should be closed.

    Current Features
    ----------------
    - Stop Loss Exit
    - Take Profit Exit
    - Manual Exit
    - Exit Reason
    - Trade Closing

    Future Ready
    ------------
    - ATR Exit
    - Break Even
    - Trailing Stop
    - Opposite Signal Exit
    - Time Exit
    - Session Exit
    - AI Exit
    """

    def __init__(self):

        self.total_exits = 0

    # --------------------------------------------------
    # Main Function
    # --------------------------------------------------

    def process(self, df: pd.DataFrame) -> pd.DataFrame:

        if df.empty:
            logger.warning("Empty dataframe received.")
            return df

        df = df.copy()

        df["exit_signal"] = False
        df["exit_reason"] = "NONE"
        df["exit_price"] = 0.0
        df["trade_result"] = "OPEN"

        required_columns = [

            "trade_open",
            "trade_direction",
            "close",
            "stop_loss",
            "take_profit"

        ]

        for column in required_columns:

            if column not in df.columns:

                logger.error(f"Missing column: {column}")
                return df

        # ---------------------------------------------
        # Check Exit
        # ---------------------------------------------

        for i in range(len(df)):

            if not df.loc[df.index[i], "trade_open"]:
                continue

            direction = df.loc[df.index[i], "trade_direction"]

            price = df.loc[df.index[i], "close"]

            stop = df.loc[df.index[i], "stop_loss"]

            target = df.loc[df.index[i], "take_profit"]

            # BUY

            if direction == "BUY":

                if price <= stop:

                    df.loc[df.index[i], "exit_signal"] = True
                    df.loc[df.index[i], "exit_reason"] = "STOP LOSS"
                    df.loc[df.index[i], "exit_price"] = price
                    df.loc[df.index[i], "trade_result"] = "LOSS"

                    self.total_exits += 1

                elif price >= target:

                    df.loc[df.index[i], "exit_signal"] = True
                    df.loc[df.index[i], "exit_reason"] = "TAKE PROFIT"
                    df.loc[df.index[i], "exit_price"] = price
                    df.loc[df.index[i], "trade_result"] = "WIN"

                    self.total_exits += 1

            # SELL

            elif direction == "SELL":

                if price >= stop:

                    df.loc[df.index[i], "exit_signal"] = True
                    df.loc[df.index[i], "exit_reason"] = "STOP LOSS"
                    df.loc[df.index[i], "exit_price"] = price
                    df.loc[df.index[i], "trade_result"] = "LOSS"

                    self.total_exits += 1

                elif price <= target:

                    df.loc[df.index[i], "exit_signal"] = True
                    df.loc[df.index[i], "exit_reason"] = "TAKE PROFIT"
                    df.loc[df.index[i], "exit_price"] = price
                    df.loc[df.index[i], "trade_result"] = "WIN"

                    self.total_exits += 1

        logger.info(

            f"Exit Engine Complete | "
            f"Closed Trades: {self.total_exits}"

        )

        return df

    # --------------------------------------------------
    # Future Modules
    # --------------------------------------------------

    def break_even_exit(self):

        raise NotImplementedError

    def trailing_stop_exit(self):

        raise NotImplementedError

    def time_exit(self):

        raise NotImplementedError

    def session_exit(self):

        raise NotImplementedError

    def opposite_signal_exit(self):

        raise NotImplementedError

    def volatility_exit(self):

        raise NotImplementedError

    def ai_exit(self) -> Dict:

        raise NotImplementedError