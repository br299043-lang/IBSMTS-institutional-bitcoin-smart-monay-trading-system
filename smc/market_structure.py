"""
=========================================================
IBSMTS - Institutional Market Structure Engine
Version: 5.0
=========================================================
"""

from __future__ import annotations

import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("MARKET_STRUCTURE")


class MarketStructure:
    """
    Advanced Market Structure Engine V5.

    Detects:
    - HH  : Higher High
    - HL  : Higher Low
    - LH  : Lower High
    - LL  : Lower Low

    Additional V5 Features:
    - Confirmed swing-based structure
    - Structure direction
    - Trend state
    - Bullish / Bearish structure
    - Structure strength
    - Break reference levels
    - Internal structure
    - External structure
    - Premium downstream compatibility

    Existing column compatibility:
    - structure
    """

    def __init__(
        self,
        swing_lookback: int = 2,
        min_structure_distance: float = 0.0,
    ):
        self.swing_lookback = max(1, swing_lookback)
        self.min_structure_distance = max(
            0.0,
            min_structure_distance,
        )

    # =====================================================
    # MAIN
    # =====================================================

    def analyze(self, df: pd.DataFrame) -> pd.DataFrame:

        if df.empty:
            logger.warning("Empty dataframe received.")
            return df

        df = df.copy()

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error(
                "Market Structure Invalid DataFrame: "
                + " ".join(validation.errors)
            )
            return df

        missing_swings = [
            column
            for column in ("swing_high", "swing_low")
            if column not in df.columns
        ]
        if missing_swings:
            logger.error(
                "Market Structure requires confirmed SwingDetector output: "
                + ", ".join(missing_swings)
            )
            return df

        self._create_columns(df)

        # SwingDetector is the only swing authority.  Its events occur on the
        # confirmation candle, while its price fields reference the pivot.
        swing_high = df["swing_high"].fillna(False).astype(bool)
        swing_low = df["swing_low"].fillna(False).astype(bool)

        # -------------------------------------------------
        # Process confirmed swing highs
        # -------------------------------------------------

        last_high = None
        previous_high = None

        last_low = None
        previous_low = None

        structure_events = 0

        for i in range(len(df)):

            idx = df.index[i]

            high = self._confirmed_swing_price(
                df,
                idx,
                "swing_high_price",
                "high",
            )
            low = self._confirmed_swing_price(
                df,
                idx,
                "swing_low_price",
                "low",
            )

            # =============================================
            # SWING HIGH
            # =============================================

            if swing_high.iloc[i]:

                previous_high = last_high
                last_high = high

                df.loc[idx, "last_swing_high"] = high

                if previous_high is not None:

                    distance = abs(
                        high - previous_high
                    )

                    if distance >= self._minimum_distance(
                        previous_high
                    ):

                        if high > previous_high:

                            df.loc[idx, "structure"] = "HH"
                            df.loc[idx, "structure_type"] = "HIGH"
                            df.loc[idx, "structure_bias"] = "Bullish"

                            df.loc[idx, "structure_strength"] = (
                                self._structure_strength(
                                    high,
                                    previous_high,
                                )
                            )

                            structure_events += 1

                        elif high < previous_high:

                            df.loc[idx, "structure"] = "LH"
                            df.loc[idx, "structure_type"] = "HIGH"
                            df.loc[idx, "structure_bias"] = "Bearish"

                            df.loc[idx, "structure_strength"] = (
                                self._structure_strength(
                                    high,
                                    previous_high,
                                )
                            )

                            structure_events += 1

            # =============================================
            # SWING LOW
            # =============================================

            if swing_low.iloc[i]:

                previous_low = last_low
                last_low = low

                df.loc[idx, "last_swing_low"] = low

                if previous_low is not None:

                    distance = abs(
                        low - previous_low
                    )

                    if distance >= self._minimum_distance(
                        previous_low
                    ):

                        if low > previous_low:

                            df.loc[idx, "structure"] = "HL"
                            df.loc[idx, "structure_type"] = "LOW"
                            df.loc[idx, "structure_bias"] = "Bullish"

                            df.loc[idx, "structure_strength"] = (
                                self._structure_strength(
                                    low,
                                    previous_low,
                                )
                            )

                            structure_events += 1

                        elif low < previous_low:

                            df.loc[idx, "structure"] = "LL"
                            df.loc[idx, "structure_type"] = "LOW"
                            df.loc[idx, "structure_bias"] = "Bearish"

                            df.loc[idx, "structure_strength"] = (
                                self._structure_strength(
                                    low,
                                    previous_low,
                                )
                            )

                            structure_events += 1

        # -------------------------------------------------
        # Forward-fill latest structural information
        # -------------------------------------------------

        df["last_swing_high"] = (
            df["last_swing_high"]
            .ffill()
        )

        df["last_swing_low"] = (
            df["last_swing_low"]
            .ffill()
        )

        # -------------------------------------------------
        # Determine current trend
        # -------------------------------------------------

        self._calculate_trend(df)

        # -------------------------------------------------
        # Internal / External Structure
        # -------------------------------------------------

        self._calculate_structure_layers(df)

        # -------------------------------------------------
        # Structure state
        # -------------------------------------------------

        self._calculate_structure_state(df)

        # -------------------------------------------------
        # Structure quality
        # -------------------------------------------------

        self._calculate_structure_quality(df)

        logger.info(
            "Market Structure V5 Complete | "
            f"Structure Events={structure_events}"
        )

        return df

    # =====================================================
    # COLUMN CREATION
    # =====================================================

    def _create_columns(
        self,
        df: pd.DataFrame,
    ) -> None:

        df["structure"] = ""

        df["structure_type"] = ""
        df["structure_bias"] = ""

        df["structure_strength"] = 0.0

        df["last_swing_high"] = None
        df["last_swing_low"] = None

        df["trend"] = "Neutral"
        df["trend_strength"] = 0.0

        df["internal_structure"] = ""
        df["external_structure"] = ""

        df["structure_state"] = "Neutral"

        df["bullish_structure"] = False
        df["bearish_structure"] = False

        df["structure_quality"] = 0.0

    # =====================================================
    # CONFIRMED SWING VALUE
    # =====================================================

    @staticmethod
    def _confirmed_swing_price(
        df: pd.DataFrame,
        idx,
        price_column: str,
        fallback_column: str,
    ) -> float:
        """Return the pivot price carried by a confirmed swing event."""

        if price_column in df.columns:
            value = df.loc[idx, price_column]
            if pd.notna(value):
                return float(value)

        return float(df.loc[idx, fallback_column])

    # =====================================================
    # MINIMUM STRUCTURE DISTANCE
    # =====================================================

    def _minimum_distance(
        self,
        reference: float,
    ) -> float:

        if self.min_structure_distance == 0:
            return 0.0

        return abs(reference) * (
            self.min_structure_distance / 100
        )

    # =====================================================
    # STRUCTURE STRENGTH
    # =====================================================

    def _structure_strength(
        self,
        current: float,
        previous: float,
    ) -> float:

        if previous == 0:
            return 0.0

        strength = (
            abs(current - previous)
            / abs(previous)
        ) * 100

        return round(
            strength,
            4,
        )

    # =====================================================
    # TREND ENGINE
    # =====================================================

    def _calculate_trend(
        self,
        df: pd.DataFrame,
    ) -> None:

        current_trend = "Neutral"
        current_strength = 0.0

        for idx in df.index:

            structure = df.loc[
                idx,
                "structure",
            ]

            if structure in ["HH", "HL"]:

                current_trend = "Bullish"

                current_strength = df.loc[
                    idx,
                    "structure_strength",
                ]

            elif structure in ["LH", "LL"]:

                current_trend = "Bearish"

                current_strength = df.loc[
                    idx,
                    "structure_strength",
                ]

            df.loc[
                idx,
                "trend",
            ] = current_trend

            df.loc[
                idx,
                "trend_strength",
            ] = current_strength

            if current_trend == "Bullish":

                df.loc[
                    idx,
                    "bullish_structure",
                ] = True

            elif current_trend == "Bearish":

                df.loc[
                    idx,
                    "bearish_structure",
                ] = True

    # =====================================================
    # INTERNAL / EXTERNAL STRUCTURE
    # =====================================================

    def _calculate_structure_layers(
        self,
        df: pd.DataFrame,
    ) -> None:

        structure_count = 0

        for idx in df.index:

            structure = df.loc[
                idx,
                "structure",
            ]

            if structure == "":
                continue

            structure_count += 1

            # Every confirmed structural event
            # is available as external structure.
            if structure_count <= 2:

                df.loc[
                    idx,
                    "internal_structure",
                ] = structure

            else:

                df.loc[
                    idx,
                    "external_structure",
                ] = structure

    # =====================================================
    # STRUCTURE STATE
    # =====================================================

    def _calculate_structure_state(
        self,
        df: pd.DataFrame,
    ) -> None:

        last_structure = ""

        for idx in df.index:

            structure = df.loc[
                idx,
                "structure",
            ]

            if structure != "":

                last_structure = structure

            if last_structure in ["HH", "HL"]:

                df.loc[
                    idx,
                    "structure_state",
                ] = "Bullish"

            elif last_structure in ["LH", "LL"]:

                df.loc[
                    idx,
                    "structure_state",
                ] = "Bearish"

            else:

                df.loc[
                    idx,
                    "structure_state",
                ] = "Neutral"

    # =====================================================
    # STRUCTURE QUALITY
    # =====================================================

    def _calculate_structure_quality(
        self,
        df: pd.DataFrame,
    ) -> None:

        for idx in df.index:

            strength = float(
                df.loc[
                    idx,
                    "structure_strength",
                ]
            )

            trend_strength = float(
                df.loc[
                    idx,
                    "trend_strength",
                ]
            )

            quality = (
                strength * 0.6
                + trend_strength * 0.4
            )

            df.loc[
                idx,
                "structure_quality",
            ] = round(
                min(100.0, quality),
                2,
            )

    detect = analyze
