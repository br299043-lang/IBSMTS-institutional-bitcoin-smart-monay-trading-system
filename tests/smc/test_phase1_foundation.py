"""Focused tests for the causal V5 SMC foundation."""

from __future__ import annotations

import pandas as pd

from smc.market_structure import MarketStructure
from smc.schema import validate_ohlc_dataframe
from smc.swing import SwingDetector


def _frame(highs, lows, index=None) -> pd.DataFrame:
    """Create valid OHLC input with deliberately simple candle bodies."""

    if index is None:
        index = pd.RangeIndex(len(highs))

    return pd.DataFrame(
        {
            "open": [(high + low) / 2 for high, low in zip(highs, lows)],
            "high": highs,
            "low": lows,
            "close": [(high + low) / 2 for high, low in zip(highs, lows)],
        },
        index=index,
    )


def test_swing_is_emitted_on_confirmation_candle_not_pivot():
    df = _frame(
        highs=[10, 11, 15, 11, 10],
        lows=[8, 8, 9, 8, 8],
    )

    partial = SwingDetector(lookback=2).detect(df.iloc[:4])
    result = SwingDetector(lookback=2).detect(df)

    assert not partial["swing_high"].any()
    assert not result.loc[:3, "swing_high"].any()
    assert bool(result.loc[4, "swing_high"])
    assert result.loc[4, "swing_high_price"] == 15.0
    assert result.loc[4, "swing_high_origin"] == 2


def test_swing_supports_timestamp_index_without_label_arithmetic():
    index = pd.date_range("2026-01-01", periods=3, freq="h", tz="UTC")
    df = _frame(
        highs=[10, 15, 10],
        lows=[8, 9, 8],
        index=index,
    )

    result = SwingDetector(lookback=1).detect(df)

    assert bool(result.loc[index[2], "swing_high"])
    assert result.loc[index[2], "swing_high_price"] == 15.0
    assert result.loc[index[2], "swing_high_origin"] == index[1]


def test_swing_rejects_missing_required_columns_without_mutating_input():
    df = pd.DataFrame({"high": [10, 11, 10]})

    result = SwingDetector().detect(df)

    assert result is df
    assert "swing_high" not in df.columns


def test_shared_schema_rejects_invalid_ohlc_and_index_contracts():
    invalid_ohlc = pd.DataFrame(
        {
            "open": [10.0],
            "high": [9.0],
            "low": [8.0],
            "close": [10.0],
        }
    )
    duplicate_index = _frame(
        highs=[10, 11],
        lows=[8, 9],
        index=[1, 1],
    )

    assert not validate_ohlc_dataframe(invalid_ohlc).valid
    assert not validate_ohlc_dataframe(duplicate_index).valid


def test_market_structure_consumes_confirmed_swing_prices():
    df = _frame(
        highs=[10, 12, 10, 11, 13, 11, 10],
        lows=[8, 9, 7, 8, 9, 7, 6],
    )

    swings = SwingDetector(lookback=1).detect(df)
    result = MarketStructure().analyze(swings)

    # The second confirmed high is 13 at pivot index 4.  It is known and
    # therefore emitted at confirmation index 5, where it forms a HH.
    assert bool(result.loc[5, "swing_high"])
    assert result.loc[5, "structure"] == "HH"
    assert result.loc[5, "last_swing_high"] == 13.0
    assert result.loc[5, "trend"] == "Bullish"


def test_market_structure_requires_swing_detector_output():
    df = _frame(highs=[10, 11, 10], lows=[8, 9, 8])

    result = MarketStructure().analyze(df)

    assert list(result.columns) == list(df.columns)
    assert "structure" not in df.columns
