"""
=========================================================
IBSMTS - Institutional Performance Statistics Engine
Version: 5.0
=========================================================
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger("STATISTICS")


class StatisticsEngine:
    """Vectorized Institutional Trading Performance Statistics Engine.

    Calculates comprehensive trade performance, drawdown, risk-adjusted returns,
    and expectancy using high-performance NumPy & Pandas operations.
    """

    def __init__(self, initial_capital: float = 10000.0, risk_free_rate: float = 0.0) -> None:
        """Initialize Statistics Engine.

        Parameters
        ----------
        initial_capital : float
            Starting balance for portfolio equity tracking (default 10,000.0).
        risk_free_rate : float
            Annualized risk-free rate for Sharpe ratio calculation (default 0.0).
        """
        self.initial_capital = float(initial_capital)
        self.risk_free_rate = float(risk_free_rate)

    def calculate(
        self,
        trades: Union[pd.DataFrame, List[Dict[str, Any]]],
    ) -> Dict[str, Any]:
        """Compute all trading performance statistics.

        Parameters
        ----------
        trades : pd.DataFrame or list of dicts
            Trades containing at minimum 'pnl' or ('entry_price', 'exit_price', 'size', 'direction').

        Returns
        -------
        dict
            Dictionary of calculated performance metrics.
        """
        if isinstance(trades, list):
            if not trades:
                return self._empty_statistics()
            df = pd.DataFrame(trades)
        elif isinstance(trades, pd.DataFrame):
            if trades.empty:
                return self._empty_statistics()
            df = trades.copy()
        else:
            logger.error("Invalid trades input type; expected DataFrame or list of dicts.")
            return self._empty_statistics()

        try:
            # Ensure PnL column exists
            df = self._ensure_pnl(df)
            pnl_series = df["pnl"].to_numpy(dtype=float)

            total_trades = len(pnl_series)
            if total_trades == 0:
                return self._empty_statistics()

            # Win / Loss / Breakeven splits
            wins = pnl_series[pnl_series > 0]
            losses = pnl_series[pnl_series < 0]
            breakeven = pnl_series[pnl_series == 0]

            win_count = len(wins)
            loss_count = len(losses)
            be_count = len(breakeven)

            win_rate = (win_count / total_trades) * 100.0
            loss_rate = (loss_count / total_trades) * 100.0

            # Profit metrics
            gross_profit = float(np.sum(wins)) if win_count > 0 else 0.0
            gross_loss = float(abs(np.sum(losses))) if loss_count > 0 else 0.0
            net_profit = float(np.sum(pnl_series))
            return_on_capital = (net_profit / self.initial_capital) * 100.0

            profit_factor = (
                (gross_profit / gross_loss) if gross_loss > 0 else (999.0 if gross_profit > 0 else 0.0)
            )

            avg_win = float(np.mean(wins)) if win_count > 0 else 0.0
            avg_loss = float(abs(np.mean(losses))) if loss_count > 0 else 0.0
            win_loss_ratio = (avg_win / avg_loss) if avg_loss > 0 else (999.0 if avg_win > 0 else 0.0)

            # Expectancy
            p_win = win_count / total_trades
            p_loss = loss_count / total_trades
            expectancy = (p_win * avg_win) - (p_loss * avg_loss)
            expectancy_ratio = (expectancy / avg_loss) if avg_loss > 0 else 0.0

            # Consecutive streak analysis
            consecutive_wins, consecutive_losses = self._calculate_streaks(pnl_series)

            # Equity Curve & Drawdown
            equity_curve = self.initial_capital + np.cumsum(pnl_series)
            running_max = np.maximum.accumulate(equity_curve)
            drawdown_dollars = running_max - equity_curve
            drawdown_pct = (drawdown_dollars / running_max) * 100.0

            max_drawdown_dollars = float(np.max(drawdown_dollars))
            max_drawdown_pct = float(np.max(drawdown_pct))
            avg_drawdown_pct = float(np.mean(drawdown_pct[drawdown_pct > 0])) if np.any(drawdown_pct > 0) else 0.0

            # Risk-Adjusted Returns (Sharpe, Sortino, Calmar)
            pnl_returns = pnl_series / self.initial_capital
            mean_return = np.mean(pnl_returns)
            std_return = np.std(pnl_returns)

            sharpe_ratio = (
                float((mean_return - self.risk_free_rate) / std_return * np.sqrt(total_trades))
                if std_return > 1e-9
                else 0.0
            )

            downside_losses = pnl_returns[pnl_returns < 0]
            downside_std = np.std(downside_losses) if len(downside_losses) > 0 else 0.0
            sortino_ratio = (
                float(mean_return / downside_std * np.sqrt(total_trades))
                if downside_std > 1e-9
                else (999.0 if mean_return > 0 else 0.0)
            )

            calmar_ratio = (
                float(return_on_capital / max_drawdown_pct)
                if max_drawdown_pct > 0
                else (999.0 if return_on_capital > 0 else 0.0)
            )

            # Long vs Short Breakdown
            direction_stats = self._direction_breakdown(df)

            # R-Multiple Analysis
            r_stats = self._r_multiple_analysis(df)

            stats = {
                "total_trades": total_trades,
                "winning_trades": win_count,
                "losing_trades": loss_count,
                "breakeven_trades": be_count,
                "win_rate_pct": round(win_rate, 2),
                "loss_rate_pct": round(loss_rate, 2),
                "gross_profit": round(gross_profit, 2),
                "gross_loss": round(gross_loss, 2),
                "net_profit": round(net_profit, 2),
                "return_on_capital_pct": round(return_on_capital, 2),
                "profit_factor": round(profit_factor, 2),
                "average_trade_pnl": round(float(np.mean(pnl_series)), 2),
                "average_win": round(avg_win, 2),
                "average_loss": round(avg_loss, 2),
                "win_loss_ratio": round(win_loss_ratio, 2),
                "expectancy": round(expectancy, 2),
                "expectancy_ratio": round(expectancy_ratio, 2),
                "max_consecutive_wins": consecutive_wins,
                "max_consecutive_losses": consecutive_losses,
                "max_drawdown_dollars": round(max_drawdown_dollars, 2),
                "max_drawdown_pct": round(max_drawdown_pct, 2),
                "avg_drawdown_pct": round(avg_drawdown_pct, 2),
                "sharpe_ratio": round(sharpe_ratio, 2),
                "sortino_ratio": round(sortino_ratio, 2),
                "calmar_ratio": round(calmar_ratio, 2),
                "long_trades": direction_stats["long"],
                "short_trades": direction_stats["short"],
                "r_multiples": r_stats,
            }

            logger.info(
                f"Statistics computed | Trades={total_trades} | WinRate={win_rate:.1f}% | "
                f"NetPnL=${net_profit:.2f} | PF={profit_factor:.2f} | MaxDD={max_drawdown_pct:.1f}%"
            )
            return stats

        except Exception as e:
            logger.exception(f"Error computing performance statistics: {e}")
            return self._empty_statistics()

    def _ensure_pnl(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ensure standard 'pnl' column is populated."""
        if "pnl" not in df.columns:
            if all(col in df.columns for col in ["entry_price", "exit_price", "size"]):
                multiplier = np.where(df.get("direction", "BUY").str.upper().isin(["BUY", "LONG"]), 1, -1)
                df["pnl"] = (df["exit_price"] - df["entry_price"]) * df["size"] * multiplier
                if "fee" in df.columns:
                    df["pnl"] -= df["fee"]
            else:
                df["pnl"] = 0.0
        return df

    def _calculate_streaks(self, pnl_array: np.ndarray) -> tuple[int, int]:
        """Compute max consecutive winning and losing streaks."""
        max_wins = 0
        max_losses = 0
        curr_wins = 0
        curr_losses = 0

        for val in pnl_array:
            if val > 0:
                curr_wins += 1
                curr_losses = 0
                max_wins = max(max_wins, curr_wins)
            elif val < 0:
                curr_losses += 1
                curr_wins = 0
                max_losses = max(max_losses, curr_losses)
            else:
                curr_wins = 0
                curr_losses = 0

        return max_wins, max_losses

    def _direction_breakdown(self, df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
        """Calculate breakdown by Long and Short directions."""
        if "direction" not in df.columns:
            return {"long": {"count": 0, "win_rate": 0.0, "pnl": 0.0}, "short": {"count": 0, "win_rate": 0.0, "pnl": 0.0}}

        is_long = df["direction"].astype(str).str.upper().isin(["BUY", "LONG"])
        long_df = df[is_long]
        short_df = df[~is_long]

        def _dir_stats(d: pd.DataFrame) -> Dict[str, Any]:
            if d.empty:
                return {"count": 0, "win_rate": 0.0, "pnl": 0.0}
            p = d["pnl"].to_numpy()
            return {
                "count": len(d),
                "win_rate": round(float(np.mean(p > 0) * 100.0), 2),
                "pnl": round(float(np.sum(p)), 2),
            }

        return {"long": _dir_stats(long_df), "short": _dir_stats(short_df)}

    def _r_multiple_analysis(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate R-Multiple statistics if risk or r_multiple column is available."""
        if "r_multiple" in df.columns:
            r_series = df["r_multiple"].dropna().to_numpy(dtype=float)
        elif "risk_amount" in df.columns and "pnl" in df.columns:
            risk = df["risk_amount"].to_numpy(dtype=float)
            risk = np.where(risk > 0, risk, 1.0)
            r_series = df["pnl"].to_numpy(dtype=float) / risk
        else:
            return {"available": False, "total_r": 0.0, "average_r": 0.0, "max_r": 0.0}

        if len(r_series) == 0:
            return {"available": False, "total_r": 0.0, "average_r": 0.0, "max_r": 0.0}

        return {
            "available": True,
            "total_r": round(float(np.sum(r_series)), 2),
            "average_r": round(float(np.mean(r_series)), 2),
            "max_r": round(float(np.max(r_series)), 2),
            "min_r": round(float(np.min(r_series)), 2),
        }

    def _empty_statistics(self) -> Dict[str, Any]:
        """Return standardized empty statistics payload."""
        return {
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "breakeven_trades": 0,
            "win_rate_pct": 0.0,
            "loss_rate_pct": 0.0,
            "gross_profit": 0.0,
            "gross_loss": 0.0,
            "net_profit": 0.0,
            "return_on_capital_pct": 0.0,
            "profit_factor": 0.0,
            "average_trade_pnl": 0.0,
            "average_win": 0.0,
            "average_loss": 0.0,
            "win_loss_ratio": 0.0,
            "expectancy": 0.0,
            "expectancy_ratio": 0.0,
            "max_consecutive_wins": 0,
            "max_consecutive_losses": 0,
            "max_drawdown_dollars": 0.0,
            "max_drawdown_pct": 0.0,
            "avg_drawdown_pct": 0.0,
            "sharpe_ratio": 0.0,
            "sortino_ratio": 0.0,
            "calmar_ratio": 0.0,
            "long_trades": {"count": 0, "win_rate": 0.0, "pnl": 0.0},
            "short_trades": {"count": 0, "win_rate": 0.0, "pnl": 0.0},
            "r_multiples": {"available": False, "total_r": 0.0, "average_r": 0.0, "max_r": 0.0},
        }
