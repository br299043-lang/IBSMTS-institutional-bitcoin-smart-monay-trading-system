"""
=========================================================
IBSMTS - Professional Swing Detection
Version: 5.0
=========================================================
"""

from __future__ import annotations

import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("SWING")


class SwingDetector:
    """
    Institutional Swing High / Swing Low Detector.

    Detects confirmed:
    - Swing High
    - Swing Low

    Notes
    -----
    A swing is confirmed only after `lookback` candles appear after the
    candidate candle.  The event is written on that confirmation candle,
    never backfilled onto the candidate candle.

    This confirmation delay is intentional and prevents
    using incomplete future information as if it were
    known at the candidate candle.
    """

    def __init__(self, lookback: int = 2):

        if lookback < 1:
            raise ValueError("lookback must be >= 1")

        self.lookback = lookback

    # --------------------------------------------------
    # Main Detection
    # --------------------------------------------------

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:

        if df.empty:
            logger.warning("Empty dataframe received.")
            return df

        validation = validate_ohlc_dataframe(
            df,
            required_columns=("high", "low"),
        )
        if not validation.valid:
            logger.error(
                "Swing Detection Invalid DataFrame: "
                + " ".join(validation.errors)
            )
            return df

        df = df.copy()

        # --------------------------------------------------
        # Output Columns
        # --------------------------------------------------

        df["swing_high"] = False
        df["swing_low"] = False

        # Optional price columns for downstream SMC modules
        df["swing_high_price"] = pd.NA
        df["swing_low_price"] = pd.NA

        # The originating pivot is deliberately separate from the event row.
        # This preserves causal output while allowing downstream modules to
        # identify the actual price level that was confirmed.
        df["swing_high_origin"] = pd.NA
        df["swing_low_origin"] = pd.NA

        swing_high_count = 0
        swing_low_count = 0

        # --------------------------------------------------
        # Not enough candles
        # --------------------------------------------------

        minimum_candles = (self.lookback * 2) + 1

        if len(df) < minimum_candles:

            logger.warning(
                "Not enough candles for swing detection. "
                f"Required={minimum_candles}, "
                f"Received={len(df)}"
            )

            return df

        # --------------------------------------------------
        # Swing Detection
        # --------------------------------------------------

        for confirmation_position in range(
            self.lookback * 2,
            len(df),
        ):

            pivot_position = confirmation_position - self.lookback
            confirmation_index = df.index[confirmation_position]
            pivot_index = df.index[pivot_position]

            current_high = float(df.iloc[pivot_position]["high"])
            current_low = float(df.iloc[pivot_position]["low"])

            left_highs = df.iloc[
                pivot_position - self.lookback:pivot_position
            ]["high"]

            right_highs = df.iloc[
                pivot_position + 1:confirmation_position + 1
            ]["high"]

            left_lows = df.iloc[
                pivot_position - self.lookback:pivot_position
            ]["low"]

            right_lows = df.iloc[
                pivot_position + 1:confirmation_position + 1
            ]["low"]

            # --------------------------------------------------
            # Swing High
            # --------------------------------------------------

            is_swing_high = (
                current_high > left_highs.max()
                and current_high > right_highs.max()
            )

            if is_swing_high:

                df.loc[confirmation_index, "swing_high"] = True
                df.loc[confirmation_index, "swing_high_price"] = current_high
                df.loc[confirmation_index, "swing_high_origin"] = pivot_index

                swing_high_count += 1

            # --------------------------------------------------
            # Swing Low
            # --------------------------------------------------

            is_swing_low = (
                current_low < left_lows.min()
                and current_low < right_lows.min()
            )

            if is_swing_low:

                df.loc[confirmation_index, "swing_low"] = True
                df.loc[confirmation_index, "swing_low_price"] = current_low
                df.loc[confirmation_index, "swing_low_origin"] = pivot_index

                swing_low_count += 1

        # --------------------------------------------------
        # Logging
        # --------------------------------------------------

        logger.info(
            "Swing Detection Complete | "
            f"Highs={swing_high_count} | "
            f"Lows={swing_low_count} | "
            f"Lookback={self.lookback}"
        )

        return df
