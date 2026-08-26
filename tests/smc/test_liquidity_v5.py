"""
=========================================================
IBSMTS - Liquidity V5 Comprehensive Test Suite
=========================================================
"""

import numpy as np
import pandas as pd
import pytest

from smc.liquidity import LiquidityDetector


def make_liquidity_sample_df():
    df = pd.DataFrame({
        "open":  [100.0, 105.0,  95.0, 110.0],
        "high":  [106.0, 112.0,  98.0, 115.0],
        "low":   [ 98.0, 102.0,  90.0, 104.0],
        "close": [105.0, 108.0,  92.0, 108.0],
        "swing_high": [False, True, False, False],
        "swing_low":  [False, False, True, False],
    })
    return df


class TestLiquidityV5:
    def test_bsl_ssl_registration(self):
        df = make_liquidity_sample_df()
        detector = LiquidityDetector()
        res = detector.detect(df)

        assert bool(res.at[1, "buy_side_liquidity"]) is True
        assert res.at[1, "liquidity_type"] == "BSL"
        assert res.at[1, "liquidity_price"] == 112.0

        assert bool(res.at[2, "sell_side_liquidity"]) is True
        assert res.at[2, "liquidity_type"] == "SSL"
        assert res.at[2, "liquidity_price"] == 90.0

    def test_causal_sweep_detection(self):
        # Candle 3 sweeps candle 1 BSL (high=115 >= 112, close=108 < 112)
        df = make_liquidity_sample_df()
        detector = LiquidityDetector()
        res = detector.detect(df)

        assert bool(res.at[3, "buy_side_sweep"]) is True
        assert res.at[3, "sweep_direction"] == "BEARISH"
        assert res.at[3, "sweep_price"] == 115.0
        # Historical origin candle 1 remains intact
        assert bool(res.at[1, "buy_side_liquidity"]) is True
