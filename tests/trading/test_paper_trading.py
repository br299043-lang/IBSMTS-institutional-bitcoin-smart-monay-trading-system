"""
=========================================================
IBSMTS - Paper Trading Engine Test Suite
=========================================================
"""

from pathlib import Path
import pytest
from trading.paper_trading import PaperAccount, PaperPosition, PaperTradingEngine


class TestPaperPosition:

    def test_long_pnl_positive(self):
        pos = PaperPosition(1, "BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0, "2026-01-01")
        assert pos.current_pnl(51000.0) == pytest.approx(100.0)

    def test_long_pnl_negative(self):
        pos = PaperPosition(1, "BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0, "2026-01-01")
        assert pos.current_pnl(49000.0) == pytest.approx(-100.0)

    def test_short_pnl_positive(self):
        pos = PaperPosition(2, "BTCUSDT", "SELL", 50000.0, 0.1, 50500.0, 49000.0, "2026-01-01")
        assert pos.current_pnl(49000.0) == pytest.approx(100.0)

    def test_tp_hit_long(self):
        pos = PaperPosition(1, "BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0, "2026-01-01")
        result = pos.check_exit(high=51100.0, low=49800.0)
        assert result == "TP"

    def test_sl_hit_long(self):
        pos = PaperPosition(1, "BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0, "2026-01-01")
        result = pos.check_exit(high=50200.0, low=49400.0)
        assert result == "SL"

    def test_tp_hit_short(self):
        pos = PaperPosition(2, "BTCUSDT", "SELL", 50000.0, 0.1, 50500.0, 49000.0, "2026-01-01")
        result = pos.check_exit(high=50300.0, low=48900.0)
        assert result == "TP"

    def test_sl_hit_short(self):
        pos = PaperPosition(2, "BTCUSDT", "SELL", 50000.0, 0.1, 50500.0, 49000.0, "2026-01-01")
        result = pos.check_exit(high=50600.0, low=49800.0)
        assert result == "SL"

    def test_no_exit(self):
        pos = PaperPosition(1, "BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0, "2026-01-01")
        result = pos.check_exit(high=50500.0, low=49600.0)
        assert result is None


class TestPaperAccount:

    def test_open_position(self):
        account = PaperAccount(initial_balance=10000.0)
        pos = account.open_position("BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0)
        assert pos is not None
        assert len(account.open_positions) == 1

    def test_max_positions_limit(self):
        account = PaperAccount(initial_balance=10000.0, max_open_positions=2)
        account.open_position("BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0)
        account.open_position("BTCUSDT", "BUY", 50100.0, 0.1, 49600.0, 51100.0)
        result = account.open_position("BTCUSDT", "BUY", 50200.0, 0.1, 49700.0, 51200.0)
        assert result is None
        assert len(account.open_positions) == 2

    def test_close_long_tp_updates_balance(self):
        account = PaperAccount(initial_balance=10000.0)
        pos = account.open_position("BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0)
        record = account.close_position(pos, 51000.0, "TP")
        assert record["pnl"] == pytest.approx(100.0)
        assert account.balance == pytest.approx(10100.0)
        assert account.total_trades == 1

    def test_close_long_sl_updates_balance(self):
        account = PaperAccount(initial_balance=10000.0)
        pos = account.open_position("BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0)
        record = account.close_position(pos, 49500.0, "SL")
        assert record["pnl"] == pytest.approx(-50.0)
        assert account.balance == pytest.approx(9950.0)

    def test_win_rate_calculation(self):
        account = PaperAccount(initial_balance=10000.0)
        # 2 wins, 1 loss
        for pnl, balance_adj in [(100.0, 100.0), (50.0, 50.0), (-50.0, -50.0)]:
            pos = account.open_position("BTCUSDT", "BUY", 50000.0, 0.1, 49500.0, 51000.0)
            account.close_position(pos, 50000.0 + pnl / 0.1, "TP" if pnl > 0 else "SL")
        assert account.win_rate == pytest.approx(66.7, abs=0.1)


class TestPaperTradingEngine:

    def test_process_buy_signal(self, tmp_path):
        engine = PaperTradingEngine(
            initial_balance=10000.0,
            session_file=tmp_path / "session.json",
            load_session=False,
        )
        engine.process_candle(
            signal="BUY",
            current_price=50000.0,
            candle_high=50200.0,
            candle_low=49800.0,
            stop_loss=49500.0,
            take_profit=51000.0,
            position_size=0.1,
            trade_allowed=True,
        )
        assert len(engine.open_positions) == 1

    def test_wait_signal_no_position(self, tmp_path):
        engine = PaperTradingEngine(
            initial_balance=10000.0,
            session_file=tmp_path / "session.json",
            load_session=False,
        )
        engine.process_candle(
            signal="WAIT",
            current_price=50000.0,
            candle_high=50200.0,
            candle_low=49800.0,
            stop_loss=49500.0,
            take_profit=51000.0,
            position_size=0.1,
            trade_allowed=False,
        )
        assert len(engine.open_positions) == 0

    def test_tp_auto_close(self, tmp_path):
        engine = PaperTradingEngine(
            initial_balance=10000.0,
            session_file=tmp_path / "session.json",
            load_session=False,
        )
        # Open a BUY position
        engine.process_candle(
            signal="BUY",
            current_price=50000.0,
            candle_high=50100.0,
            candle_low=49900.0,
            stop_loss=49500.0,
            take_profit=51000.0,
            position_size=0.1,
            trade_allowed=True,
        )
        assert len(engine.open_positions) == 1

        # Next candle hits TP
        events = engine.process_candle(
            signal="WAIT",
            current_price=51100.0,
            candle_high=51100.0,
            candle_low=50900.0,
            stop_loss=0.0,
            take_profit=0.0,
            position_size=0.0,
            trade_allowed=False,
        )
        assert len(engine.open_positions) == 0
        assert len(events) == 1
        assert events[0]["exit_reason"] == "TP"
        assert events[0]["pnl"] > 0

    def test_duplicate_candle_does_not_open_second_position(self, tmp_path):
        session_path = tmp_path / "session.json"
        engine = PaperTradingEngine(
            initial_balance=10000.0,
            session_file=session_path,
            load_session=False,
        )
        inputs = dict(
            signal="BUY",
            current_price=50000.0,
            candle_high=50100.0,
            candle_low=49900.0,
            stop_loss=49500.0,
            take_profit=51000.0,
            position_size=0.1,
            trade_allowed=True,
            candle_id="candle-1",
        )
        engine.process_candle(**inputs)
        engine.process_candle(**inputs)
        assert len(engine.open_positions) == 1

        restored = PaperTradingEngine(
            initial_balance=10000.0,
            session_file=session_path,
            load_session=True,
        )
        restored.process_candle(**inputs)
        assert len(restored.open_positions) == 1

    def test_session_persistence(self, tmp_path):
        session_path = tmp_path / "session.json"
        engine1 = PaperTradingEngine(
            initial_balance=10000.0,
            session_file=session_path,
            load_session=False,
        )
        engine1.account.balance = 10500.0
        engine1.save_session()

        engine2 = PaperTradingEngine(
            initial_balance=10000.0,
            session_file=session_path,
            load_session=True,
        )
        assert engine2.account.balance == pytest.approx(10500.0)
