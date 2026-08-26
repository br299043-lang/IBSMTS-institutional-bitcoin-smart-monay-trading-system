"""
=========================================================
IBSMTS - Institutional Position Manager
Version: 4.0
=========================================================
"""

from __future__ import annotations

from typing import Dict

import pandas as pd

from utils.logger import get_logger

logger = get_logger("POSITION")


class PositionManager:
    """
    Institutional Position Manager

    Purpose
    -------
    Manages trade positions after Entry Engine.

    Current Features
    ----------------
    - Position Open
    - Position Status
    - Position Type
    - Current Price
    - Position Size
    - Unrealized PnL
    - Realized PnL

    Future Ready
    ------------
    - Break Even
    - Trailing Stop
    - Scale In
    - Scale Out
    - Partial Close
    - Hedging
    - Portfolio Positions
    """

    def __init__(self):

        self.position_counter = 1

    # --------------------------------------------------
    # Main Function
    # --------------------------------------------------

    def manage(self, df: pd.DataFrame) -> pd.DataFrame:

        if df.empty:
            logger.warning("Empty dataframe received.")
            return df

        df = df.copy()

        # -------------------------
        # Create Columns
        # -------------------------

        df["position_id"] = 0
        df["position_status"] = "CLOSED"
        df["position_type"] = "NONE"
        df["position_open"] = False

        df["current_price"] = df["close"]

        df["unrealized_pnl"] = 0.0
        df["realized_pnl"] = 0.0

        opened = 0

        required_columns = [

            "entry_ready",
            "trade_direction",
            "entry_price",
            "position_size",
            "close",

        ]

        for column in required_columns:

            if column not in df.columns:

                logger.error(f"Missing column: {column}")
                return df

        # -------------------------
        # Open Positions
        # -------------------------

        for i in range(len(df)):

            ready = df.loc[df.index[i], "entry_ready"]

            if not ready:
                continue

            df.loc[df.index[i], "position_id"] = self.position_counter

            df.loc[df.index[i], "position_status"] = "OPEN"

            df.loc[df.index[i], "position_open"] = True

            df.loc[df.index[i], "position_type"] = df.loc[
                df.index[i],
                "trade_direction"
            ]

            pnl = self.calculate_unrealized_pnl(

                df.loc[df.index[i], "entry_price"],
                df.loc[df.index[i], "close"],
                df.loc[df.index[i], "position_size"],
                df.loc[df.index[i], "trade_direction"]

            )

            df.loc[df.index[i], "unrealized_pnl"] = pnl

            self.position_counter += 1
            opened += 1

        logger.info(

            f"Position Manager Complete | "
            f"Opened Positions: {opened}"

        )

        return df

    # --------------------------------------------------
    # Unrealized Profit
    # --------------------------------------------------

    def calculate_unrealized_pnl(

        self,
        entry: float,
        current: float,
        size: float,
        direction: str,

    ) -> float:

        if direction == "BUY":

            pnl = (current - entry) * size

        elif direction == "SELL":

            pnl = (entry - current) * size

        else:

            pnl = 0

        return round(pnl, 2)

    # --------------------------------------------------
    # Realized Profit
    # --------------------------------------------------

    def calculate_realized_pnl(

        self,
        entry: float,
        exit_price: float,
        size: float,
        direction: str,

    ) -> float:

        if direction == "BUY":

            pnl = (exit_price - entry) * size

        elif direction == "SELL":

            pnl = (entry - exit_price) * size

        else:

            pnl = 0

        return round(pnl, 2)

    # --------------------------------------------------
    # Future Modules
    # --------------------------------------------------

    def break_even(self):

        """Future Break Even"""

        raise NotImplementedError

    def trailing_stop(self):

        """Future Trailing Stop"""

        raise NotImplementedError

    def partial_close(self):

        """Future Partial Close"""

        raise NotImplementedError

    def scale_in(self):

        """Future Scale In"""

        raise NotImplementedError

    def scale_out(self):

        """Future Scale Out"""

        raise NotImplementedError

    def hedge_position(self):

        """Future Hedge Position"""

        raise NotImplementedError

    def portfolio_manager(self) -> Dict:

        """Future Portfolio Manager"""

        raise NotImplementedError