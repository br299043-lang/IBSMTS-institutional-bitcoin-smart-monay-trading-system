"""
=========================================================
IBSMTS - Liquidity Sweep V5 Comprehensive Test Suite
=========================================================
"""

import numpy as np
import pandas as pd
import pytest

from smc.liquidity_sweep import LiquiditySweepDetector


def make_sweep_sample_df():
    # Candle 0: swing high at 100.0
    # Candle 1: pull back
    # Candle 2: sweeps 100.0 (high=102.0, close=98.0) -> Rejection & Close back inside!
    df = pd.DataFrame({
        "open":  [ 95.0,  96.0,  98.0],
        "high":  [100.0,  97.0, 102.0],
        "low":   [ 90.0,  92.0,  95.0],
        "close": [ 98.0,  94.0,  96.0],
        "swing_high": [True, False, False],
        "swing_low":  [False, True, False],
    })
    return df


class TestLiquiditySweepValidation:
    def test_empty_df(self):
        detector = LiquiditySweepDetector()
        res = detector.detect(pd.DataFrame())
        assert res.empty
        assert "buy_side_sweep" in res.columns

    def test_missing_columns(self):
        detector = LiquiditySweepDetector()
        df = pd.DataFrame({"open": [100.0], "high": [105.0]})
        res = detector.detect(df)
        assert "buy_side_sweep" in res.columns
        assert not bool(res.at[res.index[0], "buy_side_sweep"])


class TestLiquiditySweepDetection:
    def test_bsl_sweep_detection(self):
        df = make_sweep_sample_df()
        detector = LiquiditySweepDetector(tolerance=0.001, min_rejection_ratio=0.30)
        res = detector.detect(df)

        assert bool(res.at[2, "buy_side_sweep"]) is True
        assert bool(res.at[2, "sell_side_sweep"]) is False
        assert res.at[2, "sweep_direction"] == "BEARISH"
        assert res.at[2, "sweep_price"] == 102.0
        assert res.at[2, "sweep_level"] == 100.0
        assert bool(res.at[2, "sweep_confirmed"]) is True

    def test_ssl_sweep_detection(self):
        # Candle 0: swing low at 90.0
        # Candle 1: pull up
        # Candle 2: dips to 88.0 and closes at 93.0
        df = pd.DataFrame({
            "open":  [ 95.0,  94.0,  92.0],
            "high":  [ 98.0,  97.0,  96.0],
            "low":   [ 90.0,  92.0,  88.0],
            "close": [ 92.0,  95.0,  94.0],
            "swing_high": [False, False, False],
            "swing_low":  [True, False, False],
        })
        detector = LiquiditySweepDetector(tolerance=0.001, min_rejection_ratio=0.30)
        res = detector.detect(df)

        assert bool(res.at[2, "sell_side_sweep"]) is True
        assert bool(res.at[2, "buy_side_sweep"]) is False
        assert res.at[2, "sweep_direction"] == "BULLISH"
        assert res.at[2, "sweep_price"] == 88.0
        assert res.at[2, "sweep_level"] == 90.0


class TestLiquiditySweepCausality:
    def test_prefix_invariance(self):
        df_full = make_sweep_sample_df()
        # Add candle 3
        extra = pd.DataFrame({
            "open": [96.0],
            "high": [97.0],
            "low": [93.0],
            "close": [94.0],
            "swing_high": [False],
            "swing_low": [False],
        }, index=[3])
        df_full = pd.concat([df_full, extra])

        detector = LiquiditySweepDetector()
        res_prefix = detector.detect(df_full.iloc[:3].copy())
        res_full = detector.detect(df_full.copy())

        # Candle 2 sweep must be identical in both runs
        assert bool(res_prefix.at[2, "buy_side_sweep"]) == bool(res_full.at[2, "buy_side_sweep"])
        assert res_prefix.at[2, "sweep_price"] == res_full.at[2, "sweep_price"]
        assert not bool(res_full.at[1, "buy_side_sweep"])
