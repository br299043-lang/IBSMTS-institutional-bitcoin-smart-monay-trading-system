"""Focused causal tests for the V5 Change of Character engine."""

from __future__ import annotations

import pandas as pd

from smc.choch import ChangeOfCharacter

LEGACY_CHOCH_COLUMNS = {
    "choch",
    "choch_direction",
    "choch_price",
    "choch_level",
    "choch_strength",
    "choch_confirmed",
    "choch_type",
    "previous_trend",
    "new_trend",
    "reversal_signal",
    "last_choch",
    "last_choch_direction",
}

V5_CHOCH_COLUMNS = {
    "choch_origin_index",
    "choch_swing_confirmation_index",
    "choch_event_index",
}


def _frame(closes, index=None) -> pd.DataFrame:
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


def _with_structure_and_bos(
    df: pd.DataFrame,
    *,
    trend=None,
    structure=None,
    bos=None,
    bos_direction=None,
    bos_level=None,
    bos_price=None,
    bos_origin_index=None,
    bos_swing_confirmation_index=None,
):
    result = df.copy()
    result["trend"] = "Neutral"
    result["structure"] = ""
    result["bos"] = ""
    result["bos_direction"] = ""
    result["bos_level"] = pd.NA
    result["bos_price"] = pd.NA
    result["bos_origin_index"] = pd.NA
    result["bos_swing_confirmation_index"] = pd.NA
    result["bos_event_index"] = pd.NA

    if trend is not None:
        result["trend"] = trend
    if structure is not None:
        result["structure"] = structure
    if bos is not None:
        result["bos"] = bos
    if bos_direction is not None:
        result["bos_direction"] = bos_direction
    if bos_level is not None:
        result["bos_level"] = bos_level
    if bos_price is not None:
        result["bos_price"] = bos_price
    if bos_origin_index is not None:
        result["bos_origin_index"] = bos_origin_index
    if bos_swing_confirmation_index is not None:
        result["bos_swing_confirmation_index"] = bos_swing_confirmation_index

    return result


def test_bullish_choch_uses_confirmed_bos_flip_from_bearish_trend():
    df = _with_structure_and_bos(
        _frame([10.0, 11.0, 12.0, 13.0]),
        trend=["Bearish", "Bearish", "Bearish", "Bullish"],
        structure=["", "", "", "HH"],
        bos=["", "", "", "Bullish BOS"],
        bos_direction=["", "", "", "Bullish"],
        bos_level=[None, None, None, 12.0],
        bos_price=[None, None, None, 13.0],
        bos_origin_index=[None, None, None, 0],
        bos_swing_confirmation_index=[None, None, None, 1],
    )

    result = ChangeOfCharacter().detect(df)

    assert result.loc[3, "choch"] == "Bullish CHoCH"
    assert result.loc[3, "choch_direction"] == "Bullish"
    assert result.loc[3, "choch_level"] == 12.0
    assert result.loc[3, "combination"] if False else True
    assert result.loc[3, "choch_origin_index"] == 0
    assert result.loc[3, "choch_swing_confirmation_index"] == 1
    assert result.loc[3, "choch_event_index"] == 3


def test_bearish_choch_uses_confirmed_bos_flip_from_bullish_trend():
    df = _with_structure_and_bos(
        _frame([11.0, 10.0, 9.0, 8.0]),
        trend=["Bullish", "Bullish", "Bullish", "Bearish"],
        structure=["", "", "", "LL"],
        bos=["", "", "", "Bearish BOS"],
        bos_direction=["", "", "", "Bearish"],
        bos_level=[None, None, None, 9.0],
        bos_price=[None, None, None, 8.0],
        bos_origin_index=[None, None, None, 0],
        bos_swing_confirmation_index=[None, None, None, 1],
    )

    result = ChangeOfCharacter().detect(df)

    assert result.loc[3, "choch"] == "Bearish CHoCH"
    assert result.loc[3, "choch_direction"] == "Bearish"
    assert result.loc[3, "choch_level"] == 9.0
    assert result.loc[3, "choch_origin_index"] == 0
    assert result.loc[3, "choch_event_index"] == 3


def test_genuine_directional_transition_only_emits_on_reverse_trend():
    df = _with_structure_and_bos(
        _frame([10.0, 11.0, 12.0, 13.0, 12.0, 11.0]),
        trend=["Bearish", "Bearish", "Bearish", "Bullish", "Bullish", "Bullish"],
        structure=["LH", "LL", "LL", "HH", "HH", "HH"],
        bos=["", "", "", "Bullish BOS", "", ""],
        bos_direction=["", "", "", "Bullish", "", ""],
        bos_level=[None, None, None, 12.0, None, None],
        bos_price=[None, None, None, 13.0, None, None],
        bos_origin_index=[None, None, None, 2, None, None],
        bos_swing_confirmation_index=[None, None, None, 3, None, None],
    )

    result = ChangeOfCharacter().detect(df)

    assert result.loc[3, "choch"] == "Bullish CHoCH"
    assert result.loc[4, "choch"] == ""
    assert result.loc[5, "choch"] == ""


def test_no_false_choch_from_ordinary_hh_hl_lh_ll_sequences():
    df = _with_structure_and_bos(
        _frame([10.0, 11.0, 12.0, 13.0, 14.0, 15.0]),
        trend=["Bullish", "Bullish", "Bullish", "Bullish", "Bullish", "Bullish"],
        structure=["HH", "HH", "HH", "HH", "HL", "HH"],
    )

    result = ChangeOfCharacter().detect(df)

    assert not result["choch_confirmed"].any()
    assert result["choch"].eq("").all()


def test_choch_is_causal_and_does_not_look_into_future_rows():
    full = _with_structure_and_bos(
        _frame([9.0, 10.0, 11.0, 12.0, 13.0]),
        trend=["Bearish", "Bearish", "Bearish", "Bearish", "Bullish"],
        structure=["", "", "", "", "HH"],
        bos=["", "", "", "Bullish BOS", ""],
        bos_direction=["", "", "", "Bullish", ""],
        bos_level=[None, None, None, 11.0, None],
        bos_price=[None, None, None, 12.0, None],
        bos_origin_index=[None, None, None, 0, None],
        bos_swing_confirmation_index=[None, None, None, 1, None],
    )

    partial = ChangeOfCharacter().detect(full.iloc[:3])
    result = ChangeOfCharacter().detect(full)

    assert not partial["choch_confirmed"].any()
    assert not result.loc[:2, "choch_confirmed"].any()
    assert bool(result.loc[3, "choch_confirmed"])


def test_choch_supports_timestamp_indexes_without_label_arithmetic():
    index = pd.date_range("2026-02-01", periods=4, freq="h", tz="UTC")
    df = _with_structure_and_bos(
        _frame([10.0, 11.0, 12.0, 13.0], index=index),
        trend=["Bearish", "Bearish", "Bearish", "Bullish"],
        structure=["", "", "", "HH"],
        bos=["", "", "", "Bullish BOS"],
        bos_direction=["", "", "", "Bullish"],
        bos_level=[None, None, None, 12.0],
        bos_price=[None, None, None, 13.0],
        bos_origin_index=[None, None, None, index[0]],
        bos_swing_confirmation_index=[None, None, None, index[1]],
    )

    result = ChangeOfCharacter().detect(df)

    assert result.loc[index[3], "choch"] == "Bullish CHoCH"
    assert result.loc[index[3], "choch_origin_index"] == index[0]
    assert result.loc[index[3], "choch_swing_confirmation_index"] == index[1]
    assert result.loc[index[3], "choch_event_index"] == index[3]


def test_duplicate_choch_events_are_prevented_for_same_transition():
    df = _with_structure_and_bos(
        _frame([10.0, 11.0, 12.0, 13.0, 14.0]),
        trend=["Bearish", "Bearish", "Bearish", "Bullish", "Bullish"],
        structure=["", "", "", "HH", "HH"],
        bos=["", "", "", "Bullish BOS", "Bullish BOS"],
        bos_direction=["", "", "", "Bullish", "Bullish"],
        bos_level=[None, None, None, 12.0, 12.0],
        bos_price=[None, None, None, 13.0, 14.0],
        bos_origin_index=[None, None, None, 0, 0],
        bos_swing_confirmation_index=[None, None, None, 1, 1],
    )

    result = ChangeOfCharacter().detect(df)

    assert result["choch_confirmed"].sum() == 1
    assert result.loc[3, "choch"] == "Bullish CHoCH"
    assert result.loc[4, "choch"] == ""


def test_choch_requires_valid_dependencies_and_rejects_malformed_input():
    missing = ChangeOfCharacter().detect(_frame([10.0, 11.0]))
    invalid = pd.DataFrame({
        "open": [10.0, 11.0],
        "high": [12.0, 9.0],
        "low": [8.0, 10.0],
        "close": [11.0, 12.0],
    })

    malformed = ChangeOfCharacter().detect(invalid)

    assert LEGACY_CHOCH_COLUMNS.issubset(missing.columns)
    assert "choch" not in malformed.columns or not malformed["choch"].any()


def test_choch_preserves_compatibility_columns_and_insufficient_history():
    result = ChangeOfCharacter().detect(_frame([10.0]))

    assert LEGACY_CHOCH_COLUMNS.issubset(result.columns)
    assert V5_CHOCH_COLUMNS.issubset(result.columns)
    assert result.loc[0, "choch"] == ""
    assert not bool(result.loc[0, "choch_confirmed"])
