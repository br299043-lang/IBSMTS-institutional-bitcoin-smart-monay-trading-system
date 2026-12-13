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
    assert not result["trade_allowed"].any()


def test_quantity_and_protective_prices_align_to_exchange_steps():
    df = pd.DataFrame({"signal": ["BUY"], "close": [100.03], "confirmed": [True]})
    limits = {
        "step_size": 0.01,
        "min_qty": 0.01,
        "max_qty": 10,
        "min_notional": 1,
        "tick_size": 0.05,
        "leverage_brackets": [{"notional_cap": 100000, "initial_leverage": 20}],
    }
    result = RiskManager(
        account_balance=100,
        risk_percent=1,
        leverage=10,
        exchange_limits=limits,
    ).calculate(df)
    quantity = result.iloc[0]["position_size"]
    stop = result.iloc[0]["stop_loss"]
    target = result.iloc[0]["take_profit"]
    assert abs(quantity / 0.01 - round(quantity / 0.01)) < 1e-8
    assert abs(stop / 0.05 - round(stop / 0.05)) < 1e-8
    assert abs(target / 0.05 - round(target / 0.05)) < 1e-8
    assert bool(result.iloc[0]["trade_allowed"])
