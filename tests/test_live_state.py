import pytest

from trading.live_state import mark_processed, was_processed


def test_live_candle_id_persists_for_deduplication(tmp_path):
    state = tmp_path / "live.json"
    assert not was_processed("candle-x", state)
    mark_processed("candle-x", state, mode="demo")
    assert was_processed("candle-x", state, mode="demo")
    assert not was_processed("candle-y", state, mode="demo")
    assert not was_processed("candle-x", state, mode="live")


def test_corrupt_live_state_fails_closed(tmp_path):
    state = tmp_path / "live.json"
    live_state = state.with_name("live_live.json")
    live_state.write_text("not-json", encoding="utf-8")
    with pytest.raises(RuntimeError, match="refusing to place another order"):
        was_processed("candle-z", state, mode="live")
