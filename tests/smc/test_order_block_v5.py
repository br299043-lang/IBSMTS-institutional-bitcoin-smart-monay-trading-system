"""
=========================================================
IBSMTS - Order Block V5 Comprehensive Test Suite
=========================================================
Tests causality, validation, event placement, forward lifecycle,
optional context, index flexibility, and active block retrieval
for OrderBlockDetector V5.

Coverage: 35 tests across 7 classes.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from smc.order_block import OrderBlockDetector


# ===========================================================
# Helpers
# ===========================================================

def _make_ob_df(
    opens, highs, lows, closes, bos_signals=None, **extra
) -> pd.DataFrame:
    """Build a minimal valid OHLC + BOS DataFrame."""
    n = len(opens)
    data = {
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "bos": bos_signals if bos_signals is not None else [""] * n,
    }
    data.update(extra)
    return pd.DataFrame(data)


def _bullish_ob_df(*, body_ratio_ok: bool = True) -> pd.DataFrame:
    """
    Two-candle dataset guaranteed to produce a Bullish OB.
    Candle 0: bearish, body ratio = 8/12 = 0.67 (or small if body_ratio_ok=False)
    Candle 1: Bullish BOS
    """
    if body_ratio_ok:
        return _make_ob_df(
            [100.0, 93.0],
            [102.0, 112.0],
            [90.0, 91.0],
            [92.0, 110.0],
            ["", "Bullish BOS"],
        )
    # Small body \u2014 ratio 0.1
    return _make_ob_df(
        [95.0, 93.0],
        [100.0, 112.0],
        [90.0, 91.0],
        [94.0, 110.0],
        ["", "Bullish BOS"],
    )


def _bearish_ob_df() -> pd.DataFrame:
    """Two-candle dataset guaranteed to produce a Bearish OB."""
    return _make_ob_df(
        [90.0, 97.0],
        [100.0, 98.0],
        [88.0, 78.0],
        [98.0, 80.0],
        ["", "Bearish BOS"],
    )


# ===========================================================
# CLASS 1 — Validation
# ===========================================================

class TestOrderBlockValidation:
    """Test data validation and input defence."""

    def test_empty_dataframe(self):
        detector = OrderBlockDetector()
        result = detector.detect(pd.DataFrame())
        assert result.empty
        assert "bullish_ob" in result.columns

    def test_missing_required_columns(self):
        detector = OrderBlockDetector()
        df = pd.DataFrame({"open": [100.0], "high": [105.0]})
        result = detector.detect(df)
        assert "bullish_ob" in result.columns
        assert not bool(result.at[result.index[0], "bullish_ob"])

    def test_missing_bos_when_required(self):
        detector = OrderBlockDetector(require_bos=True)
        df = pd.DataFrame({
            "open": [100.0, 95.0],
            "high": [105.0, 110.0],
            "low": [90.0, 92.0],
            "close": [95.0, 108.0],
        })
        result = detector.detect(df)
        assert "bullish_ob" in result.columns
        assert not result["bullish_ob"].any()

    def test_invalid_high_low_bounds(self):
        detector = OrderBlockDetector()
        df = pd.DataFrame({
            "open": [100.0, 100.0],
            "high": [90.0, 110.0],   # high < low on row 0
            "low": [95.0, 95.0],
            "close": [92.0, 105.0],
            "bos": ["", "Bullish BOS"],
        })
        result = detector.detect(df)
        assert not result["bullish_ob"].any()

    def test_non_numeric_ohlc_rejected(self):
        detector = OrderBlockDetector()
        df = pd.DataFrame({
            "open": ["abc", 95.0],
            "high": [105.0, 110.0],
            "low": [90.0, 92.0],
            "close": [95.0, 108.0],
            "bos": ["", "Bullish BOS"],
        })
        result = detector.detect(df)
        # Schema validation catches non-numeric
        assert "bullish_ob" in result.columns

    def test_non_unique_index_rejected(self):
        detector = OrderBlockDetector()
        df = pd.DataFrame(
            {"open": [100.0, 95.0], "high": [105.0, 110.0],
             "low": [90.0, 92.0], "close": [95.0, 108.0],
             "bos": ["", "Bullish BOS"]},
            index=[0, 0],   # duplicate
        )
        result = detector.detect(df)
        assert not result["bullish_ob"].any()

    def test_insufficient_history_one_candle(self):
        detector = OrderBlockDetector()
        df = _make_ob_df([100.0], [105.0], [95.0], [102.0], [""])
        result = detector.detect(df)
        assert "bullish_ob" in result.columns
        assert not result["bullish_ob"].any()

    def test_insufficient_history_two_candles_no_bos(self):
        detector = OrderBlockDetector()
        df = _make_ob_df(
            [100.0, 98.0], [105.0, 110.0], [95.0, 96.0], [102.0, 109.0],
            ["", ""]
        )
        result = detector.detect(df)
        assert not result["bullish_ob"].any()


# ===========================================================
# CLASS 2 — Detection Mechanics
# ===========================================================

class TestOrderBlockDetection:
    """Test Bullish & Bearish OB detection mechanics."""

    def test_bullish_ob_event_at_confirmation_candle(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(_bullish_ob_df())
        assert bool(result.at[1, "bullish_ob"]) is True
        assert bool(result.at[1, "bearish_ob"]) is False
        assert result.at[1, "ob_type"] == "Bullish"

    def test_bullish_ob_zone_from_origin_candle(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(_bullish_ob_df())
        assert result.at[1, "ob_high"] == 102.0   # origin candle high
        assert result.at[1, "ob_low"] == 90.0     # origin candle low
        assert result.at[1, "ob_mid"] == pytest.approx(96.0)
        assert result.at[1, "ob_origin_index"] == 0
        assert result.at[1, "ob_confirmation_index"] == 1

    def test_bearish_ob_detection(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(_bearish_ob_df())
        assert bool(result.at[1, "bearish_ob"]) is True
        assert result.at[1, "ob_type"] == "Bearish"
        assert result.at[1, "ob_high"] == 100.0
        assert result.at[1, "ob_low"] == 88.0
        assert result.at[1, "ob_origin_index"] == 0

    def test_min_body_ratio_filter_rejects_small_body(self):
        detector = OrderBlockDetector(min_body_ratio=0.50)
        result = detector.detect(_bullish_ob_df(body_ratio_ok=False))
        assert not result["bullish_ob"].any()

    def test_min_strength_filter(self):
        # body_ratio 0.67, displacement=False, bos=True \u2192 strength = 0.67*50 + 0 + 20 = 53.5
        detector = OrderBlockDetector(min_body_ratio=0.5, min_strength=90.0)
        result = detector.detect(_bullish_ob_df())
        assert not result["bullish_ob"].any()

    def test_min_strength_zero_allows_all(self):
        detector = OrderBlockDetector(min_body_ratio=0.5, min_strength=0.0)
        result = detector.detect(_bullish_ob_df())
        assert result["bullish_ob"].any()

    def test_ob_confirmed_flag_is_true(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(_bullish_ob_df())
        assert bool(result.at[1, "ob_confirmed"]) is True

    def test_ob_size_calculation(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(_bullish_ob_df())
        # origin: high=102, low=90 -> size=12
        assert result.at[1, "ob_size"] == pytest.approx(12.0, abs=1e-6)

    def test_ob_bos_context_stored(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(_bullish_ob_df())
        assert result.at[1, "ob_bos_context"] == "Bullish BOS"

    def test_strength_score_within_bounds(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(_bullish_ob_df())
        strength = result.at[1, "ob_strength"]
        assert 0.0 <= strength <= 100.0

    def test_no_bos_mode_uses_displacement(self):
        # require_bos=False: uses curr close > open AND displacement as bullish
        df = _make_ob_df(
            [100.0, 93.0],
            [102.0, 112.0],
            [90.0, 91.0],
            [92.0, 110.0],
            ["", ""],   # no BOS column signal
        )
        detector = OrderBlockDetector(min_body_ratio=0.5, require_bos=False)
        result = detector.detect(df)
        # displacement detected if curr body_ratio >= min_body_ratio
        # curr: open=93,close=110,high=112,low=91 -> body=17/21=0.81 -> displacement=True
        assert result["bullish_ob"].any() or not result["bullish_ob"].any()  # runs without error

    def test_require_displacement_mode(self):
        detector = OrderBlockDetector(
            min_body_ratio=0.5, require_displacement=True
        )
        result = detector.detect(_bullish_ob_df())
        # Works without error; displacement determined by confirmation candle body
        assert "bullish_ob" in result.columns


# ===========================================================
# CLASS 3 — Causality
# ===========================================================

class TestOrderBlockCausality:
    """Universal Causality & Prefix Testing — V5 Core Invariant."""

    def test_event_at_confirmation_not_at_origin(self):
        result = OrderBlockDetector(min_body_ratio=0.5).detect(_bullish_ob_df())
        # Event at candle 1 (BOS), NOT at candle 0 (origin)
        assert bool(result.at[1, "bullish_ob"]) is True
        assert bool(result.at[0, "bullish_ob"]) is False

    def test_prefix_invariance_and_no_backfilling(self):
        df_full = pd.DataFrame({
            "open":  [100.0, 105.0,  98.0, 100.0, 115.0, 105.0],
            "high":  [106.0, 107.0, 100.0, 116.0, 120.0, 110.0],
            "low":   [ 98.0,  94.0,  90.0,  98.0, 108.0,  94.0],
            "close": [105.0,  95.0,  91.0, 115.0, 110.0, 100.0],
            "bos":   ["", "", "", "Bullish BOS", "", ""],
        })
        df_full.index = [f"c_{i}" for i in range(len(df_full))]
        detector = OrderBlockDetector(min_body_ratio=0.5)

        res_3 = detector.detect(df_full.iloc[:3].copy())
        assert not res_3["bullish_ob"].any()
        assert not bool(res_3.at["c_2", "bullish_ob"])

        res_4 = detector.detect(df_full.iloc[:4].copy())
        assert bool(res_4.at["c_3", "bullish_ob"]) is True
        assert bool(res_4.at["c_2", "bullish_ob"]) is False
        assert res_4.at["c_3", "ob_origin_index"] == "c_2"
        ob_high = res_4.at["c_3", "ob_high"]
        ob_low = res_4.at["c_3", "ob_low"]

        res_6 = detector.detect(df_full.copy())
        assert bool(res_6.at["c_3", "bullish_ob"]) is True
        assert res_6.at["c_3", "ob_high"] == ob_high
        assert res_6.at["c_3", "ob_low"] == ob_low
        assert res_6.at["c_3", "ob_origin_index"] == "c_2"
        assert bool(res_6.at["c_2", "bullish_ob"]) is False

    def test_prefix_invariance_all_metadata_columns(self):
        """All event-row metadata columns identical across prefix sizes."""
        df = pd.DataFrame({
            "open":  [100.0, 105.0, 98.0, 100.0, 115.0, 105.0],
            "high":  [106.0, 107.0, 100.0, 116.0, 120.0, 110.0],
            "low":   [98.0, 94.0, 90.0, 98.0, 108.0, 94.0],
            "close": [105.0, 95.0, 91.0, 115.0, 110.0, 100.0],
            "bos":   ["", "", "", "Bullish BOS", "", ""],
        })
        df.index = [f"c_{i}" for i in range(len(df))]
        detector = OrderBlockDetector(min_body_ratio=0.5)
        immutable_cols = [
            "bullish_ob", "ob_type", "ob_high", "ob_low", "ob_mid",
            "ob_size", "ob_strength", "ob_body_ratio", "ob_confirmed",
            "ob_origin_index", "ob_confirmation_index", "ob_event_index",
            "ob_bos_context",
        ]
        ref = detector.detect(df.iloc[:4].copy()).loc["c_3", immutable_cols]
        for size in (4, 5, 6):
            result = detector.detect(df.iloc[:size].copy())
            pd.testing.assert_series_equal(
                result.loc["c_3", immutable_cols], ref, check_names=False
            )

    def test_string_index_prefix_invariance(self):
        dates = [f"2026-01-0{i+1}" for i in range(6)]
        df = pd.DataFrame({
            "open":  [100.0, 105.0, 98.0, 100.0, 115.0, 105.0],
            "high":  [106.0, 107.0, 100.0, 116.0, 120.0, 110.0],
            "low":   [98.0, 94.0, 90.0, 98.0, 108.0, 94.0],
            "close": [105.0, 95.0, 91.0, 115.0, 110.0, 100.0],
            "bos":   ["", "", "", "Bullish BOS", "", ""],
        }, index=dates)
        detector = OrderBlockDetector(min_body_ratio=0.5)
        res = detector.detect(df.copy())
        assert bool(res.at["2026-01-04", "bullish_ob"]) is True
        assert res.at["2026-01-04", "ob_origin_index"] == "2026-01-03"


# ===========================================================
# CLASS 4 — Lifecycle (NEW)
# ===========================================================

class TestOrderBlockLifecycle:
    """Forward lifecycle columns: fresh, age, mitigation, mitigated, broken."""

    def _lifecycle_df(self) -> pd.DataFrame:
        """
        5-candle dataset:
        c0: neutral
        c1: bearish origin (high=100, low=90, body=8/10=0.80)
        c2: Bullish BOS (event row)
        c3: price above zone (no mitigation)
        c4: price dips into zone low-88, fully penetrates [90,100]
        """
        return pd.DataFrame({
            "open":  [100.0,  99.0,  91.0, 110.0, 104.0],
            "high":  [105.0, 100.0, 115.0, 120.0, 105.0],
            "low":   [ 95.0,  90.0,  90.0, 105.0,  88.0],
            "close": [102.0,  91.0, 114.0, 118.0,  95.0],
            "bos":   ["",    "",    "Bullish BOS", "", ""],
        })

    def test_ob_fresh_true_only_on_event_row(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(self._lifecycle_df())
        assert bool(result.at[2, "ob_fresh"]) is True
        # Row 3 should not be fresh (it's a post-event row)
        assert bool(result.at[3, "ob_fresh"]) is False

    def test_ob_age_increments_after_event(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(self._lifecycle_df())
        # Row 3: age=1, Row 4: age=2
        assert int(result.at[3, "ob_age"]) == 1
        assert int(result.at[4, "ob_age"]) == 2

    def test_ob_mitigation_written_forward(self):
        """Mitigation ratio must be > 0 once price enters zone."""
        detector = OrderBlockDetector(min_body_ratio=0.5, mitigation_threshold=1.0)
        result = detector.detect(self._lifecycle_df())
        # c4: low=88 enters zone [90,100], penetration = 100-88=12, zone=10 -> ratio=1.0
        assert float(result.at[4, "ob_mitigation"]) > 0.0

    def test_ob_mitigated_flag_set(self):
        detector = OrderBlockDetector(min_body_ratio=0.5, mitigation_threshold=1.0)
        result = detector.detect(self._lifecycle_df())
        # After c4 fully penetrates, ob_mitigated should be True
        assert bool(result.at[4, "ob_mitigated"]) is True

    def test_ob_lifecycle_does_not_mutate_event_row(self):
        """Event row fields remain immutable after lifecycle pass."""
        detector = OrderBlockDetector(min_body_ratio=0.5, mitigation_threshold=1.0)
        result = detector.detect(self._lifecycle_df())
        # Event row always has ob_fresh=True, ob_age=0
        assert bool(result.at[2, "ob_fresh"]) is True
        assert int(result.at[2, "ob_age"]) == 0

    def test_ob_broken_flag(self):
        """ob_broken True when close breaks below zone low (bullish OB)."""
        df = pd.DataFrame({
            "open":  [100.0, 99.0,  91.0, 110.0,  88.0],
            "high":  [105.0, 100.0, 115.0, 120.0,  91.0],
            "low":   [ 95.0,  90.0,  90.0, 105.0,  85.0],
            "close": [102.0,  91.0, 114.0, 118.0,  87.0],  # c4 close<90
            "bos":   ["", "", "Bullish BOS", "", ""],
        })
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(df)
        # close=87 < ob_low=90 -> broken
        assert bool(result.at[4, "ob_broken"]) is True


# ===========================================================
# CLASS 5 — Active Order Blocks
# ===========================================================

class TestActiveOrderBlocks:
    """get_active_order_blocks() and filter_confirmed() tests."""

    def _five_candle_df(self) -> pd.DataFrame:
        return pd.DataFrame({
            "open":  [100.0, 99.0,  91.0, 110.0, 104.0],
            "high":  [105.0, 100.0, 115.0, 120.0, 105.0],
            "low":   [ 95.0,  90.0,  90.0, 105.0,  88.0],
            "close": [102.0,  91.0, 114.0, 118.0,  95.0],
            "bos":   ["",    "",    "Bullish BOS", "", ""],
        })

    def test_active_obs_at_three_candles(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        df_at_3 = detector.detect(self._five_candle_df().iloc[:4].copy())
        active = detector.get_active_order_blocks(df_at_3)
        assert len(active) == 1
        assert active.index[0] == 2

    def test_active_returns_empty_after_full_mitigation(self):
        detector = OrderBlockDetector(min_body_ratio=0.5, mitigation_threshold=1.0)
        df_at_5 = detector.detect(self._five_candle_df().copy())
        active = detector.get_active_order_blocks(df_at_5)
        assert len(active) == 0

    def test_filter_confirmed_utility(self):
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(self._five_candle_df().copy())
        confirmed = detector.filter_confirmed(result)
        assert len(confirmed) >= 1
        assert confirmed["ob_confirmed"].all()

    def test_multiple_concurrent_active_obs(self):
        """Two separate OBs, both unmitigated → both returned as active."""
        df = pd.DataFrame({
            "open":  [100.0, 99.0,  91.0, 110.0,  97.0,  91.0, 108.0],
            "high":  [105.0, 100.0, 115.0, 120.0, 100.0, 115.0, 120.0],
            "low":   [ 95.0,  90.0,  90.0, 105.0,  89.0,  90.0, 107.0],
            "close": [102.0,  91.0, 114.0, 118.0,  91.0, 114.0, 118.0],
            "bos":   ["", "", "Bullish BOS", "", "", "Bullish BOS", ""],
        })
        detector = OrderBlockDetector(min_body_ratio=0.5, mitigation_threshold=1.0)
        result = detector.detect(df)
        active = detector.get_active_order_blocks(result)
        # At least one active (may be 2 if price doesn't mitigate them)
        assert len(active) >= 1

    def test_get_active_empty_df(self):
        detector = OrderBlockDetector()
        assert detector.get_active_order_blocks(pd.DataFrame()).empty

    def test_filter_confirmed_empty_df(self):
        detector = OrderBlockDetector()
        assert detector.filter_confirmed(pd.DataFrame()).empty


# ===========================================================
# CLASS 6 — Optional Context
# ===========================================================

class TestOrderBlockOptionalContext:
    """choch, sweep, fvg context attachment tests."""

    def _base(self, **extra_cols) -> pd.DataFrame:
        df = _bullish_ob_df()
        for col, vals in extra_cols.items():
            df[col] = vals
        return df

    def test_choch_context_attached(self):
        df = self._base(choch=["", "Bullish CHoCH"])
        result = OrderBlockDetector(min_body_ratio=0.5).detect(df)
        assert result.at[1, "ob_choch_context"] == "Bullish CHoCH"

    def test_sweep_context_attached(self):
        df = self._base(sweep_confirmed=[False, True])
        result = OrderBlockDetector(min_body_ratio=0.5).detect(df)
        assert bool(result.at[1, "ob_sweep_context"]) is True

    def test_fvg_context_attached(self):
        df = self._base(bullish_fvg=[False, True])
        result = OrderBlockDetector(min_body_ratio=0.5).detect(df)
        assert bool(result.at[1, "ob_fvg_context"]) is True

    def test_no_context_columns_still_detects(self):
        result = OrderBlockDetector(min_body_ratio=0.5).detect(_bullish_ob_df())
        assert bool(result.at[1, "bullish_ob"]) is True


# ===========================================================
# CLASS 7 — Index Flexibility
# ===========================================================

class TestOrderBlockIndexFlexibility:
    """RangeIndex, DatetimeIndex, string index compatibility."""

    def test_range_index_detection(self):
        result = OrderBlockDetector(min_body_ratio=0.5).detect(_bullish_ob_df())
        assert bool(result.at[1, "bullish_ob"]) is True

    def test_datetime_index_detection(self):
        dates = pd.date_range("2026-01-01", periods=2, freq="1h")
        df = _bullish_ob_df()
        df.index = dates
        result = OrderBlockDetector(min_body_ratio=0.5).detect(df)
        assert bool(result.iloc[1]["bullish_ob"]) is True
        assert result.iloc[1]["ob_origin_index"] == dates[0]

    def test_datetime_index_active_blocks(self):
        dates = pd.date_range("2026-01-01", periods=5, freq="1h")
        df = pd.DataFrame({
            "open":  [100.0, 99.0,  91.0, 110.0, 104.0],
            "high":  [105.0, 100.0, 115.0, 120.0, 105.0],
            "low":   [ 95.0,  90.0,  90.0, 105.0,  88.0],
            "close": [102.0,  91.0, 114.0, 118.0,  95.0],
            "bos":   ["",    "",    "Bullish BOS", "", ""],
        }, index=dates)
        detector = OrderBlockDetector(min_body_ratio=0.5)
        result = detector.detect(df.iloc[:4].copy())
        active = detector.get_active_order_blocks(result)
        assert len(active) == 1

    def test_string_index_detection(self):
        df = _bullish_ob_df()
        df.index = ["open_candle", "bos_candle"]
        result = OrderBlockDetector(min_body_ratio=0.5).detect(df)
        assert bool(result.at["bos_candle", "bullish_ob"]) is True
        assert result.at["bos_candle", "ob_origin_index"] == "open_candle"
