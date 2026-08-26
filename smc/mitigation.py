"""
=========================================================
IBSMTS - Smart Money Mitigation Engine
Version: 5.0
=========================================================

Purpose
-------
Professional mitigation detection for:

- Bullish Order Blocks
- Bearish Order Blocks
- Bullish Fair Value Gaps
- Bearish Fair Value Gaps

V5 Features
-----------
- First Touch
- Partial Mitigation
- Deep Mitigation
- Full Mitigation
- Zone Invalidation
- Mitigation Percentage
- Mitigation Strength
- Mitigation Price
- Bars Since Creation
- Touch Count
- Active / Mitigated / Invalidated State
- V3/V4 column compatibility
- No future-data leakage
- Safe positional indexing
- Custom DataFrame index support

Important
---------
This module detects zone interaction only.
It does NOT generate trading signals.
"""

from __future__ import annotations

import pandas as pd

from utils.logger import get_logger


logger = get_logger("MITIGATION")


class MitigationDetector:
    """
    Institutional Smart Money Mitigation Engine V5.
    """

    def __init__(
        self,
        partial_threshold: float = 0.25,
        deep_threshold: float = 0.75,
        invalidation_on_close: bool = True,
    ) -> None:

        if not 0.0 < partial_threshold < 1.0:
            raise ValueError(
                "partial_threshold must be between 0 and 1."
            )

        if not 0.0 < deep_threshold <= 1.0:
            raise ValueError(
                "deep_threshold must be between 0 and 1."
            )

        if partial_threshold >= deep_threshold:
            raise ValueError(
                "partial_threshold must be smaller "
                "than deep_threshold."
            )

        self.partial_threshold = partial_threshold
        self.deep_threshold = deep_threshold
        self.invalidation_on_close = invalidation_on_close

    # =====================================================
    # MAIN
    # =====================================================

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:

        if df.empty:
            logger.warning(
                "Empty dataframe received."
            )
            return df

        df = df.copy()

        required_columns = [
            "open",
            "high",
            "low",
            "close",

            "bullish_ob",
            "bearish_ob",
            "ob_high",
            "ob_low",

            "bullish_fvg",
            "bearish_fvg",
            "fvg_high",
            "fvg_low",
        ]

        missing = [
            column
            for column in required_columns
            if column not in df.columns
        ]

        if missing:

            logger.error(
                f"Missing required columns: {missing}"
            )

            return df

        self._create_columns(df)

        total_ob = 0
        total_fvg = 0

        # -------------------------------------------------
        # Scan zones using POSITIONAL indexing.
        # -------------------------------------------------

        for origin_position in range(len(df)):

            # =============================================
            # BULLISH ORDER BLOCK
            # =============================================

            if self._is_true(
                df.iloc[origin_position]["bullish_ob"]
            ):

                zone_high = self._safe_float(
                    df.iloc[origin_position]["ob_high"]
                )

                zone_low = self._safe_float(
                    df.iloc[origin_position]["ob_low"]
                )

                if self._valid_zone(
                    zone_high,
                    zone_low,
                ):

                    self._process_zone(
                        df=df,
                        origin_position=origin_position,
                        zone_high=zone_high,
                        zone_low=zone_low,
                        source="ORDER_BLOCK",
                        direction="BULLISH",
                    )

                    total_ob += 1

            # =============================================
            # BEARISH ORDER BLOCK
            # =============================================

            if self._is_true(
                df.iloc[origin_position]["bearish_ob"]
            ):

                zone_high = self._safe_float(
                    df.iloc[origin_position]["ob_high"]
                )

                zone_low = self._safe_float(
                    df.iloc[origin_position]["ob_low"]
                )

                if self._valid_zone(
                    zone_high,
                    zone_low,
                ):

                    self._process_zone(
                        df=df,
                        origin_position=origin_position,
                        zone_high=zone_high,
                        zone_low=zone_low,
                        source="ORDER_BLOCK",
                        direction="BEARISH",
                    )

                    total_ob += 1

            # =============================================
            # BULLISH FVG
            # =============================================

            if self._is_true(
                df.iloc[origin_position]["bullish_fvg"]
            ):

                zone_high = self._safe_float(
                    df.iloc[origin_position]["fvg_high"]
                )

                zone_low = self._safe_float(
                    df.iloc[origin_position]["fvg_low"]
                )

                if self._valid_zone(
                    zone_high,
                    zone_low,
                ):

                    self._process_zone(
                        df=df,
                        origin_position=origin_position,
                        zone_high=zone_high,
                        zone_low=zone_low,
                        source="FVG",
                        direction="BULLISH",
                    )

                    total_fvg += 1

            # =============================================
            # BEARISH FVG
            # =============================================

            if self._is_true(
                df.iloc[origin_position]["bearish_fvg"]
            ):

                zone_high = self._safe_float(
                    df.iloc[origin_position]["fvg_high"]
                )

                zone_low = self._safe_float(
                    df.iloc[origin_position]["fvg_low"]
                )

                if self._valid_zone(
                    zone_high,
                    zone_low,
                ):

                    self._process_zone(
                        df=df,
                        origin_position=origin_position,
                        zone_high=zone_high,
                        zone_low=zone_low,
                        source="FVG",
                        direction="BEARISH",
                    )

                    total_fvg += 1

        logger.info(
            "Mitigation V5 Complete | "
            f"OB Zones={total_ob} | "
            f"FVG Zones={total_fvg}"
        )

        return df

    # =====================================================
    # CREATE OUTPUT COLUMNS
    # =====================================================

    @staticmethod
    def _create_columns(
        df: pd.DataFrame,
    ) -> None:

        # -------------------------------------------------
        # Existing compatibility columns
        # -------------------------------------------------

        df["bullish_ob_mitigated"] = False
        df["bearish_ob_mitigated"] = False

        df["bullish_fvg_mitigated"] = False
        df["bearish_fvg_mitigated"] = False

        df["mitigation_type"] = ""
        df["mitigation_price"] = None

        # -------------------------------------------------
        # V5 generic state
        # -------------------------------------------------

        df["mitigation_source"] = ""
        df["mitigation_direction"] = ""

        df["mitigation_status"] = "NONE"

        df["mitigation_percentage"] = 0.0
        df["mitigation_strength"] = 0.0

        df["mitigation_bars"] = 0
        df["mitigation_touch_count"] = 0

        df["mitigation_zone_high"] = None
        df["mitigation_zone_low"] = None

        df["mitigation_distance"] = 0.0

        df["zone_active"] = False
        df["zone_mitigated"] = False
        df["zone_invalidated"] = False

    # =====================================================
    # PROCESS ONE COMPLETE ZONE
    # =====================================================

    def _process_zone(
        self,
        df: pd.DataFrame,
        origin_position: int,
        zone_high: float,
        zone_low: float,
        source: str,
        direction: str,
    ) -> None:

        zone_size = zone_high - zone_low

        first_touch_position = None
        deepest_position = None

        deepest_percentage = 0.0
        deepest_price = None

        touch_count = 0
        invalidated = False
        fully_mitigated = False

        # -------------------------------------------------
        # IMPORTANT:
        # Start AFTER zone creation.
        #
        # This prevents the creation candle from being
        # incorrectly classified as mitigation.
        # -------------------------------------------------

        for position in range(
            origin_position + 1,
            len(df),
        ):

            candle = df.iloc[position]

            high = self._safe_float(
                candle["high"]
            )

            low = self._safe_float(
                candle["low"]
            )

            close = self._safe_float(
                candle["close"]
            )

            if (
                high is None
                or low is None
                or close is None
            ):
                continue

            # =============================================
            # BULLISH ZONE
            # =============================================

            if direction == "BULLISH":

                # No interaction yet.
                if low > zone_high:
                    continue

                # -----------------------------------------
                # Zone penetration
                # -----------------------------------------

                penetration = (
                    zone_high
                    - max(low, zone_low)
                )

                penetration = max(
                    0.0,
                    min(
                        penetration,
                        zone_size,
                    ),
                )

                percentage = (
                    penetration / zone_size
                )

                # -----------------------------------------
                # Touch
                # -----------------------------------------

                touch_count += 1

                if first_touch_position is None:
                    first_touch_position = position

                # -----------------------------------------
                # Deepest penetration
                # -----------------------------------------

                if percentage >= deepest_percentage:

                    deepest_percentage = percentage
                    deepest_position = position
                    deepest_price = low

                # -----------------------------------------
                # Full mitigation
                # -----------------------------------------

                if low <= zone_low:

                    fully_mitigated = True

                # -----------------------------------------
                # Invalidation
                # -----------------------------------------

                if self.invalidation_on_close:

                    if close < zone_low:
                        invalidated = True

                else:

                    if low < zone_low:
                        invalidated = True

            # =============================================
            # BEARISH ZONE
            # =============================================

            else:

                # No interaction yet.
                if high < zone_low:
                    continue

                # -----------------------------------------
                # Zone penetration
                # -----------------------------------------

                penetration = (
                    min(high, zone_high)
                    - zone_low
                )

                penetration = max(
                    0.0,
                    min(
                        penetration,
                        zone_size,
                    ),
                )

                percentage = (
                    penetration / zone_size
                )

                # -----------------------------------------
                # Touch
                # -----------------------------------------

                touch_count += 1

                if first_touch_position is None:
                    first_touch_position = position

                # -----------------------------------------
                # Deepest penetration
                # -----------------------------------------

                if percentage >= deepest_percentage:

                    deepest_percentage = percentage
                    deepest_position = position
                    deepest_price = high

                # -----------------------------------------
                # Full mitigation
                # -----------------------------------------

                if high >= zone_high:

                    fully_mitigated = True

                # -----------------------------------------
                # Invalidation
                # -----------------------------------------

                if self.invalidation_on_close:

                    if close > zone_high:
                        invalidated = True

                else:

                    if high > zone_high:
                        invalidated = True

            # -------------------------------------------------
            # Once zone is fully consumed or invalidated,
            # the zone lifecycle ends.
            # -------------------------------------------------

            if fully_mitigated or invalidated:
                break

        # -------------------------------------------------
        # No mitigation found
        # -------------------------------------------------

        if first_touch_position is None:

            self._mark_zone_active(
                df=df,
                origin_position=origin_position,
                zone_high=zone_high,
                zone_low=zone_low,
            )

            return

        # -------------------------------------------------
        # Final event = deepest interaction
        # -------------------------------------------------

        event_position = (
            deepest_position
            if deepest_position is not None
            else first_touch_position
        )

        event_index = df.index[
            event_position
        ]

        bars = (
            event_position
            - origin_position
        )

        status = self._get_status(
            percentage=deepest_percentage,
            fully_mitigated=fully_mitigated,
            invalidated=invalidated,
        )

        self._write_result(
            df=df,
            index=event_index,
            source=source,
            direction=direction,
            status=status,
            percentage=deepest_percentage,
            price=deepest_price,
            bars=bars,
            touch_count=touch_count,
            zone_high=zone_high,
            zone_low=zone_low,
            invalidated=invalidated,
            fully_mitigated=fully_mitigated,
        )

    # =====================================================
    # ACTIVE ZONE
    # =====================================================

    @staticmethod
    def _mark_zone_active(
        df: pd.DataFrame,
        origin_position: int,
        zone_high: float,
        zone_low: float,
    ) -> None:

        index = df.index[
            origin_position
        ]

        df.loc[
            index,
            "zone_active"
        ] = True

        df.loc[
            index,
            "mitigation_zone_high"
        ] = zone_high

        df.loc[
            index,
            "mitigation_zone_low"
        ] = zone_low

    # =====================================================
    # WRITE MITIGATION EVENT
    # =====================================================

    def _write_result(
        self,
        df: pd.DataFrame,
        index,
        source: str,
        direction: str,
        status: str,
        percentage: float,
        price,
        bars: int,
        touch_count: int,
        zone_high: float,
        zone_low: float,
        invalidated: bool,
        fully_mitigated: bool,
    ) -> None:

        percentage_value = round(
            percentage * 100.0,
            2,
        )

        strength = self._calculate_strength(
            percentage
        )

        distance = 0.0

        if price is not None:

            if direction == "BULLISH":

                distance = abs(
                    zone_high - price
                )

            else:

                distance = abs(
                    price - zone_low
                )

        # -------------------------------------------------
        # V5 generic columns
        # -------------------------------------------------

        df.loc[
            index,
            "mitigation_source"
        ] = source

        df.loc[
            index,
            "mitigation_direction"
        ] = direction

        df.loc[
            index,
            "mitigation_status"
        ] = status

        df.loc[
            index,
            "mitigation_percentage"
        ] = percentage_value

        df.loc[
            index,
            "mitigation_strength"
        ] = strength

        df.loc[
            index,
            "mitigation_bars"
        ] = bars

        df.loc[
            index,
            "mitigation_touch_count"
        ] = touch_count

        df.loc[
            index,
            "mitigation_price"
        ] = price

        df.loc[
            index,
            "mitigation_zone_high"
        ] = zone_high

        df.loc[
            index,
            "mitigation_zone_low"
        ] = zone_low

        df.loc[
            index,
            "mitigation_distance"
        ] = round(
            distance,
            8,
        )

        df.loc[
            index,
            "zone_active"
        ] = False

        df.loc[
            index,
            "zone_mitigated"
        ] = True

        df.loc[
            index,
            "zone_invalidated"
        ] = invalidated

        # -------------------------------------------------
        # Compatibility field
        # -------------------------------------------------

        df.loc[
            index,
            "mitigation_type"
        ] = (
            f"{direction.title()} {source}"
        )

        # -------------------------------------------------
        # Legacy-compatible flags
        # -------------------------------------------------

        if source == "ORDER_BLOCK":

            if direction == "BULLISH":

                df.loc[
                    index,
                    "bullish_ob_mitigated"
                ] = True

            else:

                df.loc[
                    index,
                    "bearish_ob_mitigated"
                ] = True

        elif source == "FVG":

            if direction == "BULLISH":

                df.loc[
                    index,
                    "bullish_fvg_mitigated"
                ] = True

            else:

                df.loc[
                    index,
                    "bearish_fvg_mitigated"
                ] = True

    # =====================================================
    # STATUS
    # =====================================================

    def _get_status(
        self,
        percentage: float,
        fully_mitigated: bool,
        invalidated: bool,
    ) -> str:

        if invalidated:
            return "INVALIDATED"

        if fully_mitigated:
            return "FULL"

        if percentage >= self.deep_threshold:
            return "DEEP"

        if percentage >= self.partial_threshold:
            return "PARTIAL"

        return "FIRST_TOUCH"

    # =====================================================
    # STRENGTH
    # =====================================================

    @staticmethod
    def _calculate_strength(
        percentage: float,
    ) -> float:

        percentage = max(
            0.0,
            min(
                percentage,
                1.0,
            ),
        )

        return round(
            percentage * 100.0,
            2,
        )

    # =====================================================
    # VALIDATION HELPERS
    # =====================================================

    @staticmethod
    def _valid_zone(
        zone_high,
        zone_low,
    ) -> bool:

        if zone_high is None:
            return False

        if zone_low is None:
            return False

        if zone_high <= zone_low:
            return False

        return True

    @staticmethod
    def _safe_float(
        value,
    ):

        if pd.isna(value):
            return None

        try:
            return float(value)

        except (
            TypeError,
            ValueError,
        ):

            return None

    @staticmethod
    def _is_true(
        value,
    ) -> bool:

        if pd.isna(value):
            return False

        return bool(value)