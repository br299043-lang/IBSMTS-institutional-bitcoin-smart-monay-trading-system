"""
=========================================================
IBSMTS - Institutional Paper Trading Engine
Version: 5.0
=========================================================

Paper Trading simulates real trade execution using live
Binance market prices but with ZERO real money risk.

Features:
  - Virtual account balance tracking
  - Market order simulation at current price
  - Automatic Stop Loss and Take Profit management
  - Full trade journal integration
  - Session persistence (paper_session.json)
  - Real-time PnL and equity curve tracking
=========================================================
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from utils.logger import get_logger

logger = get_logger("PAPER_TRADING")

SESSION_FILE = Path(__file__).resolve().parent / "paper_session.json"


class PaperPosition:
    """Represents a single open virtual position."""

    def __init__(
        self,
        trade_id: int,
        symbol: str,
        direction: str,
        entry_price: float,
        size: float,
        stop_loss: float,
        take_profit: float,
        entry_time: str,
        confluence_score: float = 0.0,
        setup_type: str = "SMC",
    ) -> None:
        self.trade_id = trade_id
        self.symbol = symbol
        self.direction = direction.upper()
        self.entry_price = entry_price
        self.size = size
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.entry_time = entry_time
        self.confluence_score = confluence_score
        self.setup_type = setup_type

    @property
    def is_long(self) -> bool:
        return self.direction in ("BUY", "LONG")

    def current_pnl(self, current_price: float) -> float:
        """Calculate unrealised PnL at current_price."""
        multiplier = 1.0 if self.is_long else -1.0
        return round((current_price - self.entry_price) * self.size * multiplier, 4)

    def check_exit(self, high: float, low: float) -> Optional[str]:
        """Check if SL or TP was hit on this candle. Returns 'SL', 'TP', or None."""
        if self.is_long:
            if low <= self.stop_loss:
                return "SL"
            if high >= self.take_profit:
                return "TP"
        else:
            if high >= self.stop_loss:
                return "SL"
            if low <= self.take_profit:
                return "TP"
        return None

    def exit_price(self, exit_reason: str) -> float:
        """Return the exit price based on SL or TP."""
        if exit_reason == "SL":
            return self.stop_loss
        return self.take_profit

    def to_dict(self) -> Dict[str, Any]:
        return {
            "trade_id": self.trade_id,
            "symbol": self.symbol,
            "direction": self.direction,
            "entry_price": self.entry_price,
            "size": self.size,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "entry_time": self.entry_time,
            "confluence_score": self.confluence_score,
            "setup_type": self.setup_type,
        }


class PaperAccount:
    """Virtual trading account for paper trading.

    Tracks balance, open positions, and closed trade history.
    """

    def __init__(
        self,
        initial_balance: float = 10000.0,
        max_open_positions: int = 3,
    ) -> None:
        self.initial_balance = float(initial_balance)
        self.balance = float(initial_balance)
        self.max_open_positions = max_open_positions
        self.open_positions: List[PaperPosition] = []
        self.closed_trades: List[Dict[str, Any]] = []
        self._trade_counter = 0
        self.last_processed_candle_id: Optional[str] = None

    @property
    def equity(self) -> float:
        """Current balance (closed PnL only — open positions not included until closed)."""
        return round(self.balance, 2)

    @property
    def total_trades(self) -> int:
        return len(self.closed_trades)

    @property
    def net_pnl(self) -> float:
        return round(self.balance - self.initial_balance, 2)

    @property
    def win_rate(self) -> float:
        if not self.closed_trades:
            return 0.0
        wins = sum(1 for t in self.closed_trades if t.get("pnl", 0) > 0)
        return round((wins / len(self.closed_trades)) * 100, 1)

    def can_open_position(self) -> bool:
        return len(self.open_positions) < self.max_open_positions

    def open_position(
        self,
        symbol: str,
        direction: str,
        entry_price: float,
        size: float,
        stop_loss: float,
        take_profit: float,
        confluence_score: float = 0.0,
        setup_type: str = "SMC",
    ) -> Optional[PaperPosition]:
        """Open a new virtual position."""
        if not self.can_open_position():
            logger.warning(f"Max open positions ({self.max_open_positions}) reached. Skipping.")
            return None

        self._trade_counter += 1
        pos = PaperPosition(
            trade_id=self._trade_counter,
            symbol=symbol,
            direction=direction,
            entry_price=entry_price,
            size=size,
            stop_loss=stop_loss,
            take_profit=take_profit,
            entry_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            confluence_score=confluence_score,
            setup_type=setup_type,
        )
        self.open_positions.append(pos)

        logger.info(
            f"[PAPER] OPEN #{pos.trade_id} | {symbol} {direction} | "
            f"Entry={entry_price:.2f} | SL={stop_loss:.2f} | TP={take_profit:.2f} | "
            f"Size={size:.6f} | Score={confluence_score:.0f}"
        )
        return pos

    def close_position(
        self,
        pos: PaperPosition,
        exit_price: float,
        exit_reason: str,
    ) -> Dict[str, Any]:
        """Close a position and record the trade."""
        pnl = pos.current_pnl(exit_price)
        self.balance += pnl
        self.open_positions.remove(pos)

        record = {
            "trade_id": pos.trade_id,
            "symbol": pos.symbol,
            "direction": pos.direction,
            "entry_price": pos.entry_price,
            "exit_price": exit_price,
            "size": pos.size,
            "stop_loss": pos.stop_loss,
            "take_profit": pos.take_profit,
            "entry_time": pos.entry_time,
            "exit_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "exit_reason": exit_reason,
            "pnl": round(pnl, 4),
            "confluence_score": pos.confluence_score,
            "setup_type": pos.setup_type,
        }
        self.closed_trades.append(record)

        emoji = "?" if pnl >= 0 else "?"
        logger.info(
            f"[PAPER] CLOSE #{pos.trade_id} | {pos.symbol} {pos.direction} | "
            f"Exit={exit_price:.2f} ({exit_reason}) | "
            f"PnL=${pnl:+.2f} {emoji} | Balance=${self.balance:.2f}"
        )
        return record

    def print_summary(self) -> None:
        """Print current account summary to console."""
        print("\n" + "=" * 60)
        print("  IBSMTS PAPER TRADING ACCOUNT SUMMARY")
        print("=" * 60)
        print(f"  Initial Balance   : ${self.initial_balance:>10,.2f}")
        print(f"  Current Balance   : ${self.balance:>10,.2f}")
        print(f"  Net PnL           : ${self.net_pnl:>+10,.2f}")
        print(f"  Return            :  {(self.net_pnl/self.initial_balance*100):>+9.2f}%")
        print(f"  Total Trades      :  {self.total_trades:>10}")
        print(f"  Win Rate          :  {self.win_rate:>9.1f}%")
        print(f"  Open Positions    :  {len(self.open_positions):>10}")
        print("=" * 60 + "\n")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "initial_balance": self.initial_balance,
            "balance": self.balance,
            "max_open_positions": self.max_open_positions,
            "trade_counter": self._trade_counter,
            "last_processed_candle_id": self.last_processed_candle_id,
            "open_positions": [p.to_dict() for p in self.open_positions],
            "closed_trades": self.closed_trades,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PaperAccount":
        account = cls(
            initial_balance=data["initial_balance"],
            max_open_positions=data.get("max_open_positions", 3),
        )
        account.balance = data["balance"]
        account._trade_counter = data.get("trade_counter", 0)
        account.last_processed_candle_id = data.get("last_processed_candle_id")
        account.closed_trades = data.get("closed_trades", [])
        for p_data in data.get("open_positions", []):
            pos = PaperPosition(**{k: v for k, v in p_data.items()})
            account.open_positions.append(pos)
        return account


class PaperTradingEngine:
    """Institutional Paper Trading Execution Engine.

    Processes risk-managed signals, simulates order fills at real
    Binance prices, manages SL/TP, and persists session to disk.
    """

    def __init__(
        self,
        initial_balance: float = 10000.0,
        max_open_positions: int = 3,
        session_file: Path = SESSION_FILE,
        load_session: bool = True,
    ) -> None:
        self.session_file = Path(session_file)

        if load_session and self.session_file.exists():
            self.account = self._load_session()
            logger.info(f"Loaded existing paper session: Balance=${self.account.balance:.2f} | Trades={self.account.total_trades}")
        else:
            self.account = PaperAccount(
                initial_balance=initial_balance,
                max_open_positions=max_open_positions,
            )
            logger.info(f"New paper session started | Initial Balance=${initial_balance:.2f}")

    def process_candle(
        self,
        signal: str,
        current_price: float,
        candle_high: float,
        candle_low: float,
        stop_loss: float,
        take_profit: float,
        position_size: float,
        symbol: str = "BTCUSDT",
        confluence_score: float = 0.0,
        trade_allowed: bool = True,
        setup_type: str = "SMC",
        candle_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Process one candle: check exits then check new entries.

        Parameters
        ----------
        signal : str
            BUY / SELL / WAIT from SignalGenerator.
        current_price : float
            Candle close price (used for new entries).
        candle_high / candle_low : float
            Candle H/L used to check SL/TP triggers.
        stop_loss / take_profit : float
            Risk Manager outputs.
        position_size : float
            Risk Manager output.
        trade_allowed : bool
            Risk Manager approval flag.

        Returns
        -------
        list of closed trade dicts (may be empty).
        """
        events: List[Dict[str, Any]] = []
        normalized_candle_id = str(candle_id) if candle_id is not None else None
        duplicate_candle = (
            normalized_candle_id is not None
            and normalized_candle_id == self.account.last_processed_candle_id
        )
        if duplicate_candle:
            logger.info("Skipping already processed candle %s", normalized_candle_id)
            return events

        # --- Step 1: Check all open positions for SL/TP on this candle ---
        for pos in list(self.open_positions):
            exit_reason = pos.check_exit(candle_high, candle_low)
            if exit_reason:
                record = self.account.close_position(
                    pos, pos.exit_price(exit_reason), exit_reason
                )
                events.append(record)

        # --- Step 2: Open new position if signal is valid ---
        if signal in ("BUY", "SELL") and trade_allowed and position_size > 0:
            self.account.open_position(
                symbol=symbol,
                direction=signal,
                entry_price=current_price,
                size=position_size,
                stop_loss=stop_loss,
                take_profit=take_profit,
                confluence_score=confluence_score,
                setup_type=setup_type,
            )

        if normalized_candle_id is not None:
            self.account.last_processed_candle_id = normalized_candle_id
        self.save_session()
        return events

    @property
    def open_positions(self) -> List[PaperPosition]:
        return self.account.open_positions

    @property
    def closed_trades(self) -> List[Dict[str, Any]]:
        return self.account.closed_trades

    def save_session(self) -> None:
        """Persist account state to disk."""
        try:
            self.session_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.session_file, "w", encoding="utf-8") as f:
                json.dump(self.account.to_dict(), f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save paper session: {e}")

    def _load_session(self) -> PaperAccount:
        try:
            with open(self.session_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            return PaperAccount.from_dict(data)
        except Exception as e:
            logger.warning(f"Could not load session ({e}). Starting fresh.")
            return PaperAccount()

    def reset_session(self) -> None:
        """Reset account and delete saved session."""
        self.account = PaperAccount(
            initial_balance=self.account.initial_balance,
            max_open_positions=self.account.max_open_positions,
        )
        if self.session_file.exists():
            self.session_file.unlink()
        logger.info("Paper session reset.")

    def print_summary(self) -> None:
        self.account.print_summary()
