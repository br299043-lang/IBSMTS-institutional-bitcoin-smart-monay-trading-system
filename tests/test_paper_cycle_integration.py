import pandas as pd

import main
from trading.paper_trading import PaperTradingEngine


def test_closed_candle_to_confirmed_paper_entry_and_duplicate_rejection(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "ConfluenceEngine", lambda: type("Detector", (), {"detect": lambda self, frame: frame})())
    monkeypatch.setattr(main, "SignalGenerator", lambda: type("Generator", (), {"generate": lambda self, frame: frame})())
    monkeypatch.setattr(main, "ACCOUNT_RISK_PERCENT", 1.0)
    monkeypatch.setattr(main, "LEVERAGE", 10)

    candles = pd.DataFrame({
        "open_time": [100, 200],
        "close_time": [1000, 1100],
        "signal": ["BUY", "BUY"],
        "confirmed": [True, False],
        "close": [100.0, 100.0],
        "high": [101.0, 101.0],
        "low": [99.0, 99.0],
        "confluence_score": [90.0, 90.0],
        "signal_strength": ["strong", "strong"],
        "market_bias": ["Bullish", "Bullish"],
        "bos": ["Bullish BOS", "Bullish BOS"],
        "choch": ["Bullish CHoCH", "Bullish CHoCH"],
        "discount_zone": [True, True],
        "premium_zone": [False, False],
    })
    closed = main.filter_closed_candles(candles, now_ms=1050)
    assert closed["open_time"].tolist() == [100]
    risked = main.run_engine_pipeline(closed, account_balance=10000.0)
    assert bool(risked.iloc[-1]["confirmed"])
    assert bool(risked.iloc[-1]["trade_allowed"])

    engine = PaperTradingEngine(session_file=tmp_path / "paper.json", load_session=False)
    main.run_paper_trading_cycle(risked, engine, {})
    main.run_paper_trading_cycle(risked, engine, {})
    assert len(engine.open_positions) == 1
    assert engine.account.last_processed_candle_id == "100"


def test_unconfirmed_signal_does_not_reach_paper_entry(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "ConfluenceEngine", lambda: type("Detector", (), {"detect": lambda self, frame: frame})())
    monkeypatch.setattr(main, "SignalGenerator", lambda: type("Generator", (), {"generate": lambda self, frame: frame})())
    monkeypatch.setattr(main, "ConfirmationEngine", lambda: type("Confirmation", (), {"confirm": lambda self, frame: frame.assign(confirmed=False)})())
    monkeypatch.setattr(main, "ACCOUNT_RISK_PERCENT", 1.0)
    monkeypatch.setattr(main, "LEVERAGE", 10)

    frame = pd.DataFrame({
        "open_time": [100], "signal": ["BUY"], "close": [100.0],
        "high": [101.0], "low": [99.0], "confluence_score": [90.0],
        "signal_strength": ["strong"], "market_bias": ["Bullish"],
    })
    result = main.run_engine_pipeline(frame, account_balance=10000.0)
    engine = PaperTradingEngine(session_file=tmp_path / "paper.json", load_session=False)
    main.run_paper_trading_cycle(result, engine, {})
    assert not bool(result.iloc[-1]["trade_allowed"])
    assert not engine.open_positions
