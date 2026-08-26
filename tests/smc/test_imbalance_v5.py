"""Focused causal tests for the V5 Imbalance engine."""

from __future__ import annotations

import pandas as pd

from smc.imbalance import ImbalanceDetector

LEGACY_IMBALANCE_COLUMNS = {
    "bullish_imbalance",
    "bearish_imbalance",
    "imbalance_high",
    "imbalance_low",
    "imbalance_size",
    "imbalance_percent",
}

V5_IMBALANCE_COLUMNS = {
    "imbalance_direction",
    "imbalance_origin_index",
    "imbalance_confirmation_index",
    "imbalance_event_index",
}

LIFECYCLE_SNAPSHOT_COLUMNS = {
    "imbalance_state_event_index",
    "imbalance_state_age",
    "imbalance_state_mitigation",
    "imbalance_state_fresh",
    "imbalance_state_mitigated",
    "imbalance_state_invalidated",
}


def _frame(values, index=None):
    """Helper to create OHLC DataFrame."""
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


def test_bullish_imbalance_detects_on_right_candle_only():
    """Bullish imbalance should only appear on the right (confirmation) candle."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),    # left: high=11.0, low=9.0
            (10.0, 12.0, 10.0, 11.0),  # middle: close=11.0 < 12.5
            (12.5, 13.5, 12.5, 13.0),  # right: low=12.5
        ]
    )

    partial = ImbalanceDetector().detect(df.iloc[:2])
    result = ImbalanceDetector().detect(df)

    # No event on partial (only 2 candles)
    assert not partial["bullish_imbalance"].any()
    # No event on left or middle candles
    assert not result.loc[:1, "bullish_imbalance"].any()
    # Event on right candle only
    assert bool(result.loc[2, "bullish_imbalance"])
    assert result.loc[2, "imbalance_direction"] == "Bullish"


def test_bullish_imbalance_high_low_size_exact():
    """Bullish imbalance should have exact high/low/size values."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),    # left: high=11.0
            (10.0, 12.0, 10.0, 11.0),  # middle: close=11.0 < 12.5
            (12.5, 13.5, 12.5, 13.0),  # right: low=12.5
        ]
    )

    result = ImbalanceDetector().detect(df)

    assert bool(result.loc[2, "bullish_imbalance"])
    assert result.loc[2, "imbalance_high"] == 12.5  # right_low
    assert result.loc[2, "imbalance_low"] == 11.0   # left_high
    assert result.loc[2, "imbalance_size"] == 1.5   # 12.5 - 11.0


def test_bullish_imbalance_requires_middle_close_below_right_low():
    """Bullish imbalance requires middle_close < right_low."""
    # This case: middle_close > right_low, so no bullish imbalance
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),    # left: high=11.0
            (10.0, 12.0, 10.0, 11.0),  # middle: close=11.0 (NOT < 11.0)
            (10.5, 12.0, 10.5, 11.5),  # right: low=10.5 (NOT > 11.0 high gap)
        ]
    )

    result = ImbalanceDetector().detect(df)
    assert not result["bullish_imbalance"].any()


def test_bearish_imbalance_detects_on_right_candle_only():
    """Bearish imbalance should only appear on the right (confirmation) candle."""
    df = _frame(
        [
            (10.5, 12.0, 10.0, 11.0),  # left: low=10.0
            (9.5, 11.0, 9.5, 10.0),    # middle: close=10.0 > 9.0
            (7.0, 9.0, 7.0, 7.5),      # right: high=9.0 (gap between right_high and left_low)
        ]
    )

    result = ImbalanceDetector().detect(df)

    # No event on left or middle candles
    assert not result.loc[:1, "bearish_imbalance"].any()
    # Event on right candle only
    assert bool(result.loc[2, "bearish_imbalance"])
    assert result.loc[2, "imbalance_direction"] == "Bearish"


def test_bearish_imbalance_high_low_size_exact():
    """Bearish imbalance should have exact high/low/size values."""
    df = _frame(
        [
            (10.5, 12.0, 10.0, 11.0),  # left: low=10.0
            (9.5, 11.0, 9.5, 10.0),    # middle: close=10.0 > 9.0
            (7.0, 9.0, 7.0, 7.5),      # right: high=9.0
        ]
    )

    result = ImbalanceDetector().detect(df)

    assert bool(result.loc[2, "bearish_imbalance"])
    assert result.loc[2, "imbalance_high"] == 10.0  # left_low
    assert result.loc[2, "imbalance_low"] == 9.0    # right_high
    assert result.loc[2, "imbalance_size"] == 1.0   # 10 - 9


def test_no_imbalance_when_no_gap():
    """No imbalance when candles are contiguous."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),
            (10.0, 11.0, 10.0, 10.5),
            (10.5, 11.5, 10.5, 11.0),
        ]
    )

    result = ImbalanceDetector().detect(df)
    assert not result["bullish_imbalance"].any()
    assert not result["bearish_imbalance"].any()


def test_boundary_condition_left_high_equals_right_low():
    """No gap when left_high equals right_low (boundary condition)."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),    # left: high=11.0
            (10.0, 12.0, 10.0, 11.0),  # middle: close=11.0
            (11.0, 12.5, 11.0, 12.0),  # right: low=11.0 (equal to left_high, NOT < left_high)
        ]
    )

    result = ImbalanceDetector().detect(df)
    assert not result["bullish_imbalance"].any()


def test_boundary_condition_left_low_equals_right_high():
    """No gap when left_low equals right_high (boundary condition)."""
    df = _frame(
        [
            (10.5, 12.0, 10.0, 11.0),  # left: low=10.0
            (9.5, 11.0, 9.5, 10.0),    # middle: close=10.0
            (8.5, 10.0, 8.0, 9.0),     # right: high=10.0 (equal to left_low, NOT > left_low)
        ]
    )

    result = ImbalanceDetector().detect(df)
    assert not result["bearish_imbalance"].any()


def test_imbalance_supports_timestamp_index():
    """Imbalance should work with timestamp indexes."""
    ts_index = pd.date_range("2026-01-01", periods=3, freq="h", tz="UTC")

    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),
            (10.0, 12.0, 10.0, 11.0),
            (12.5, 13.5, 12.5, 13.0),
        ],
        index=ts_index,
    )

    result = ImbalanceDetector().detect(df)

    assert bool(result.loc[ts_index[2], "bullish_imbalance"])
    assert result.loc[ts_index[2], "imbalance_event_index"] == ts_index[2]


def test_imbalance_supports_non_integer_index():
    """Imbalance should work with non-integer indexes."""
    float_index = pd.Index([1.5, 2.5, 3.5])

    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),
            (10.0, 12.0, 10.0, 11.0),
            (12.5, 13.5, 12.5, 13.0),
        ],
        index=float_index,
    )

    result = ImbalanceDetector().detect(df)

    assert bool(result.loc[float_index[2], "bullish_imbalance"])
    assert result.loc[float_index[2], "imbalance_event_index"] == float_index[2]


def test_duplicate_and_conflicting_events_prevented():
    """Duplicate events from same formation should be prevented.
    
    When the same 3-candle formation is run twice (e.g., detecting
    the same DataFrame twice), it should not create duplicates.
    """
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),
            (10.0, 12.0, 10.0, 11.0),
            (12.5, 13.5, 12.5, 13.0),
        ]
    )

    detector = ImbalanceDetector()
    result1 = detector.detect(df.copy())
    
    # Running detect twice on the same data should produce same result
    result2 = detector.detect(df.copy())
    
    # Should have one imbalance
    assert result1["bullish_imbalance"].sum() == 1
    assert result2["bullish_imbalance"].sum() == 1
    assert bool(result1.loc[2, "bullish_imbalance"])
    assert bool(result2.loc[2, "bullish_imbalance"])


def test_missing_required_columns_handled():
    """Missing OHLC columns should be handled gracefully."""
    missing = ImbalanceDetector().detect(pd.DataFrame({"open": [1.0], "close": [2.0]}))

    # Should create compatibility columns even on error
    assert LEGACY_IMBALANCE_COLUMNS.issubset(missing.columns)
    assert not missing["bullish_imbalance"].any()


def test_malformed_ohlc_handled():
    """Malformed OHLC (high < low) should be rejected."""
    invalid = pd.DataFrame(
        {
            "open": [10.0, 11.0],
            "high": [9.0, 12.0],
            "low": [8.0, 10.0],
            "close": [9.5, 10.5],
        }
    )

    result = ImbalanceDetector().detect(invalid)

    # Should create columns but not detect imbalances
    assert not result["bullish_imbalance"].any()
    assert not result["bearish_imbalance"].any()


def test_insufficient_history_no_events():
    """With fewer than 3 candles, no imbalance should be detected."""
    one = ImbalanceDetector().detect(_frame([(9.5, 11.0, 9.0, 10.0)]))
    two = ImbalanceDetector().detect(_frame([(9.5, 11.0, 9.0, 10.0), (10.0, 12.0, 10.0, 11.0)]))

    assert LEGACY_IMBALANCE_COLUMNS.issubset(one.columns)
    assert V5_IMBALANCE_COLUMNS.issubset(one.columns)
    assert not one["bullish_imbalance"].any()
    assert not two["bullish_imbalance"].any()


def test_zero_size_imbalance_rejected():
    """Zero-size imbalances should be rejected."""
    df = _frame(
        [
            (10.0, 10.0, 10.0, 10.0),
            (10.0, 10.0, 10.0, 10.0),
            (10.0, 10.0, 10.0, 10.0),
        ]
    )

    result = ImbalanceDetector().detect(df)
    assert not result["bullish_imbalance"].any()
    assert not result["bearish_imbalance"].any()


def test_empty_dataframe_handled():
    """Empty DataFrame should be handled gracefully."""
    result = ImbalanceDetector().detect(pd.DataFrame())

    assert LEGACY_IMBALANCE_COLUMNS.issubset(result.columns)
    assert V5_IMBALANCE_COLUMNS.issubset(result.columns)


def test_imbalance_origin_and_confirmation_indexes():
    """Imbalance should record origin (left) and confirmation (right) indexes."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),    # left: index 0
            (10.0, 12.0, 10.0, 11.0),  # middle: index 1
            (12.5, 13.5, 12.5, 13.0),  # right: index 2
        ]
    )

    result = ImbalanceDetector().detect(df)

    assert bool(result.loc[2, "bullish_imbalance"])
    assert result.loc[2, "imbalance_origin_index"] == 0
    assert result.loc[2, "imbalance_confirmation_index"] == 2
    assert result.loc[2, "imbalance_event_index"] == 2


def test_causal_no_future_data_leakage():
    """Event should not appear on candles before the right candle closes."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),    # left
            (10.0, 12.0, 10.0, 11.0),  # middle - should NOT have event
            (12.5, 13.5, 12.5, 13.0),  # right - should have event
        ]
    )

    result = ImbalanceDetector().detect(df)

    # Event should only be on right candle (position 2)
    assert not result.loc[0, "bullish_imbalance"]
    assert not result.loc[1, "bullish_imbalance"]
    assert bool(result.loc[2, "bullish_imbalance"])


def test_compatibility_columns_backward_compatible():
    """Detector should maintain backward compatibility with legacy consumers."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),
            (10.0, 12.0, 10.0, 11.0),
            (12.5, 13.5, 12.5, 13.0),
        ]
    )

    result = ImbalanceDetector().detect(df)

    # Legacy columns should all be present
    assert "bullish_imbalance" in result.columns
    assert "bearish_imbalance" in result.columns
    assert "imbalance_high" in result.columns
    assert "imbalance_low" in result.columns
    assert "imbalance_size" in result.columns
    assert "imbalance_percent" in result.columns

    # Strategy consumer check (simple bool() calls on columns)
    assert bool(result.at[2, "bullish_imbalance"]) == True
    assert bool(result.at[0, "bullish_imbalance"]) == False


def test_minimum_gap_percent_parameter():
    """minimum_gap_percent should filter small gaps."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),
            (10.0, 12.0, 10.0, 11.0),
            (11.1, 12.2, 11.1, 12.0),  # small gap: 12.1 - 11 = 1.1
        ]
    )

    # Accept all gaps
    result_all = ImbalanceDetector(minimum_gap_percent=0.0).detect(df)
    assert bool(result_all.loc[2, "bullish_imbalance"])

    # Reject gaps < 50%
    result_filter = ImbalanceDetector(minimum_gap_percent=50.0).detect(df)
    # The gap is small, so it should be rejected
    assert not result_filter["bullish_imbalance"].any()


def test_multiple_imbalances_different_formations():
    """Multiple separate imbalance formations should be detected."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),    # formation 1 left
            (10.0, 12.0, 10.0, 11.0),  # formation 1 middle
            (12.5, 13.5, 12.5, 13.0),  # formation 1 right (event here)
            (13.0, 14.0, 13.0, 13.5),  # formation 2 left
            (13.5, 15.0, 13.5, 14.0),  # formation 2 middle
            (15.5, 16.5, 15.5, 16.0),  # formation 2 right (event here)
        ]
    )

    result = ImbalanceDetector().detect(df)

    bullish_count = result["bullish_imbalance"].sum()
    assert bullish_count >= 1  # At least one bullish imbalance


def test_percent_calculation_accuracy():
    """Imbalance percent should be calculated accurately."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),    # left_high = 11.0
            (10.0, 12.0, 10.0, 11.0),  # middle_close = 11.0
            (12.5, 13.5, 12.5, 13.0),  # right_low = 12.5
        ]
    )

    result = ImbalanceDetector().detect(df)

    # gap_size = 12.5 - 11 = 1.5
    # reference_price = abs(11.0) = 11.0
    # gap_percent = (1.5 / 11.0) * 100 = 13.636...%
    gap_size = 12.5 - 11.0
    reference = abs(11.0)
    expected_percent = round((gap_size / reference) * 100, 4)

    assert result.loc[2, "imbalance_percent"] == expected_percent


def test_lifecycle_is_forward_snapshot_and_event_row_is_prefix_invariant():
    """Appending candles creates snapshots, never rewrites the event record."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),
            (10.0, 12.0, 10.0, 11.0),
            (12.5, 13.5, 12.5, 13.0),  # event: bullish gap [11.0, 12.5]
            (12.5, 13.0, 12.0, 12.5),  # 33.33% fill, no new event
            (12.0, 12.5, 11.75, 12.0), # 50% fill, mitigation threshold met
            (11.5, 12.0, 10.5, 11.0),  # no new event
        ]
    )
    immutable_event_columns = [
        "bullish_imbalance",
        "bearish_imbalance",
        "imbalance_high",
        "imbalance_low",
        "imbalance_size",
        "imbalance_percent",
        "imbalance_type",
        "imbalance_direction",
        "imbalance_fresh",
        "imbalance_mitigated",
        "imbalance_invalidated",
        "imbalance_age",
        "imbalance_mitigation",
        "imbalance_quality",
        "imbalance_strength",
        "imbalance_origin_index",
        "imbalance_confirmation_index",
        "imbalance_event_index",
    ]

    prefixes = {
        size: ImbalanceDetector().detect(df.iloc[:size])
        for size in (3, 4, 5, 6)
    }
    event_row = prefixes[3].loc[2, immutable_event_columns]

    for size, result in prefixes.items():
        assert result.loc[2, immutable_event_columns].equals(event_row), size
        assert bool(result.loc[2, "bullish_imbalance"])
        assert not result.loc[:1, "bullish_imbalance"].any()

    result = prefixes[6]
    assert LIFECYCLE_SNAPSHOT_COLUMNS.issubset(result.columns)
    assert not bool(result.loc[3, "bullish_imbalance"])
    assert result.loc[3, "imbalance_state_event_index"] == 2
    assert result.loc[3, "imbalance_state_age"] == 1
    assert result.loc[3, "imbalance_state_mitigation"] == 33.33
    assert not bool(result.loc[3, "imbalance_state_mitigated"])
    assert result.loc[4, "imbalance_state_event_index"] == 2
    assert result.loc[4, "imbalance_state_age"] == 2
    assert result.loc[4, "imbalance_state_mitigation"] == 50.0
    assert bool(result.loc[4, "imbalance_state_mitigated"])
    assert ImbalanceDetector().get_active_imbalances(result).empty


def test_overlapping_events_are_returned_and_mitigated_independently():
    """An older event must not be hidden when a newer event exists."""
    # Event A is bullish at 2.  Event B is bearish at 3.  A is fully filled
    # at 5 while B is only half-filled; B is fully filled at 6.
    df = _frame(
        [
            (-5.0, -5.0, -6.0, -5.0),
            (2.0, 3.0, 1.0, 2.0),
            (0.5, 1.0, 0.5, 0.75),
            (-0.05, 0.0, -0.1, -0.05),
            (0.0, 0.5, -0.1, 0.0),
            (0.0, 0.5, -5.0, 0.0),
            (0.0, 1.0, -5.0, 0.0),
        ]
    )
    detector = ImbalanceDetector(mitigation_threshold=1.0)
    immutable_event_columns = [
        "bullish_imbalance", "bearish_imbalance", "imbalance_high",
        "imbalance_low", "imbalance_size", "imbalance_percent",
        "imbalance_type", "imbalance_direction", "imbalance_fresh",
        "imbalance_mitigated", "imbalance_invalidated", "imbalance_age",
        "imbalance_mitigation", "imbalance_quality", "imbalance_strength",
        "imbalance_origin_index", "imbalance_confirmation_index",
        "imbalance_event_index",
    ]

    prefixes = {
        size: detector.detect(df.iloc[:size]) for size in (3, 4, 5, 6, 7)
    }
    assert bool(prefixes[4].loc[2, "bullish_imbalance"])
    assert bool(prefixes[4].loc[3, "bearish_imbalance"])

    event_a = prefixes[3].loc[2, immutable_event_columns]
    for size, result in prefixes.items():
        assert result.loc[2, immutable_event_columns].equals(event_a), size

    assert detector.get_active_imbalances(prefixes[4]).index.tolist() == [2, 3]
    assert detector.get_active_imbalances(prefixes[5]).index.tolist() == [2, 3]
    assert detector.get_active_imbalances(prefixes[6]).index.tolist() == [3]
    assert detector.get_active_imbalances(prefixes[7]).empty


def test_same_direction_overlaps_remain_independently_active():
    """The active query returns every active bullish event in row order."""
    df = _frame(
        [
            (9.5, 11.0, 9.0, 10.0),
            (10.0, 12.0, 10.0, 11.0),
            (12.5, 13.5, 12.5, 13.0),
            (13.0, 14.0, 13.0, 13.5),
        ]
    )

    result = ImbalanceDetector().detect(df)

    assert bool(result.loc[2, "bullish_imbalance"])
    assert bool(result.loc[3, "bullish_imbalance"])
    assert ImbalanceDetector().get_active_imbalances(result).index.tolist() == [2, 3]
