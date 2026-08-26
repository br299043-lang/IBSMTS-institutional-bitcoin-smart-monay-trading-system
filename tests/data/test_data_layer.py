"""
=========================================================
IBSMTS - Data Layer Test Suite
=========================================================
"""

import os
from unittest.mock import MagicMock, patch
import pandas as pd
import pytest

from data.market_data import MarketData
from data.historical_data import HistoricalData
from data.websocket import WebSocketClient


class TestMarketData:
    """Unit tests for MarketData."""

    def test_market_data_init(self):
        md = MarketData()
        assert md.client is not None

    def test_get_klines_with_mock_client(self):
        mock_binance = MagicMock()
        mock_binance.client.get_klines.return_value = [
            [
                1704067200000, "42000.0", "42500.0", "41800.0", "42300.0", "100.5",
                1704068100000, "4250000.0", 500, "50.0", "2100000.0", "0"
            ]
        ]
        md = MarketData(client=mock_binance)
        df = md.get_klines(symbol="BTCUSDT", interval="15m", limit=1)

        assert not df.empty
        assert len(df) == 1
        assert df["open"].iloc[0] == 42000.0
        assert df["high"].iloc[0] == 42500.0
        assert df["low"].iloc[0] == 41800.0
        assert df["close"].iloc[0] == 42300.0
        assert df["volume"].iloc[0] == 100.5

    def test_get_klines_datetime_index(self):
        mock_binance = MagicMock()
        mock_binance.client.get_klines.return_value = [
            [
                1704067200000, "42000.0", "42500.0", "41800.0", "42300.0", "100.5",
                1704068100000, "4250000.0", 500, "50.0", "2100000.0", "0"
            ]
        ]
        md = MarketData(client=mock_binance)
        df = md.get_klines(symbol="BTCUSDT", interval="15m", limit=1, set_datetime_index=True)

        assert isinstance(df.index, pd.DatetimeIndex)

    def test_get_klines_empty_on_error(self):
        mock_binance = MagicMock()
        mock_binance.client.get_klines.side_effect = Exception("Network timeout")
        md = MarketData(client=mock_binance)
        df = md.get_klines()

        assert df.empty


class TestHistoricalData:
    """Unit tests for HistoricalData manager."""

    def test_historical_download_range_mock(self, tmp_path):
        mock_md = MagicMock()
        batch_1 = pd.DataFrame({
            "open_time": [1704067200000, 1704068100000],
            "open": [42000.0, 42100.0],
            "high": [42200.0, 42300.0],
            "low": [41900.0, 42000.0],
            "close": [42100.0, 42200.0],
            "volume": [10.0, 15.0],
        })
        mock_md.get_klines.side_effect = [batch_1, pd.DataFrame()]

        hd = HistoricalData(cache_dir=tmp_path, market_data=mock_md)
        df = hd.download_range(
            symbol="BTCUSDT",
            interval="15m",
            start_date=1704067200000,
            end_date=1704069000000,
            use_cache=True,
            save_format="csv",
        )

        assert len(df) == 2
        assert list(tmp_path.glob("*.csv"))


class TestWebSocketClient:
    """Unit tests for WebSocketClient."""

    def test_ws_client_init(self):
        client = WebSocketClient(symbol="BTCUSDT", interval="15m")
        assert client.symbol == "btcusdt"
        assert client.interval == "15m"
        assert not client.is_running

    def test_ws_callbacks(self):
        client = WebSocketClient(symbol="BTCUSDT", interval="15m")
        received = []

        def my_kline_cb(data):
            received.append(data)

        client.add_kline_callback(my_kline_cb)

        # Simulate on_message with kline
        msg = "{\"e\":\"kline\",\"k\":{\"t\":1704067200000,\"T\":1704068100000,\"s\":\"BTCUSDT\",\"i\":\"15m\",\"o\":\"42000.0\",\"h\":\"42500.0\",\"l\":\"41800.0\",\"c\":\"42300.0\",\"v\":\"100.0\",\"x\":true,\"n\":50}}"
        client._on_message(None, msg)

        assert len(received) == 1
        assert received[0]["close"] == 42300.0
        assert received[0]["is_closed"] is True
        assert client.get_latest_kline()["close"] == 42300.0
