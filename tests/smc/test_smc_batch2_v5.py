"""
=========================================================
IBSMTS - SMC Modules V5 Test Suite (Batch 2)
=========================================================
"""

import numpy as np
import pandas as pd
import pytest

from smc.breaker_block import BreakerBlockDetector
from smc.equal_levels import EqualLevelsDetector
from smc.premium_discount import PremiumDiscountDetector
from smc.stop_hunt import StopHuntDetector
from smc.liquidity_pool import LiquidityPoolDetector


class TestBreakerBlockV5:
    def test_breaker_detection(self):
        # Candle 1: Bullish OB with ob_low = 100.0
        # Candle 2: Close is 98.0 (< 100.0) -> First candle to break Bullish OB -> Bearish Breaker!
        df = pd.DataFrame({
            "open":   [ 92.0, 102.0, 100.0,  92.0],
            "high":   [100.0, 110.0, 105.0,  95.0],
            "low":    [ 90.0, 100.0,  95.0,  80.0],
            "close":  [ 95.0, 108.0,  98.0,  82.0],
            "bullish_ob": [False, True, False, False],
            "bearish_ob": [False, False, False, False],
            "ob_low":     [np.nan, 100.0, np.nan, np.nan],
            "ob_high":    [np.nan, 110.0, np.nan, np.nan],
        })
        detector = BreakerBlockDetector()
        res = detector.detect(df)

        assert bool(res.at[2, "bearish_breaker"]) is True
        assert res.at[2, "breaker_type"] == "Bearish"
        assert res.at[2, "breaker_origin_index"] == 1


class TestEqualLevelsV5:
    def test_equal_high_causality(self):
        df = pd.DataFrame({
            "open":  [ 92.0,   93.0],
            "high":  [100.0, 100.05],
            "low":   [ 90.0,   92.0],
            "close": [ 95.0,   96.0],
            "swing_high": [True, True],
        })
        detector = EqualLevelsDetector(tolerance=0.001)
        res = detector.detect(df)

        assert bool(res.at[1, "equal_high"]) is True
        assert res.at[1, "eqh_origin_index"] == 0
        assert bool(res.at[0, "equal_high"]) is False


class TestPremiumDiscountV5:
    def test_zones(self):
        df = pd.DataFrame({
            "open":  [ 85.0,  90.0, 110.0],
            "high":  [100.0, 110.0, 120.0],
            "low":   [ 80.0,  85.0,  90.0],
            "close": [ 90.0, 115.0,  85.0],
        })
        detector = PremiumDiscountDetector(lookback=2)
        res = detector.detect(df)
        assert "premium_zone" in res.columns
        assert "discount_zone" in res.columns
        assert "equilibrium_zone" in res.columns


class TestStopHuntV5:
    def test_stop_hunt_detection(self):
        df = pd.DataFrame({
            "open":  [ 95.0],
            "high":  [100.0],
            "low":   [ 80.0],
            "close": [ 98.0],
            "buy_side_sweep": [False],
            "sell_side_sweep": [True],
        })
        detector = StopHuntDetector(rejection_ratio=0.60, minimum_strength=60.0)
        res = detector.detect(df)
        assert bool(res.at[0, "stop_hunt"]) is True
        assert res.at[0, "stop_hunt_type"] == "Sell Side"
        assert res.at[0, "stop_hunt_direction"] == "BULLISH"
