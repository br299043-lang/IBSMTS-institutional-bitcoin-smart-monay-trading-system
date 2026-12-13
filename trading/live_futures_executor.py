"""USD-M order executor with separate demo and production safety gates."""

from __future__ import annotations

from typing import Any

from config import BINANCE_API_KEY, BINANCE_API_SECRET, DEMO_TEST_VERIFIED, DEMO_TRADING_ENABLED, LIVE_TRADING_ENABLED, USE_TESTNET
from data.binance_client import PRODUCTION_FUTURES_URL, TESTNET_FUTURES_URL
from utils.logger import get_logger

logger = get_logger("FUTURES_EXECUTOR")


class LiveFuturesExecutor:
    """Use explicitly selected testnet/demo or production endpoint."""

    def __init__(self, client: Any, mode: str):
        if mode not in {"demo", "live"}:
            raise ValueError("executor mode must be demo or live")
        self.client = client
        self.mode = mode
        expected_url = TESTNET_FUTURES_URL if mode == "demo" else PRODUCTION_FUTURES_URL
        if not str(getattr(client, "FUTURES_URL", "")).startswith(expected_url):
            raise RuntimeError(f"{mode} mode endpoint mismatch; refusing to submit orders")

    def _check_enabled(self) -> None:
        if not BINANCE_API_KEY or not BINANCE_API_SECRET:
            raise RuntimeError("Set the Binance API key and secret before trading")
        enabled = DEMO_TRADING_ENABLED if self.mode == "demo" else LIVE_TRADING_ENABLED
        if not enabled:
            flag = "BINANCE_DEMO_TRADING_ENABLED" if self.mode == "demo" else "BINANCE_LIVE_TRADING_ENABLED"
            raise RuntimeError(f"Set {flag}=true to enable {self.mode} orders")
        if self.mode == "demo" and not USE_TESTNET:
            raise RuntimeError("Demo mode requires BINANCE_USE_TESTNET=true")
        if self.mode == "live" and USE_TESTNET:
            raise RuntimeError("Live mode requires BINANCE_USE_TESTNET=false")
        if self.mode == "live" and not DEMO_TEST_VERIFIED:
            raise RuntimeError("Run and verify demo mode first; set BINANCE_DEMO_VERIFIED=true only after review")

    def configure(self, symbol: str, leverage: int) -> None:
        self._check_enabled()
        mode = self.client.futures_get_position_mode()
        if mode.get("dualSidePosition"):
            raise RuntimeError("Hedge mode is unsupported; switch Binance Futures to one-way mode")
        self.client.futures_change_leverage(symbol=symbol, leverage=leverage)

    def open_bracket(
        self,
        symbol: str,
        side: str,
        quantity: float,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
    ) -> dict:
        self._check_enabled()
        side = side.upper()
        if side not in {"BUY", "SELL"} or quantity <= 0:
            raise ValueError("Invalid side or quantity")
        if entry_price <= 0 or stop_loss <= 0 or take_profit <= 0:
            raise ValueError("Entry price, stop loss and take profit must be positive")
        if side == "BUY" and not stop_loss < entry_price < take_profit:
            raise ValueError("Long bracket must satisfy stop_loss < entry_price < take_profit")
        if side == "SELL" and not take_profit < entry_price < stop_loss:
            raise ValueError("Short bracket must satisfy take_profit < entry_price < stop_loss")

        exit_side = "SELL" if side == "BUY" else "BUY"
        entry = self.client.futures_create_order(
            symbol=symbol, side=side, type="MARKET", quantity=quantity
        )
        if not entry or entry.get("status") not in {"FILLED", "NEW", None}:
            raise RuntimeError("Entry order was rejected or returned an unknown status")
        try:
            stop = self.client.futures_create_order(
                symbol=symbol, side=exit_side, type="STOP_MARKET",
                stopPrice=str(stop_loss), closePosition=True, workingType="MARK_PRICE",
            )
            if not stop:
                raise RuntimeError("Stop-loss order was rejected")
            target = self.client.futures_create_order(
                symbol=symbol, side=exit_side, type="TAKE_PROFIT_MARKET",
                stopPrice=str(take_profit), closePosition=True, workingType="MARK_PRICE",
            )
            if not target:
                raise RuntimeError("Take-profit order was rejected")
        except Exception:
            if "stop" in locals() and stop.get("orderId") is not None:
                try:
                    self.client.futures_cancel_order(symbol=symbol, orderId=stop["orderId"])
                except Exception:
                    logger.exception("Could not cancel orphaned stop order")
            try:
                self.client.futures_create_order(
                    symbol=symbol, side=exit_side, type="MARKET",
                    quantity=quantity, reduceOnly=True,
                )
            except Exception:
                logger.exception("Emergency reduce-only close failed")
            raise

        logger.warning(
            "%s Futures bracket placed: %s quantity=%s entry_id=%s stop_id=%s target_id=%s",
            self.mode.upper(), side, quantity, entry.get("orderId"), stop.get("orderId"), target.get("orderId"),
        )
        return {"entry": entry, "stop": stop, "take_profit": target}
