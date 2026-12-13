import pytest

from trading.live_futures_executor import LiveFuturesExecutor


class FakeClient:
    def __init__(self, fail_protection=False, endpoint="https://testnet.binancefuture.com/fapi"):
        self.FUTURES_URL = endpoint
        self.calls = []
        self.cancelled = []
        self.fail_protection = fail_protection

    def futures_create_order(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail_protection and kwargs["type"] == "TAKE_PROFIT_MARKET":
            raise RuntimeError("simulated protective order failure")
        return {"orderId": len(self.calls)}

    def futures_cancel_order(self, **kwargs):
        self.cancelled.append(kwargs)
        return {"status": "CANCELED"}


def _enable_live(monkeypatch):
    monkeypatch.setattr("trading.live_futures_executor.BINANCE_API_KEY", "test-key")
    monkeypatch.setattr("trading.live_futures_executor.BINANCE_API_SECRET", "test-secret")
    monkeypatch.setattr("trading.live_futures_executor.DEMO_TRADING_ENABLED", True)
    monkeypatch.setattr("trading.live_futures_executor.DEMO_TEST_VERIFIED", False)
    monkeypatch.setattr("trading.live_futures_executor.LIVE_TRADING_ENABLED", True)
    monkeypatch.setattr("trading.live_futures_executor.USE_TESTNET", True)


def test_bracket_submits_entry_stop_and_target(monkeypatch):
    _enable_live(monkeypatch)
    client = FakeClient()
    orders = LiveFuturesExecutor(client, mode="demo").open_bracket("BTCUSDT", "BUY", 0.01, 100, 95, 110)
    assert [call["type"] for call in client.calls] == ["MARKET", "STOP_MARKET", "TAKE_PROFIT_MARKET"]
    assert orders["entry"]["orderId"] == 1
    assert client.calls[1]["closePosition"] is True


def test_live_order_requires_explicit_enable_and_credentials(monkeypatch):
    monkeypatch.setattr("trading.live_futures_executor.BINANCE_API_KEY", "")
    monkeypatch.setattr("trading.live_futures_executor.BINANCE_API_SECRET", "")
    monkeypatch.setattr("trading.live_futures_executor.DEMO_TRADING_ENABLED", True)
    monkeypatch.setattr("trading.live_futures_executor.USE_TESTNET", True)
    with pytest.raises(RuntimeError, match="API key"):
        LiveFuturesExecutor(FakeClient(), mode="demo").open_bracket("BTCUSDT", "BUY", 0.01, 100, 95, 110)

    monkeypatch.setattr("trading.live_futures_executor.BINANCE_API_KEY", "test-key")
    monkeypatch.setattr("trading.live_futures_executor.BINANCE_API_SECRET", "test-secret")
    monkeypatch.setattr("trading.live_futures_executor.DEMO_TRADING_ENABLED", False)
    with pytest.raises(RuntimeError, match="BINANCE_DEMO_TRADING_ENABLED"):
        LiveFuturesExecutor(FakeClient(), mode="demo").open_bracket("BTCUSDT", "BUY", 0.01, 100, 95, 110)


def test_bad_bracket_orientation_is_refused(monkeypatch):
    _enable_live(monkeypatch)
    with pytest.raises(ValueError, match="Long bracket"):
        LiveFuturesExecutor(FakeClient(), mode="demo").open_bracket("BTCUSDT", "BUY", 0.01, 100, 105, 95)


def test_modes_refuse_mismatched_endpoints_and_live_requires_demo_verification(monkeypatch):
    from trading.live_futures_executor import LiveFuturesExecutor

    with pytest.raises(RuntimeError, match="endpoint mismatch"):
        LiveFuturesExecutor(FakeClient(endpoint="https://fapi.binance.com/fapi"), mode="demo")

    with pytest.raises(RuntimeError, match="endpoint mismatch"):
        LiveFuturesExecutor(FakeClient(), mode="live")

    monkeypatch.setattr("trading.live_futures_executor.BINANCE_API_KEY", "key")
    monkeypatch.setattr("trading.live_futures_executor.BINANCE_API_SECRET", "secret")
    monkeypatch.setattr("trading.live_futures_executor.USE_TESTNET", False)
    monkeypatch.setattr("trading.live_futures_executor.LIVE_TRADING_ENABLED", True)
    monkeypatch.setattr("trading.live_futures_executor.DEMO_TEST_VERIFIED", False)
    production_client = FakeClient(endpoint="https://fapi.binance.com/fapi")
    with pytest.raises(RuntimeError, match="demo mode first"):
        LiveFuturesExecutor(production_client, mode="live").open_bracket("BTCUSDT", "BUY", 0.01, 100, 95, 110)
    assert not production_client.calls


def test_protection_failure_cancels_orphan_and_submits_emergency_close(monkeypatch):
    _enable_live(monkeypatch)
    client = FakeClient(fail_protection=True)
    with pytest.raises(RuntimeError, match="protective order failure"):
        LiveFuturesExecutor(client, mode="demo").open_bracket("BTCUSDT", "BUY", 0.01, 100, 95, 110)
    assert client.cancelled == [{"symbol": "BTCUSDT", "orderId": 2}]
    assert client.calls[-1]["reduceOnly"] is True
    assert client.calls[-1]["side"] == "SELL"
