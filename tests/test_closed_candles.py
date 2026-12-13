import pandas as pd
import pytest

from main import filter_closed_candles


def test_filter_closed_candles_excludes_future_close_times():
    df = pd.DataFrame({
        "open_time": [1, 2, 3],
        "close_time": [900, 1000, 1100],
    })
    result = filter_closed_candles(df, now_ms=1000)
    assert result["open_time"].tolist() == [1, 2]


def test_filter_closed_candles_rejects_missing_close_time():
    with pytest.raises(ValueError, match="close_time"):
        filter_closed_candles(pd.DataFrame({"close": [1.0]}), now_ms=1000)
