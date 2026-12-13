import pandas as pd

from engine.risk_manager import RiskManager


def test_unconfirmed_signal_is_not_allowed():
    df = pd.DataFrame({"signal": ["BUY"], "close": [50000.0], "confirmed": [False]})
    result = RiskManager(account_balance=10000, leverage=10).calculate(df)
    assert not bool(result.loc[0, "trade_allowed"])


def test_confirmation_required_when_column_missing():
    df = pd.DataFrame({"signal": ["BUY"], "close": [50000.0]})
    result = RiskManager(account_balance=10000, leverage=10).calculate(df)
    assert not bool(result.loc[0, "trade_allowed"])


def test_current_exposure_cannot_exceed_leverage_limit():
    df = pd.DataFrame({"signal": ["BUY"], "close": [50000.0], "confirmed": [True]})
    # Existing exposure uses the full $100,000 leveraged limit.
    result = RiskManager(
        account_balance=10000,
        leverage=10,
        current_exposure=100000,
    ).calculate(df)
    assert not bool(result.loc[0, "trade_allowed"])


def test_sequential_signals_share_one_exposure_budget():
    df = pd.DataFrame({
        "signal": ["BUY", "BUY"],
        "close": [50000.0, 50000.0],
        "confirmed": [True, True],
    })
    result = RiskManager(
        account_balance=1000,
        risk_percent=100,
        leverage=2,
    ).calculate(df)
    # Risk-derived order size is 4 BTC ($200,000 notional) and cannot fit $2,000.
    assert not result["trade_allowed"].any()
