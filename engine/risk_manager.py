"""
=========================================================
IBSMTS - Institutional Risk Manager
Version: 4.0
=========================================================
"""

from __future__ import annotations

from decimal import Decimal, ROUND_DOWN, ROUND_FLOOR, ROUND_CEILING
from typing import Dict

import pandas as pd

from utils.logger import get_logger

logger = get_logger("RISK")


class RiskManager:
    """Risk manager with confirmation and leveraged-exposure gates."""

    def __init__(
        self,
        account_balance: float = 1000.0,
        risk_percent: float = 1.0,
        risk_reward: float = 2.0,
        max_daily_loss: float = 5.0,
        leverage: int = 10,
        current_exposure: float = 0.0,
        exchange_limits: dict | None = None,
    ):
        self.account_balance = float(account_balance)
        self.risk_percent = float(risk_percent)
        self.risk_reward = float(risk_reward)
        self.max_daily_loss = float(max_daily_loss)
        self.leverage = float(leverage)
        self.current_exposure = max(0.0, float(current_exposure))
        self.exchange_limits = exchange_limits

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
            row_index = df.index[i]
            signal = df.loc[row_index, "signal"]
            if signal not in ("BUY", "SELL"):
                continue

            entry = float(df.loc[row_index, "close"])
            stop = self.calculate_stop_loss(signal, entry)
            target = self.calculate_take_profit(signal, entry, stop)
            stop, target = self._align_protective_prices(signal, stop, target)
            risk = self.calculate_risk_amount()
            position = self.calculate_position_size(entry, stop, risk)
            position = self._align_quantity(position)
            confirmation_value = df.loc[row_index, "confirmed"] if "confirmed" in df.columns else False
            confirmed = bool(confirmation_value) if pd.notna(confirmation_value) else False
            allowed = confirmed and self.validate_trade(position, entry)

            df.loc[row_index, "risk_amount"] = risk
            df.loc[row_index, "position_size"] = position
            df.loc[row_index, "stop_loss"] = stop
            df.loc[row_index, "take_profit"] = target
            df.loc[row_index, "trade_allowed"] = allowed

            if allowed:
                approved += 1

        logger.info("Risk Manager Complete | Approved Trades: %d", approved)
        return df

    def calculate_risk_amount(self) -> float:
        return self.account_balance * self.risk_percent / 100

    def calculate_position_size(self, entry: float, stop: float, risk: float) -> float:
        distance = abs(entry - stop)
        if distance == 0:
            return 0.0
        return round(risk / distance, 6)

    def calculate_stop_loss(self, signal: str, entry: float) -> float:
        percent = 0.005
        if signal == "BUY":
            return round(entry * (1 - percent), 2)
        if signal == "SELL":
            return round(entry * (1 + percent), 2)
        return entry

    def calculate_take_profit(self, signal: str, entry: float, stop: float) -> float:
        risk = abs(entry - stop)
        reward = risk * self.risk_reward
        if signal == "BUY":
            return round(entry + reward, 2)
        if signal == "SELL":
            return round(entry - reward, 2)
        return entry

    def _align_quantity(self, quantity: float) -> float:
        """Round size down to exchange step so the order cannot exceed risk sizing."""
        if not self.exchange_limits:
            return quantity
        step = float(self.exchange_limits.get("step_size", 0) or 0)
        if step <= 0:
            return quantity
        step_decimal = Decimal(str(step))
        units = (Decimal(str(quantity)) / step_decimal).to_integral_value(rounding=ROUND_DOWN)
        return float(units * step_decimal)

    def _align_protective_prices(self, signal: str, stop: float, target: float) -> tuple[float, float]:
        """Align stop/target prices to tick size without moving risk farther away."""
        if not self.exchange_limits:
            return stop, target
        tick = float(self.exchange_limits.get("tick_size", 0) or 0)
        if tick <= 0:
            return stop, target
        tick_decimal = Decimal(str(tick))
        stop_round = ROUND_FLOOR if signal == "BUY" else ROUND_CEILING
        target_round = ROUND_CEILING if signal == "BUY" else ROUND_FLOOR
        aligned_stop = (Decimal(str(stop)) / tick_decimal).to_integral_value(rounding=stop_round) * tick_decimal
        aligned_target = (Decimal(str(target)) / tick_decimal).to_integral_value(rounding=target_round) * tick_decimal
        return float(aligned_stop), float(aligned_target)

    def validate_trade(
        self,
        position_size: float,
        entry_price: float,
        current_exposure: float | None = None,
    ) -> bool:
        """Ensure proposed notional and existing exposure fit equity × leverage."""
        values = (position_size, entry_price, self.account_balance, self.leverage)
        if not all(pd.notna(value) for value in values):
            return False
        if position_size <= 0 or entry_price <= 0 or self.account_balance <= 0 or self.leverage <= 0:
            return False

        exposure = self.current_exposure if current_exposure is None else max(0.0, current_exposure)
        total_notional = exposure + position_size * entry_price
        if total_notional > self.account_balance * self.leverage:
            return False

        limits = self.exchange_limits
        if limits is None:
            return True
        if not limits:
            return False
        qty_step = float(limits.get("step_size", 0) or 0)
        min_qty = float(limits.get("min_qty", 0) or 0)
        max_qty = float(limits.get("max_qty", 0) or 0)
        min_notional = float(limits.get("min_notional", 0) or 0)
        max_notional = float(limits.get("max_notional", 0) or 0)
        if position_size < min_qty or (max_qty > 0 and position_size > max_qty):
            return False
        if qty_step > 0:
            step_count = position_size / qty_step
            if abs(step_count - round(step_count)) > 1e-8:
                return False
        proposed_notional = position_size * entry_price
        if proposed_notional < min_notional or (max_notional > 0 and proposed_notional > max_notional):
            return False

        brackets = limits.get("leverage_brackets", [])
        if not brackets:
            return False
        applicable = next(
            (item for item in brackets if total_notional <= float(item.get("notional_cap", 0))),
            None,
        )
        if applicable is None or self.leverage > float(applicable.get("initial_leverage", 0)):
            return False
        return True

    def atr_stop_loss(self, df: pd.DataFrame) -> pd.Series:
        raise NotImplementedError

    def swing_stop_loss(self, df: pd.DataFrame) -> pd.Series:
        raise NotImplementedError

    def dynamic_risk(self) -> float:
        raise NotImplementedError

    def kelly_criterion(self) -> float:
        raise NotImplementedError

    def portfolio_risk(self) -> Dict:
        raise NotImplementedError

    def daily_loss_check(self) -> bool:
        raise NotImplementedError

    def volatility_adjustment(self) -> float:
        raise NotImplementedError
