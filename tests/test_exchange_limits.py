from engine.risk_manager import RiskManager


def test_exchange_limit_reader_extracts_filters_and_brackets():
    from data.exchange_limits import get_futures_symbol_limits

    class Client:
        def futures_exchange_info(self):
            return {"symbols": [{"symbol": "BTCUSDT", "filters": [
                {"filterType": "MARKET_LOT_SIZE", "stepSize": "0.001", "minQty": "0.001", "maxQty": "100"},
                {"filterType": "MIN_NOTIONAL", "notional": "5"},
            ]}]}

        def futures_leverage_bracket(self, symbol):
            return [{"symbol": symbol, "brackets": [
                {"notionalCap": "50000", "initialLeverage": 20},
                {"notionalCap": "250000", "initialLeverage": 10},
            ]}]

    limits = get_futures_symbol_limits(Client(), "BTCUSDT")
    assert limits["step_size"] == 0.001
    assert limits["min_notional"] == 5
    assert limits["leverage_brackets"][1]["initial_leverage"] == 10


def test_exchange_lot_size_and_notional_limits_reject_bad_order():
    rm = RiskManager(
        account_balance=10000,
        leverage=10,
        exchange_limits={
            "step_size": 0.01,
            "min_qty": 0.01,
            "max_qty": 5,
            "min_notional": 10,
            "max_notional": 100000,
            "leverage_brackets": [{"notional_cap": 100000, "initial_leverage": 5}],
        },
    )
    assert not rm.validate_trade(0.015, 1000)  # not aligned to step size
    assert not rm.validate_trade(0.1, 1000)  # exceeds the tier's leverage cap
    rm.leverage = 5
    assert rm.validate_trade(0.1, 1000)  # valid quantity and tier


def test_missing_exchange_metadata_fails_closed_when_requested():
    rm = RiskManager(account_balance=10000, leverage=10, exchange_limits={})
    assert not rm.validate_trade(0.1, 1000)
