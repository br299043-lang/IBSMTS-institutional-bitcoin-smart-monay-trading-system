"""
=========================================================
IBSMTS - Institutional Risk Manager
Version: 4.0
=========================================================
"""

from __future__ import annotations

from typing import Dict

import pandas as pd

from utils.logger import get_logger

logger = get_logger("RISK")


class RiskManager:
    """
    Institutional Risk Manager

    Features
    --------
    - Fixed Risk %
    - Position Size
    - Stop Loss
    - Take Profit
    - Risk Reward
    - Trade Validation

    Future Ready
    ------------
    - ATR Stop Loss
    - Swing Stop Loss
    - Kelly Criterion
    - Dynamic Risk
    - Portfolio Risk
    - Daily Loss Limit
    """

    def __init__(
        self,
        account_balance: float = 1000.0,
        risk_percent: float = 1.0,
        risk_reward: float = 2.0,
        max_daily_loss: float = 5.0,
        leverage: int = 10,
    ):

        self.account_balance = account_balance
        self.risk_percent = risk_percent
        self.risk_reward = risk_reward
        self.max_daily_loss = max_daily_loss
        self.leverage = leverage

    # ---------------------------------------------------
    # Main Function
    # ---------------------------------------------------

    def calculate(self, df: pd.DataFrame) -> pd.DataFrame:

        if df.empty:
            logger.warning("Empty DataFrame received.")
            return df

        df = df.copy()

        df["risk_amount"] = 0.0
        df["position_size"] = 0.0
        df["stop_loss"] = 0.0
        df["take_profit"] = 0.0
        df["risk_reward"] = self.risk_reward
        df["trade_allowed"] = False

        approved = 0

        for i in range(len(df)):

            signal = df.loc[df.index[i], "signal"]

            if signal == "WAIT":
                continue

            entry = float(df.loc[df.index[i], "close"])

            stop = self.calculate_stop_loss(signal, entry)

            target = self.calculate_take_profit(
                signal,
                entry,
                stop
            )

            risk = self.calculate_risk_amount()

            position = self.calculate_position_size(
                entry,
                stop,
                risk
            )

            allowed = self.validate_trade(position)

            df.loc[df.index[i], "risk_amount"] = risk
            df.loc[df.index[i], "position_size"] = position
            df.loc[df.index[i], "stop_loss"] = stop
            df.loc[df.index[i], "take_profit"] = target
            df.loc[df.index[i], "trade_allowed"] = allowed

            if allowed:
                approved += 1

        logger.info(
            f"Risk Manager Complete | "
            f"Approved Trades: {approved}"
        )

        return df

    # ---------------------------------------------------
    # Fixed Risk
    # ---------------------------------------------------

    def calculate_risk_amount(self) -> float:

        return (
            self.account_balance
            * self.risk_percent
            / 100
        )

    # ---------------------------------------------------
    # Position Size
    # ---------------------------------------------------

    def calculate_position_size(
        self,
        entry: float,
        stop: float,
        risk: float,
    ) -> float:

        distance = abs(entry - stop)

        if distance == 0:
            return 0.0

        return round(risk / distance, 6)

    # ---------------------------------------------------
    # Stop Loss
    # ---------------------------------------------------

    def calculate_stop_loss(
        self,
        signal: str,
        entry: float,
    ) -> float:

        percent = 0.005

        if signal == "BUY":
            return round(entry * (1 - percent), 2)

        if signal == "SELL":
            return round(entry * (1 + percent), 2)

        return entry

    # ---------------------------------------------------
    # Take Profit
    # ---------------------------------------------------

    def calculate_take_profit(
        self,
        signal: str,
        entry: float,
        stop: float,
    ) -> float:

        risk = abs(entry - stop)

        reward = risk * self.risk_reward

        if signal == "BUY":
            return round(entry + reward, 2)

        if signal == "SELL":
            return round(entry - reward, 2)

        return entry

    # ---------------------------------------------------
    # Validation
    # ---------------------------------------------------

    def validate_trade(
        self,
        position_size: float,
    ) -> bool:

        return position_size > 0

    # ---------------------------------------------------
    # Future Modules (V4 Architecture)
    # ---------------------------------------------------

    def atr_stop_loss(self, df: pd.DataFrame) -> pd.Series:
        """Future ATR based stop loss."""
        raise NotImplementedError

    def swing_stop_loss(self, df: pd.DataFrame) -> pd.Series:
        """Future Swing based stop loss."""
        raise NotImplementedError

    def dynamic_risk(self) -> float:
        """Future Dynamic Risk."""
        raise NotImplementedError

    def kelly_criterion(self) -> float:
        """Future Kelly Criterion."""
        raise NotImplementedError

    def portfolio_risk(self) -> Dict:
        """Future Portfolio Risk."""
        raise NotImplementedError

    def daily_loss_check(self) -> bool:
        """Future Daily Loss Protection."""
        raise NotImplementedError

    def volatility_adjustment(self) -> float:
        """Future Volatility Adjustment."""
        raise NotImplementedError