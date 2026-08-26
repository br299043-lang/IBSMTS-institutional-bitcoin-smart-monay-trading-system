"""Focused causal tests for the V5 Break of Structure engine."""

from __future__ import annotations

import pandas as pd

from smc.bos import BreakOfStructure


LEGACY_BOS_COLUMNS = {
    "bos",
    "bos_direction",
    "bos_price",
    "bos_level",
    "bos_strength",
    "bos_confirmed",
    "bos_type",
    "last_bos",
    "last_bos_direction",
}

V5_TIMING_COLUMNS = {
    "bos_origin_index",
    "bos_swing_confirmation_index",
    "bos_event_index",
    "bos_swing_type",
}


def _frame(closes, index=None) -> pd.DataFrame:
    """Create a valid OHLC frame with room above and below every close."""

    if index is None:
        index = pd.RangeIndex(len(closes))
    return pd.DataFrame(
        {
            "open": closes,
            "high": [close + 1.0 for close in closes],
            "low": [close - 1.0 for close in closes],
            "close": closes,
        },
        index=index,
    )


def _with_swings(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result["swing_high"] = False
    result["swing_low"] = False
    result["swing_high_price"] = pd.NA
    result["swing_low_price"] = pd.NA
    result["swing_high_origin"] = pd.NA
    result["swing_low_origin"] = pd.NA
    return result


def test_bullish_bos_uses_confirmed_swing_level_and_event_timing():
    df = _with_swings(_frame([9.0, 10.0, 11.0, 12.0]))
    df.loc[1, "swing_high"] = True
    df.loc[1, "swing_high_price"] = 11.0
    df.loc[1, "swing_high_origin"] = 0

    result = BreakOfStructure().detect(df)

    assert not result.loc[:2, "bos_confirmed"].any()
    assert result.loc[3, "bos"] == "Bullish BOS"
    assert result.loc[3, "bos_level"] == 11.0
    assert result.loc[3, "bos_price"] == 12.0
    assert result.loc[3, "bos_origin_index"] == 0
    assert result.loc[3, "bos_swing_confirmation_index"] == 1
    assert result.loc[3, "bos_event_index"] == 3
    assert result.loc[3, "bos_swing_type"] == "HIGH"


def test_bearish_bos_uses_confirmed_swing_level():
    df = _with_swings(_frame([11.0, 10.0, 9.0, 8.0]))
    df.loc[1, "swing_low"] = True
    df.loc[1, "swing_low_price"] = 9.0
    df.loc[1, "swing_low_origin"] = 0

    result = BreakOfStructure().detect(df)

    assert result.loc[3, "bos"] == "Bearish BOS"
    assert result.loc[3, "bos_direction"] == "Bearish"
    assert result.loc[3, "bos_level"] == 9.0
    assert result.loc[3, "bos_swing_type"] == "LOW"


def test_bos_does_not_leak_future_breaks_into_earlier_rows():
    df = _with_swings(_frame([9.0, 10.0, 11.0, 12.0]))
    df.loc[1, "swing_high"] = True
    df.loc[1, "swing_high_price"] = 11.0

    partial = BreakOfStructure().detect(df.iloc[:3])
    complete = BreakOfStructure().detect(df)

    assert not partial["bos_confirmed"].any()
    assert not complete.loc[:2, "bos_confirmed"].any()
    assert bool(complete.loc[3, "bos_confirmed"])


def test_bos_supports_timestamp_indexes_without_label_arithmetic():
    index = pd.date_range("2026-02-01", periods=4, freq="h", tz="UTC")
    df = _with_swings(_frame([9.0, 10.0, 11.0, 12.0], index=index))
    df.loc[index[1], "swing_high"] = True
    df.loc[index[1], "swing_high_price"] = 11.0
    df.loc[index[1], "swing_high_origin"] = index[0]

    result = BreakOfStructure().detect(df)

    assert result.loc[index[3], "bos"] == "Bullish BOS"
    assert result.loc[index[3], "bos_origin_index"] == index[0]
    assert result.loc[index[3], "bos_swing_confirmation_index"] == index[1]


def test_bos_emits_once_for_repeated_closes_through_one_level():
    df = _with_swings(_frame([9.0, 10.0, 11.0, 12.0, 13.0, 14.0]))
    df.loc[1, "swing_high"] = True
    df.loc[1, "swing_high_price"] = 11.0

    result = BreakOfStructure().detect(df)

    assert result["bos_confirmed"].sum() == 1
    assert result.loc[3, "bos"] == "Bullish BOS"
    assert result.loc[4, "bos"] == ""
    assert result.loc[5, "last_bos"] == "Bullish BOS"


def test_bos_handles_missing_or_malformed_swing_input_cleanly():
    missing_swings = BreakOfStructure().detect(_frame([9.0, 10.0]))
    malformed = _with_swings(_frame([9.0, 10.0, 12.0]))
    malformed.loc[1, "swing_high"] = True

    malformed_result = BreakOfStructure().detect(malformed)

    assert LEGACY_BOS_COLUMNS.issubset(missing_swings.columns)
    assert not missing_swings["bos_confirmed"].any()
    assert not malformed_result["bos_confirmed"].any()


def test_bos_preserves_expected_output_columns_and_insufficient_history():
    result = BreakOfStructure().detect(_with_swings(_frame([10.0])))

    assert LEGACY_BOS_COLUMNS.issubset(result.columns)
    assert V5_TIMING_COLUMNS.issubset(result.columns)
    assert result.loc[0, "bos"] == ""
    assert not bool(result.loc[0, "bos_confirmed"])
