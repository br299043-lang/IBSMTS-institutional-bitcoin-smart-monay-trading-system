"""
=========================================================
IBSMTS - Institutional Market Data Handler
Version: 5.0
=========================================================
"""

from __future__ import annotations

from typing import Optional

import pandas as pd

from config import SYMBOL, TIMEFRAME
from data.binance_client import BinanceClient
from utils.logger import get_logger

logger = get_logger("MARKET_DATA")


class MarketData:
    """Institutional Market Data Downloader & Handler."""

    def __init__(self, client: Optional[BinanceClient] = None) -> None:
        """Initialize MarketData with an optional BinanceClient."""
        self.client = client if client is not None else BinanceClient()

    def get_klines(
        self,
        symbol: str = SYMBOL,
        interval: str = TIMEFRAME,
        limit: int = 500,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        set_datetime_index: bool = False,
    ) -> pd.DataFrame:
        """Download OHLCV candles from Binance.

        Parameters
        ----------
        symbol : str
            Trading pair symbol (e.g. 'BTCUSDT').
        interval : str
            Kline interval (e.g. '15m', '1h', '1d').
        limit : int
            Number of candles to download (max 1000 per request).
        start_time : int, optional
            Start timestamp in milliseconds.
        end_time : int, optional
            End timestamp in milliseconds.
        set_datetime_index : bool
            Whether to parse and set open_time as DatetimeIndex.

        Returns
        -------
        pd.DataFrame
            Cleaned and typed OHLCV DataFrame.
        """
        try:
            params: dict[str, object] = {
                "symbol": symbol,
                "interval": interval,
                "limit": limit,
            }
            if start_time is not None:
                params["startTime"] = start_time
            if end_time is not None:
                params["endTime"] = end_time

            klines = self.client.client.get_klines(**params)

            if not klines:
                logger.warning(f"No klines returned for {symbol} ({interval}).")
                return pd.DataFrame()

            columns = [
                "open_time",
                "open",
                "high",
                "low",
                "close",
                "volume",
                "close_time",
                "quote_volume",
                "trades",
                "tb_base",
                "tb_quote",
                "ignore",
            ]

            df = pd.DataFrame(klines, columns=columns)

            numeric_columns = [
                "open",
                "high",
                "low",
                "close",
                "volume",
                "quote_volume",
                "trades",
                "tb_base",
                "tb_quote",
            ]

            for col in numeric_columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

            df["open_time"] = pd.to_numeric(df["open_time"], errors="coerce")
            df["close_time"] = pd.to_numeric(df["close_time"], errors="coerce")

            if set_datetime_index:
                df["datetime"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
                df.set_index("datetime", inplace=True)

            logger.info(f"Downloaded {len(df)} candles for {symbol} ({interval}).")
            return df

        except Exception as e:
            logger.exception(f"Market Data Error for {symbol}: {e}")
            return pd.DataFrame()

    def get_latest_price(self, symbol: str = SYMBOL) -> Optional[float]:
        """Fetch real-time latest price for a symbol."""
        try:
            return self.client.get_symbol_price(symbol)
        except Exception as e:
            logger.exception(f"Error fetching latest price for {symbol}: {e}")
            return None