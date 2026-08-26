"""
=========================================================
IBSMTS - Reports Layer Test Suite
=========================================================
"""

import os
from pathlib import Path
import pandas as pd
import pytest

from reports.statistics import StatisticsEngine
from reports.trade_report import TradeReport
from reports.performance_report import PerformanceReport


class TestStatisticsEngine:
    """Unit tests for StatisticsEngine."""

    def test_empty_trades(self):
        engine = StatisticsEngine()
        stats = engine.calculate([])
        assert stats["total_trades"] == 0
        assert stats["win_rate_pct"] == 0.0
        assert stats["net_profit"] == 0.0

    def test_statistics_calculation_accuracy(self):
        engine = StatisticsEngine(initial_capital=10000.0)
        trades = [
            {"pnl": 100.0, "direction": "BUY", "r_multiple": 2.0},
            {"pnl": -50.0, "direction": "BUY", "r_multiple": -1.0},
            {"pnl": 200.0, "direction": "SELL", "r_multiple": 4.0},
            {"pnl": -50.0, "direction": "SELL", "r_multiple": -1.0},
            {"pnl": 0.0, "direction": "BUY", "r_multiple": 0.0},
        ]
        stats = engine.calculate(trades)

        assert stats["total_trades"] == 5
        assert stats["winning_trades"] == 2
        assert stats["losing_trades"] == 2
        assert stats["breakeven_trades"] == 1
        assert stats["win_rate_pct"] == 40.0
        assert stats["gross_profit"] == 300.0
        assert stats["gross_loss"] == 100.0
        assert stats["net_profit"] == 200.0
        assert stats["profit_factor"] == 3.0
        assert stats["average_win"] == 150.0
        assert stats["average_loss"] == 50.0
        assert stats["win_loss_ratio"] == 3.0
        assert stats["return_on_capital_pct"] == 2.0
        assert stats["r_multiples"]["available"] is True
        assert stats["r_multiples"]["total_r"] == 4.0

    def test_drawdown_calculation(self):
        engine = StatisticsEngine(initial_capital=1000.0)
        trades = [
            {"pnl": 100.0},   # Equity: 1100, Peak: 1100, DD: 0
            {"pnl": -220.0},  # Equity: 880,  Peak: 1100, DD: 220 (20%)
            {"pnl": 500.0},   # Equity: 1380, Peak: 1380, DD: 0
        ]
        stats = engine.calculate(trades)
        assert stats["max_drawdown_dollars"] == 220.0
        assert stats["max_drawdown_pct"] == 20.0

    def test_consecutive_streaks(self):
        engine = StatisticsEngine()
        trades = [
            {"pnl": 10.0},
            {"pnl": 20.0},
            {"pnl": 30.0},
            {"pnl": -10.0},
            {"pnl": -20.0},
            {"pnl": 10.0},
        ]
        stats = engine.calculate(trades)
        assert stats["max_consecutive_wins"] == 3
        assert stats["max_consecutive_losses"] == 2


class TestTradeReport:
    """Unit tests for TradeReport."""

    def test_add_trade_and_filter(self):
        report = TradeReport()
        report.add_trade(
            symbol="BTCUSDT",
            direction="BUY",
            entry_price=50000.0,
            exit_price=51000.0,
            size=0.1,
            stop_loss=49500.0,
            setup_type="OrderBlock",
        )
        report.add_trade(
            symbol="ETHUSDT",
            direction="SELL",
            entry_price=3000.0,
            exit_price=3050.0,
            size=1.0,
            stop_loss=3100.0,
            setup_type="LiquiditySweep",
        )

        assert report.trade_count == 2

        btc_trades = report.filter(symbol="BTCUSDT")
        assert len(btc_trades) == 1
        assert btc_trades[0]["setup_type"] == "OrderBlock"
        assert btc_trades[0]["pnl"] == 100.0
        assert btc_trades[0]["r_multiple"] == 2.0

        wins = report.filter(winning_only=True)
        assert len(wins) == 1

        losses = report.filter(losing_only=True)
        assert len(losses) == 1

    def test_export_csv_and_json(self, tmp_path):
        report = TradeReport()
        report.add_trade(
            symbol="BTCUSDT",
            direction="BUY",
            entry_price=50000.0,
            exit_price=51000.0,
            size=0.1,
        )

        csv_file = tmp_path / "journal.csv"
        json_file = tmp_path / "journal.json"

        assert report.export_csv(csv_file) is True
        assert csv_file.exists()

        assert report.export_json(json_file) is True
        assert json_file.exists()


class TestPerformanceReport:
    """Unit tests for PerformanceReport generator."""

    def test_generate_markdown_and_html(self, tmp_path):
        trades = [
            {"pnl": 150.0, "direction": "BUY", "symbol": "BTCUSDT"},
            {"pnl": -50.0, "direction": "BUY", "symbol": "BTCUSDT"},
            {"pnl": 300.0, "direction": "SELL", "symbol": "BTCUSDT"},
        ]
        reporter = PerformanceReport(trades=trades, initial_capital=10000.0)

        md = reporter.generate_markdown()
        assert "# IBSMTS - Institutional Performance Report" in md
        assert "$400.00" in md  # Net profit

        html_path = tmp_path / "report.html"
        html = reporter.generate_html(html_path)
        assert "IBSMTS Institutional Performance Report" in html
        assert html_path.exists()

        saved = reporter.save_all(output_dir=tmp_path, base_name="test_run")
        assert saved["markdown"].exists()
        assert saved["html"].exists()
        assert saved["json"].exists()
