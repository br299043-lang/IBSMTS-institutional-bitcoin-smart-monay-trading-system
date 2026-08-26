"""
=========================================================
IBSMTS - Institutional Historical Data Manager
Version: 5.0
=========================================================
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

import pandas as pd

from config import SYMBOL, TIMEFRAME
from data.binance_client import BinanceClient
from data.market_data import MarketData
from utils.logger import get_logger

logger = get_logger("HISTORICAL_DATA")


class HistoricalData:
    """Institutional Historical Data Downloader & Cache Manager.

    Provides multi-batch pagination for large date ranges, automated
    duplicate removal, and disk caching in CSV or Parquet format.
    """

    def __init__(
        self,
        cache_dir: Optional[Union[str, Path]] = None,
        market_data: Optional[MarketData] = None,
    ) -> None:
        """Initialize Historical Data Manager."""
        if cache_dir is None:
            self.cache_dir = Path(__file__).resolve().parent / "cache"
        else:
            self.cache_dir = Path(cache_dir)

        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.market_data = market_data if market_data is not None else MarketData()

    def download_range(
        self,
        symbol: str = SYMBOL,
        interval: str = TIMEFRAME,
        start_date: Union[str, datetime, int] = "2024-01-01",
        end_date: Optional[Union[str, datetime, int]] = None,
        batch_limit: int = 1000,
        use_cache: bool = True,
        save_format: str = "csv",
    ) -> pd.DataFrame:
        """Download historical candles over an extended date range.

        Parameters
        ----------
        symbol : str
            Trading pair symbol (e.g. 'BTCUSDT').
        interval : str
            Kline interval (e.g. '15m', '1h', '1d').
        start_date : str, datetime, or int
            Start datetime, ISO string (e.g. '2024-01-01'), or ms timestamp.
        end_date : str, datetime, or int, optional
            End datetime, ISO string, or ms timestamp (defaults to current time).
        batch_limit : int
            Number of candles fetched per API request (max 1000).
        use_cache : bool
            Whether to check and serve from disk cache.
        save_format : str
            Format for saving cache ('csv' or 'parquet').

        Returns
        -------
        pd.DataFrame
            Concatenated and sorted OHLCV DataFrame.
        """
        start_ts = self._to_timestamp_ms(start_date)
        end_ts = (
            self._to_timestamp_ms(end_date)
            if end_date is not None
            else int(datetime.now().timestamp() * 1000)
        )

        cache_filename = f"{symbol}_{interval}_{start_ts}_{end_ts}.{save_format}"
        cache_path = self.cache_dir / cache_filename

        if use_cache and cache_path.exists():
            try:
                logger.info(f"Loading cached historical data from {cache_path}")
                if save_format == "parquet":
                    return pd.read_parquet(cache_path)
                return pd.read_csv(cache_path)
            except Exception as e:
                logger.warning(f"Failed to read cache {cache_path}: {e}. Re-downloading.")

        logger.info(
            f"Downloading historical data for {symbol} ({interval}) "
            f"from {start_ts} to {end_ts} in batches of {batch_limit}..."
        )

        all_frames: list[pd.DataFrame] = []
        current_start = start_ts

        while current_start < end_ts:
            try:
                df_batch = self.market_data.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=batch_limit,
                    start_time=current_start,
                    end_time=end_ts,
                )

                if df_batch.empty:
                    logger.info("No more candles returned in current batch range.")
                    break

                all_frames.append(df_batch)

                last_open_time = int(df_batch["open_time"].iloc[-1])
                if last_open_time <= current_start:
                    break

                # Advance start time past the last candle
                current_start = last_open_time + 1

                logger.info(
                    f"Fetched batch: {len(df_batch)} candles. "
                    f"Total so far: {sum(len(f) for f in all_frames)}."
                )

                if len(df_batch) < batch_limit:
                    break

            except Exception as e:
                logger.exception(f"Error downloading batch at timestamp {current_start}: {e}")
                break

        if not all_frames:
            logger.warning(f"Historical data download returned 0 candles for {symbol}.")
            return pd.DataFrame()

        full_df = pd.concat(all_frames, ignore_index=True)
        full_df.drop_duplicates(subset=["open_time"], inplace=True)
        full_df.sort_values(by="open_time", inplace=True)
        full_df.reset_index(drop=True, inplace=True)

        if use_cache:
            self._save_to_cache(full_df, cache_path, save_format)

        logger.info(
            f"Historical download complete: {len(full_df)} candles for {symbol} ({interval})."
        )
        return full_df

    def _save_to_cache(self, df: pd.DataFrame, path: Path, save_format: str) -> None:
        """Save DataFrame to disk cache."""
        try:
            if save_format == "parquet":
                df.to_parquet(path, index=False)
            else:
                df.to_csv(path, index=False)
            logger.info(f"Saved {len(df)} candles to cache: {path}")
        except Exception as e:
            logger.error(f"Failed to save cache to {path}: {e}")

    @staticmethod
    def _to_timestamp_ms(date_val: Union[str, datetime, int]) -> int:
        """Convert string, datetime, or int to millisecond timestamp."""
        if isinstance(date_val, int):
            # If in seconds, convert to ms
            return date_val * 1000 if date_val < 100_000_000_000 else date_val
        if isinstance(date_val, datetime):
            return int(date_val.timestamp() * 1000)
        if isinstance(date_val, str):
            dt = pd.to_datetime(date_val, utc=True)
            return int(dt.timestamp() * 1000)
        return int(datetime.now().timestamp() * 1000)
