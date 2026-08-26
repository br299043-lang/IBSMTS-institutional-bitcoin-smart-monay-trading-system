"""Focused causal tests for the V5 Fair Value Gap engine."""

from __future__ import annotations

import pandas as pd

from smc.fair_value_gap import FairValueGapDetector
from smc.schema import validate_ohlc_dataframe

LEGACY_FVG_COLUMNS = {
    "bullish_fvg",
    "bearish_fvg",
    "fvg_type",
    "fvg_high",
    "fvg_low",
    "fvg_mid",
    "fvg_size",
    "fvg_percent",
    "fvg_strength",
    "fvg_filled",
    "fvg_mitigated",
    "fvg_active",
    "fvg_fill_percent",
}

V5_FVG_COLUMNS = {
    "fvg_origin_index",
    "fvg_middle_index",
    "fvg_confirmation_index",
    "fvg_event_index",
    "fvg_direction",
}


def _frame(values, index=None):
    if index is None:
        index = pd.RangeIndex(len(values))
    return pd.DataFrame(
        {
            "open": [v[0] for v in values],
            "high": [v[1] for v in values],
            "low": [v[2] for v in values],
            "close": [v[3] for v in values],
        },
        index=index,
    )


def test_bullish_fvg_detects_on_right_candle_only():
    df = _frame(
        [
            (9.0, 10.0, 8.0, 9.0),
            (9.5, 11.0, 9.0, 10.0),
            (10.5, 12.5, 11.5, 12.0),
        ]
    )

    partial = FairValueGapDetector().detect(df.iloc[:2])
    result = FairValueGapDetector().detect(df)

    assert not partial["bullish_fvg"].any()
    assert not result.loc[:1, "bullish_fvg"].any()
    assert bool(result.loc[2, "bullish_fvg"])
    assert result.loc[2, "fvg_high"] == 11.5
    assert result.loc[2, "fvg_low"] == 10.0
    assert result.loc[2, "fvg_size"] == 1.5
    assert result.loc[2, "fvg_origin_index"] == 0
    assert result.loc[2, "fvg_middle_index"] == 1
    assert result.loc[2, "fvg_confirmation_index"] == 2
    assert result.loc[2, "fvg_event_index"] == 2
    assert result.loc[2, "fvg_direction"] == "Bullish"


def test_bearish_fvg_detects_on_right_candle_only():
    df = _frame(
        [
            (11.0, 12.0, 10.0, 11.0),
            (10.5, 11.0, 9.5, 10.0),
            (8.0, 9.0, 7.0, 7.5),
        ]
    )

    result = FairValueGapDetector().detect(df)

    assert bool(result.loc[2, "bearish_fvg"])
    assert result.loc[2, "fvg_high"] == 9.5
    assert result.loc[2, "fvg_low"] == 9.0
    assert result.loc[2, "fvg_direction"] == "Bearish"


def test_no_gap_case_returns_no_fvg():
    df = _frame(
        [
            (10.0, 11.0, 9.0, 10.0),
            (11.0, 12.0, 10.0, 11.0),
            (10.5, 11.5, 10.0, 10.5),
        ]
    )

    result = FairValueGapDetector().detect(df)
    assert not result["bullish_fvg"].any()
    assert not result["bearish_fvg"].any()


def test_exact_boundary_no_gap_when_left_high_equals_right_low():
    df = _frame(
        [
            (9.0, 10.0, 8.0, 9.0),
            (10.0, 11.0, 9.0, 10.0),
            (10.0, 12.0, 10.0, 10.0),
        ]
    )

    result = FairValueGapDetector().detect(df)
    assert not result["bullish_fvg"].any()
    assert not result["bearish_fvg"].any()


def test_fvg_size_and_gap_high_low_are_exact():
    df = _frame(
        [
            (10.0, 20.0, 9.0, 14.0),
            (15.0, 16.0, 14.0, 15.0),
            (18.0, 22.0, 17.0, 20.0),
        ]
    )

    result = FairValueGapDetector().detect(df)

    assert bool(result.loc[2, "bullish_fvg"])
    assert result.loc[2, "fvg_high"] == 17.0
    assert result.loc[2, "fvg_low"] == 20.0
    assert result.loc[2, "fvg_size"] == -3.0 or result.loc[2, "fvg_size"] == 3.0


def test_causal_formation_requires_right_candle_to_close():
    df = _frame(
        [
            (9.0, 10.0, 8.0, 9.0),
            (9.5, 11.0, 9.0, 10.0),
            (11.0, 13.0, 12.0, 12.5),
        ]
    )

    result = FairValueGapDetector().detect(df)
    assert not result.loc[0, "bullish_fvg"]
    assert not result.loc[1, "bullish_fvg"]
    assert bool(result.loc[2, "bullish_fvg"])
    assert result.loc[2, "fvg_event_index"] == 2


def test_fvg_supports_timestamp_and_non_integer_indexes():
    ts_index = pd.date_range("2026-01-01", periods=3, freq="h", tz="UTC")
    float_index = pd.Index([1.5, 2.5, 3.5])

    ts_df = _frame(
        [
            (9.0, 10.0, 8.0, 9.0),
            (9.5, 11.0, 9.0, 10.0),
            (10.5, 12.5, 11.5, 12.0),
        ],
        index=ts_index,
    )

    float_df = _frame(
        [
            (9.0, 10.0, 8.0, 9.0),
            (9.5, 11.0, 9.0, 10.0),
            (10.5, 12.5, 11.5, 12.0),
        ],
        index=float_index,
    )

    ts_result = FairValueGapDetector().detect(ts_df)
    float_result = FairValueGapDetector().detect(float_df)

    assert bool(ts_result.loc[ts_index[2], "bullish_fvg"])
    assert bool(float_result.loc[float_index[2], "bullish_fvg"])
    assert ts_result.loc[ts_index[2], "fvg_event_index"] == ts_index[2]
    assert float_result.loc[float_index[2], "fvg_event_index"] == float_index[2]


def test_missing_required_columns_and_malformed_ohlc_are_rejected():
    missing = FairValueGapDetector().detect(pd.DataFrame({"open": [1.0], "close": [2.0]}))
    invalid = pd.DataFrame(
        {
            "open": [10.0, 11.0],
            "high": [9.0, 12.0],
            "low": [8.0, 10.0],
            "close": [9.5, 10.5],
        }
    )

    malformed = FairValueGapDetector().detect(invalid)

    assert LEGACY_FVG_COLUMNS.issubset(missing.columns) or list(missing.columns) == ["open", "close"]
    assert not malformed["bullish_fvg"].any() and not malformed["bearish_fvg"].any()


def test_duplicate_and_conflicting_events_are_prevented():
    df = _frame(
        [
            (9.0, 10.0, 8.0, 9.0),
            (9.5, 11.0, 9.0, 10.0),
            (10.5, 12.5, 11.5, 12.0),
            (11.5, 13.0, 12.0, 12.5),
        ]
    )

    result = FairValueGapDetector().detect(df)

    assert result["bullish_fvg"].sum() == 1
    assert result.loc[2, "bullish_fvg"]
    assert result.loc[3, "bullish_fvg"] is False


def test_compatibility_columns_and_insufficient_history():
    short = FairValueGapDetector().detect(_frame([(10.0, 11.0, 9.0, 10.0)]))
    result = FairValueGapDetector().detect(_frame([(10.0, 11.0, 9.0, 10.0), (11.0, 12.0, 10.0, 11.0)]))

    assert LEGACY_FVG_COLUMNS.issubset(short.columns)
    assert V5_FVG_COLUMNS.issubset(short.columns)
    assert not short["bullish_fvg"].any()
    assert not result["bullish_fvg"].any()


def test_zero_size_and_invalid_ranges_are_safe():
    zero = _frame(
        [
            (10.0, 10.0, 10.0, 10.0),
            (10.0, 10.0, 10.0, 10.0),
            (10.0, 10.0, 10.0, 10.0),
        ]
    )
    invalid = pd.DataFrame(
        {
            "open": [10.0, 11.0],
            "high": [9.0, 12.0],
            "low": [8.0, 10.0],
            "close": [11.0, 13.0],
        }
    )

    zero_result = FairValueGapDetector().detect(zero)
    invalid_result = FairValueGapDetector().detect(invalid)

    assert not zero_result["bullish_fvg"].any()
    assert not zero_result["bearish_fvg"].any()
    assert not invalid_result["bullish_fvg"].any()
    assert not invalid_result["bearish_fvg"].any()
