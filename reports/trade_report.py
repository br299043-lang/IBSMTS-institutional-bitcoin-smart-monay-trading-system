"""
=========================================================
IBSMTS - Institutional Trade Journal & Report Manager
Version: 5.0
=========================================================
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from reports.statistics import StatisticsEngine
from utils.logger import get_logger

logger = get_logger("TRADE_REPORT")


class TradeReport:
    """Institutional Trade Journal and Historical Log Manager.

    Maintains structured record of executed trades, setups, R-multiples,
    fees, and timestamps with flexible query and export capabilities.
    """

    def __init__(self, trades: Optional[Union[List[Dict[str, Any]], pd.DataFrame]] = None) -> None:
        """Initialize TradeReport with optional pre-existing trades."""
        self._trades: List[Dict[str, Any]] = []
        if trades is not None:
            self.load_trades(trades)
        self.stats_engine = StatisticsEngine()

    @property
    def trade_count(self) -> int:
        """Return the number of recorded trades."""
        return len(self._trades)

    def add_trade(
        self,
        symbol: str,
        direction: str,
        entry_price: float,
        exit_price: float,
        size: float,
        entry_time: Optional[Union[str, datetime, int]] = None,
        exit_time: Optional[Union[str, datetime, int]] = None,
        pnl: Optional[float] = None,
        fee: float = 0.0,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        setup_type: str = "UNKNOWN",
        confluence_score: float = 0.0,
        notes: str = "",
        **extra: Any,
    ) -> Dict[str, Any]:
        """Record an executed trade in the journal."""
        dir_clean = direction.upper().strip()
        multiplier = 1.0 if dir_clean in ("BUY", "LONG") else -1.0

        calculated_pnl = (
            pnl if pnl is not None else ((exit_price - entry_price) * size * multiplier - fee)
        )

        risk_amount = abs(entry_price - stop_loss) * size if stop_loss is not None else None
        r_multiple = (
            round(calculated_pnl / risk_amount, 2)
            if (risk_amount is not None and risk_amount > 0)
            else None
        )

        trade_record: Dict[str, Any] = {
            "trade_id": len(self._trades) + 1,
            "symbol": symbol.upper(),
            "direction": dir_clean,
            "entry_price": float(entry_price),
            "exit_price": float(exit_price),
            "size": float(size),
            "entry_time": str(entry_time or datetime.now()),
            "exit_time": str(exit_time or datetime.now()),
            "pnl": round(float(calculated_pnl), 4),
            "fee": round(float(fee), 4),
            "stop_loss": float(stop_loss) if stop_loss is not None else None,
            "take_profit": float(take_profit) if take_profit is not None else None,
            "risk_amount": round(float(risk_amount), 4) if risk_amount is not None else None,
            "r_multiple": r_multiple,
            "setup_type": setup_type,
            "confluence_score": round(float(confluence_score), 2),
            "notes": notes,
        }
        trade_record.update(extra)

        self._trades.append(trade_record)
        logger.info(
            f"Logged trade #{trade_record['trade_id']} | {symbol} {dir_clean} | "
            f"PnL=${trade_record['pnl']} | Setup={setup_type}"
        )
        return trade_record

    def load_trades(self, trades: Union[List[Dict[str, Any]], pd.DataFrame]) -> None:
        """Bulk load trades from a list of dicts or DataFrame."""
        if isinstance(trades, pd.DataFrame):
            self._trades = trades.to_dict(orient="records")
        elif isinstance(trades, list):
            self._trades = [dict(t) for t in trades]
        logger.info(f"Loaded {len(self._trades)} trades into journal.")

    def to_dataframe(self) -> pd.DataFrame:
        """Export trades to a clean Pandas DataFrame."""
        return pd.DataFrame(self._trades)

    def filter(
        self,
        symbol: Optional[str] = None,
        direction: Optional[str] = None,
        setup_type: Optional[str] = None,
        winning_only: bool = False,
        losing_only: bool = False,
    ) -> List[Dict[str, Any]]:
        """Filter trades by symbol, direction, setup, or outcome."""
        filtered = self._trades

        if symbol:
            filtered = [t for t in filtered if t.get("symbol") == symbol.upper()]
        if direction:
            filtered = [t for t in filtered if t.get("direction") == direction.upper()]
        if setup_type:
            filtered = [t for t in filtered if t.get("setup_type") == setup_type]
        if winning_only:
            filtered = [t for t in filtered if t.get("pnl", 0.0) > 0]
        if losing_only:
            filtered = [t for t in filtered if t.get("pnl", 0.0) < 0]

        return filtered

    def get_statistics(self) -> Dict[str, Any]:
        """Compute performance statistics on the journal."""
        return self.stats_engine.calculate(self._trades)

    def export_csv(self, filepath: Union[str, Path]) -> bool:
        """Save trade journal to a CSV file."""
        try:
            df = self.to_dataframe()
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(filepath, index=False)
            logger.info(f"Exported {len(df)} trades to CSV: {filepath}")
            return True
        except Exception as e:
            logger.exception(f"Error exporting CSV to {filepath}: {e}")
            return False

    def export_json(self, filepath: Union[str, Path]) -> bool:
        """Save trade journal to a JSON file."""
        try:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(self._trades, f, indent=2)
            logger.info(f"Exported {len(self._trades)} trades to JSON: {filepath}")
            return True
        except Exception as e:
            logger.exception(f"Error exporting JSON to {filepath}: {e}")
            return False
