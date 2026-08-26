"""
=========================================================
IBSMTS - Institutional Binance WebSocket Stream Handler
Version: 5.0
=========================================================
"""

from __future__ import annotations

import json
import threading
import time
from typing import Any, Callable, Dict, List, Optional

import websocket

from config import SYMBOL, TIMEFRAME
from utils.logger import get_logger

logger = get_logger("WEBSOCKET")


class WebSocketClient:
    """Institutional Real-Time Binance WebSocket Stream Manager.

    Handles real-time klines, tickers, and mini-tickers streaming
    with thread-safe callbacks, buffering, and auto-reconnect.
    """

    BASE_WS_URL = "wss://stream.binance.com:9443/ws"
    TESTNET_WS_URL = "wss://testnet.binance.vision/ws"

    def __init__(
        self,
        symbol: str = SYMBOL,
        interval: str = TIMEFRAME,
        use_testnet: bool = False,
        auto_reconnect: bool = True,
        reconnect_delay: float = 5.0,
    ) -> None:
        """Initialize WebSocket Client."""
        self.symbol = symbol.lower()
        self.interval = interval
        self.use_testnet = use_testnet
        self.auto_reconnect = auto_reconnect
        self.reconnect_delay = reconnect_delay

        self._ws: Optional[websocket.WebSocketApp] = None
        self._thread: Optional[threading.Thread] = None
        self._is_running = False
        self._kline_callbacks: List[Callable[[Dict[str, Any]], None]] = []
        self._ticker_callbacks: List[Callable[[Dict[str, Any]], None]] = []
        self._latest_kline: Dict[str, Any] = {}
        self._latest_ticker: Dict[str, Any] = {}
        self._lock = threading.Lock()

    @property
    def is_running(self) -> bool:
        """Return whether WebSocket is actively streaming."""
        return self._is_running

    def add_kline_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Register a callback for incoming kline updates."""
        if callable(callback):
            self._kline_callbacks.append(callback)

    def add_ticker_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Register a callback for incoming ticker updates."""
        if callable(callback):
            self._ticker_callbacks.append(callback)

    def get_latest_kline(self) -> Dict[str, Any]:
        """Return the latest parsed kline dictionary (thread-safe)."""
        with self._lock:
            return dict(self._latest_kline)

    def get_latest_ticker(self) -> Dict[str, Any]:
        """Return the latest parsed ticker dictionary (thread-safe)."""
        with self._lock:
            return dict(self._latest_ticker)

    def _get_stream_url(self) -> str:
        """Construct Binance WebSocket stream URL."""
        base = self.TESTNET_WS_URL if self.use_testnet else self.BASE_WS_URL
        stream_name = f"{self.symbol}@kline_{self.interval}"
        return f"{base}/{stream_name}"

    def _on_message(self, ws: Any, message: str) -> None:
        """Handle incoming WebSocket message."""
        try:
            data = json.loads(message)
            event_type = data.get("e")

            if event_type == "kline":
                kline = data.get("k", {})
                parsed_kline = {
                    "open_time": kline.get("t"),
                    "close_time": kline.get("T"),
                    "symbol": kline.get("s"),
                    "interval": kline.get("i"),
                    "open": float(kline.get("o", 0.0)),
                    "high": float(kline.get("h", 0.0)),
                    "low": float(kline.get("l", 0.0)),
                    "close": float(kline.get("c", 0.0)),
                    "volume": float(kline.get("v", 0.0)),
                    "is_closed": bool(kline.get("x", False)),
                    "trades": int(kline.get("n", 0)),
                }

                with self._lock:
                    self._latest_kline = parsed_kline

                for cb in self._kline_callbacks:
                    try:
                        cb(parsed_kline)
                    except Exception as err:
                        logger.error(f"Error executing kline callback: {err}")

            elif event_type in ("24hrTicker", "ticker"):
                parsed_ticker = {
                    "symbol": data.get("s"),
                    "price_change": float(data.get("p", 0.0)),
                    "price_change_pct": float(data.get("P", 0.0)),
                    "last_price": float(data.get("c", 0.0)),
                    "high_price": float(data.get("h", 0.0)),
                    "low_price": float(data.get("l", 0.0)),
                    "volume": float(data.get("v", 0.0)),
                }

                with self._lock:
                    self._latest_ticker = parsed_ticker

                for cb in self._ticker_callbacks:
                    try:
                        cb(parsed_ticker)
                    except Exception as err:
                        logger.error(f"Error executing ticker callback: {err}")

        except Exception as e:
            logger.exception(f"Error parsing WebSocket message: {e}")

    def _on_error(self, ws: Any, error: Any) -> None:
        """Handle WebSocket error."""
        logger.error(f"WebSocket error: {error}")

    def _on_close(self, ws: Any, close_status_code: Any, close_msg: Any) -> None:
        """Handle WebSocket close."""
        logger.warning(f"WebSocket connection closed (code: {close_status_code}, msg: {close_msg}).")
        self._is_running = False

    def _on_open(self, ws: Any) -> None:
        """Handle WebSocket open."""
        self._is_running = True
        logger.info(f"WebSocket connected for stream: {self.symbol}@kline_{self.interval}")

    def _run_socket(self) -> None:
        """Socket event loop with auto-reconnect."""
        while self._is_running:
            try:
                url = self._get_stream_url()
                self._ws = websocket.WebSocketApp(
                    url,
                    on_open=self._on_open,
                    on_message=self._on_message,
                    on_error=self._on_error,
                    on_close=self._on_close,
                )
                self._ws.run_forever(ping_interval=30, ping_timeout=10)
            except Exception as e:
                logger.exception(f"WebSocket loop exception: {e}")

            if not self.auto_reconnect or not self._is_running:
                break

            logger.info(f"Reconnecting WebSocket in {self.reconnect_delay} seconds...")
            time.sleep(self.reconnect_delay)

    def start(self) -> None:
        """Start WebSocket listener in a background daemon thread."""
        if self._is_running:
            logger.warning("WebSocket is already running.")
            return

        self._is_running = True
        self._thread = threading.Thread(target=self._run_socket, daemon=True, name="IBSMTS-WebSocket")
        self._thread.start()
        logger.info("WebSocket listener thread started.")

    def stop(self) -> None:
        """Stop WebSocket connection and background thread."""
        self._is_running = False
        if self._ws:
            try:
                self._ws.close()
            except Exception as e:
                logger.error(f"Error closing WebSocket: {e}")
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("WebSocket listener stopped.")
