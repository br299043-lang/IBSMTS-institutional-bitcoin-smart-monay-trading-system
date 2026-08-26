"""
=========================================================
IBSMTS - Institutional Order Block Detection
Version: 5.0 (Causal + Full Backward Compatibility)
=========================================================

An Order Block (OB) is an institutional footprint formed by the last opposing
candle prior to a significant structural break (BOS) or strong displacement.

V5 Causal Invariants:
- Events are emitted ONLY at the confirmation candle (when BOS is confirmed),
  never backfilled to the origin candle row.
- Historical event rows remain immutable.
- Forward lifecycle (mitigation, freshness, break) is tracked forward in time
  without mutating historical event rows.
- Schema validation via smc.schema.
- Non-integer & DatetimeIndex safety using positional mapping.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from smc.schema import validate_ohlc_dataframe
from utils.logger import get_logger

logger = get_logger("ORDER_BLOCK")


class OrderBlockDetector:
    """Causal Smart Money Order Block Engine V5."""

    def __init__(
        self,
        min_body_ratio: float = 0.50,
        min_strength: float = 0.0,
        require_bos: bool = True,
        require_displacement: bool = False,
        mitigation_threshold: float = 1.0,
    ):
        """Initialize OrderBlockDetector V5.

        Parameters
        ----------
        min_body_ratio : float
            Minimum body-to-range ratio of origin candle (0.0 - 1.0).
        min_strength : float
            Minimum calculated strength score (0.0 - 100.0).
        require_bos : bool
            Whether BOS confirmation on current candle is mandatory.
        require_displacement : bool
            Whether displacement candle is required.
        mitigation_threshold : float
            Fraction of zone penetration required to declare mitigation (0.0 - 1.0).
        """
        self.min_body_ratio = float(min_body_ratio)
        self.min_strength = float(min_strength)
        self.require_bos = bool(require_bos)
        self.require_displacement = bool(require_displacement)
        self.mitigation_threshold = float(mitigation_threshold)

    def _create_columns(self, df: pd.DataFrame) -> None:
        """Initialize all output columns with safe default values."""
        df["bullish_ob"] = False
        df["bearish_ob"] = False
        df["ob_type"] = ""
        df["ob_high"] = np.nan
        df["ob_low"] = np.nan
        df["ob_mid"] = np.nan
        df["ob_size"] = 0.0
        df["ob_strength"] = 0.0
        df["ob_body_ratio"] = 0.0
        df["ob_displacement"] = False
        df["ob_confirmed"] = False
        df["ob_fresh"] = False
        df["ob_mitigated"] = False
        df["ob_broken"] = False
        df["ob_breaker_ready"] = False
        df["ob_origin_index"] = None
        df["ob_confirmation_index"] = None
        df["ob_event_index"] = None
        df["ob_bos_context"] = ""
        df["ob_choch_context"] = ""
        df["ob_sweep_context"] = False
        df["ob_fvg_context"] = False
        df["ob_age"] = 0
        df["ob_mitigation"] = 0.0

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect causal bullish and bearish order blocks.

        Events are emitted strictly at confirmation candle i (BOS confirmation),
        with immutable event metadata.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame containing OHLC and optional SMC context columns.

        Returns
        -------
        pd.DataFrame
            Copy of df with all order block columns populated.
        """
        if df.empty:
            logger.warning("Empty dataframe received.")
            df = df.copy()
            self._create_columns(df)
            return df

        if not isinstance(df, pd.DataFrame):
            return df

        df = df.copy()

        # Validate required columns
        required = ["open", "high", "low", "close"]
        for col in required:
            if col not in df.columns:
                logger.error(f"Missing required column: {col}")
                self._create_columns(df)
                return df

        validation = validate_ohlc_dataframe(df)
        if not validation.valid:
            logger.error("OrderBlock Invalid DataFrame: " + " ".join(validation.errors))
            self._create_columns(df)
            return df

        if not df.index.is_unique:
            logger.error("OrderBlock Invalid DataFrame: Index must be unique.")
            self._create_columns(df)
            return df

        if pd.api.types.is_numeric_dtype(df.index.dtype) or pd.api.types.is_datetime64_any_dtype(df.index.dtype):
            if not df.index.is_monotonic_increasing:
                logger.error("OrderBlock Invalid DataFrame: Index must be unique and sorted.")
                self._create_columns(df)
                return df

        if self.require_bos and "bos" not in df.columns:
            logger.error("Missing required column: bos")
            self._create_columns(df)
            return df

        self._create_columns(df)

        bullish_count = 0
        bearish_count = 0
        confirmed_count = 0

        # Positional detection loop
        for i in range(1, len(df)):
            idx = df.index[i]
            previous_idx = df.index[i - 1]

            prev_open = float(df.at[previous_idx, "open"])
            prev_high = float(df.at[previous_idx, "high"])
            prev_low = float(df.at[previous_idx, "low"])
            prev_close = float(df.at[previous_idx, "close"])

            candle_range = prev_high - prev_low
            if candle_range <= 0:
                continue

            body = abs(prev_close - prev_open)
            body_ratio = body / candle_range

            if body_ratio < self.min_body_ratio:
                continue

            displacement = self._detect_displacement(df, i)
            if self.require_displacement and not displacement:
                continue

            bos_val = str(df.at[idx, "bos"]) if "bos" in df.columns else ""
            bullish_bos = (bos_val == "Bullish BOS")
            bearish_bos = (bos_val == "Bearish BOS")

            if not self.require_bos:
                curr_open = float(df.at[idx, "open"])
                curr_close = float(df.at[idx, "close"])
                bullish_bos = (curr_close > curr_open and displacement)
                bearish_bos = (curr_close < curr_open and displacement)

            # Bullish Order Block: Prev candle bearish, current candle bullish BOS
            if prev_close < prev_open and bullish_bos:
                strength = self._calculate_strength(
                    body_ratio=body_ratio,
                    displacement=displacement,
                    bos=True,
                )
                if strength < self.min_strength:
                    continue

                df.at[idx, "bullish_ob"] = True
                df.at[idx, "ob_type"] = "Bullish"
                df.at[idx, "ob_high"] = prev_high
                df.at[idx, "ob_low"] = prev_low
                df.at[idx, "ob_mid"] = (prev_high + prev_low) / 2.0
                df.at[idx, "ob_size"] = round(prev_high - prev_low, 8)
                df.at[idx, "ob_strength"] = strength
                df.at[idx, "ob_body_ratio"] = round(body_ratio * 100, 2)
                df.at[idx, "ob_displacement"] = displacement
                df.at[idx, "ob_confirmed"] = True
                df.at[idx, "ob_fresh"] = True
                df.at[idx, "ob_origin_index"] = previous_idx
                df.at[idx, "ob_confirmation_index"] = idx
                df.at[idx, "ob_event_index"] = idx
                df.at[idx, "ob_bos_context"] = bos_val

                self._apply_optional_context(df, idx, i)

                bullish_count += 1
                confirmed_count += 1

            # Bearish Order Block: Prev candle bullish, current candle bearish BOS
            elif prev_close > prev_open and bearish_bos:
                strength = self._calculate_strength(
                    body_ratio=body_ratio,
                    displacement=displacement,
                    bos=True,
                )
                if strength < self.min_strength:
                    continue

                df.at[idx, "bearish_ob"] = True
                df.at[idx, "ob_type"] = "Bearish"
                df.at[idx, "ob_high"] = prev_high
                df.at[idx, "ob_low"] = prev_low
                df.at[idx, "ob_mid"] = (prev_high + prev_low) / 2.0
                df.at[idx, "ob_size"] = round(prev_high - prev_low, 8)
                df.at[idx, "ob_strength"] = strength
                df.at[idx, "ob_body_ratio"] = round(body_ratio * 100, 2)
                df.at[idx, "ob_displacement"] = displacement
                df.at[idx, "ob_confirmed"] = True
                df.at[idx, "ob_fresh"] = True
                df.at[idx, "ob_origin_index"] = previous_idx
                df.at[idx, "ob_confirmation_index"] = idx
                df.at[idx, "ob_event_index"] = idx
                df.at[idx, "ob_bos_context"] = bos_val

                self._apply_optional_context(df, idx, i)

                bearish_count += 1
                confirmed_count += 1

        self._apply_forward_lifecycle(df)

        logger.info(
            f"Order Block V5 Complete | "
            f"Bullish={bullish_count} | "
            f"Bearish={bearish_count} | "
            f"Confirmed={confirmed_count}"
        )
        return df

    def _detect_displacement(self, df: pd.DataFrame, position: int) -> bool:
        """Detect whether current candle demonstrates strong displacement."""
        if position <= 0:
            return False

        idx = df.index[position]
        high = float(df.at[idx, "high"])
        low = float(df.at[idx, "low"])
        open_price = float(df.at[idx, "open"])
        close = float(df.at[idx, "close"])

        candle_range = high - low
        if candle_range <= 0:
            return False

        body = abs(close - open_price)
        body_ratio = body / candle_range
        return body_ratio >= self.min_body_ratio

    def _calculate_strength(
        self,
        body_ratio: float,
        displacement: bool,
        bos: bool,
    ) -> float:
        """Calculate quality strength score (0 - 100)."""
        strength = 0.0
        strength += min(body_ratio * 50.0, 50.0)
        if displacement:
            strength += 30.0
        if bos:
            strength += 20.0
        return round(min(strength, 100.0), 2)

    def _apply_optional_context(
        self,
        df: pd.DataFrame,
        event_index,
        position: int,
    ) -> None:
        """Attach auxiliary SMC context available at the confirmation candle."""
        if "choch" in df.columns:
            choch = df.iat[position, df.columns.get_loc("choch")]
            if choch:
                df.at[event_index, "ob_choch_context"] = str(choch)

        if "choch_confirmed" in df.columns:
            confirmed = bool(df.iat[position, df.columns.get_loc("choch_confirmed")])
            if confirmed:
                df.at[event_index, "ob_confirmed"] = True

        if "sweep_confirmed" in df.columns:
            sweep = bool(df.iat[position, df.columns.get_loc("sweep_confirmed")])
            df.at[event_index, "ob_sweep_context"] = sweep

        bullish_fvg = False
        bearish_fvg = False
        if "bullish_fvg" in df.columns:
            bullish_fvg = bool(df.iat[position, df.columns.get_loc("bullish_fvg")])
        if "bearish_fvg" in df.columns:
            bearish_fvg = bool(df.iat[position, df.columns.get_loc("bearish_fvg")])

        if bullish_fvg or bearish_fvg:
            df.at[event_index, "ob_fvg_context"] = True

    def _apply_forward_lifecycle(self, df: pd.DataFrame) -> None:
        """Apply causal forward lifecycle tracking without mutating historical event rows."""
        events: list[dict[str, object]] = []
        for position, index in enumerate(df.index):
            is_bull = bool(df.at[index, "bullish_ob"])
            is_bear = bool(df.at[index, "bearish_ob"])
            if is_bull or is_bear:
                events.append({
                    "event_position": position,
                    "event_index": index,
                    "bullish": is_bull,
                    "high": float(df.at[index, "ob_high"]),
                    "low": float(df.at[index, "ob_low"]),
                    "size": float(df.at[index, "ob_size"]),
                    "mitigated": False,
                    "broken": False,
                    "mitigation": 0.0,
                    "age": 0,
                })

        for current_pos, current_idx in enumerate(df.index):
            curr_is_event = bool(df.at[current_idx, "bullish_ob"]) or bool(df.at[current_idx, "bearish_ob"])
            curr_high = float(df.at[current_idx, "high"])
            curr_low = float(df.at[current_idx, "low"])
            curr_close = float(df.at[current_idx, "close"])

            latest_active_ev = None
            for ev in events:
                if current_pos <= ev["event_position"]:
                    continue

                ev["age"] = current_pos - ev["event_position"]

                ob_high = float(ev["high"])
                ob_low = float(ev["low"])
                ob_size = max(float(ev["size"]), 1e-8)

                if not ev["mitigated"] and not ev["broken"]:
                    if ev["bullish"]:
                        if curr_low <= ob_high:
                            penetration = max(0.0, ob_high - curr_low)
                            mit_ratio = min(1.0, penetration / ob_size)
                            ev["mitigation"] = max(float(ev["mitigation"]), mit_ratio)
                            if ev["mitigation"] >= self.mitigation_threshold:
                                ev["mitigated"] = True

                        if curr_close < ob_low:
                            ev["broken"] = True
                    else:
                        if curr_high >= ob_low:
                            penetration = max(0.0, curr_high - ob_low)
                            mit_ratio = min(1.0, penetration / ob_size)
                            ev["mitigation"] = max(float(ev["mitigation"]), mit_ratio)
                            if ev["mitigation"] >= self.mitigation_threshold:
                                ev["mitigated"] = True

                        if curr_close > ob_high:
                            ev["broken"] = True

                latest_active_ev = ev

            if not curr_is_event and latest_active_ev is not None:
                df.at[current_idx, "ob_age"] = int(latest_active_ev["age"])
                df.at[current_idx, "ob_mitigation"] = float(latest_active_ev["mitigation"])
                df.at[current_idx, "ob_mitigated"] = bool(latest_active_ev["mitigated"])
                df.at[current_idx, "ob_broken"] = bool(latest_active_ev["broken"])

    def _get_active_states(self, df: pd.DataFrame) -> list[dict[str, object]]:
        """Compute causal forward lifecycle states for all order block events."""
        events: list[dict[str, object]] = []
        for position, index in enumerate(df.index):
            is_bull = bool(df.at[index, "bullish_ob"])
            is_bear = bool(df.at[index, "bearish_ob"])
            if is_bull or is_bear:
                events.append({
                    "event_position": position,
                    "event_index": index,
                    "bullish": is_bull,
                    "high": float(df.at[index, "ob_high"]),
                    "low": float(df.at[index, "ob_low"]),
                    "size": float(df.at[index, "ob_size"]),
                    "mitigated": False,
                    "broken": False,
                    "mitigation": 0.0,
                    "age": 0,
                })

        for current_pos, current_idx in enumerate(df.index):
            curr_high = float(df.at[current_idx, "high"])
            curr_low = float(df.at[current_idx, "low"])
            curr_close = float(df.at[current_idx, "close"])

            for ev in events:
                if current_pos <= ev["event_position"]:
                    continue

                ev["age"] = current_pos - ev["event_position"]

                if ev["mitigated"] or ev["broken"]:
                    continue

                ob_high = float(ev["high"])
                ob_low = float(ev["low"])
                ob_size = max(float(ev["size"]), 1e-8)

                if ev["bullish"]:
                    # Price penetrates down into bullish zone
                    if curr_low <= ob_high:
                        penetration = max(0.0, ob_high - curr_low)
                        mit_ratio = min(1.0, penetration / ob_size)
                        ev["mitigation"] = max(float(ev["mitigation"]), mit_ratio)
                        if ev["mitigation"] >= self.mitigation_threshold:
                            ev["mitigated"] = True

                    if curr_close < ob_low:
                        ev["broken"] = True
                else:
                    # Price penetrates up into bearish zone
                    if curr_high >= ob_low:
                        penetration = max(0.0, curr_high - ob_low)
                        mit_ratio = min(1.0, penetration / ob_size)
                        ev["mitigation"] = max(float(ev["mitigation"]), mit_ratio)
                        if ev["mitigation"] >= self.mitigation_threshold:
                            ev["mitigated"] = True

                    if curr_close > ob_high:
                        ev["broken"] = True

        return events

    def get_active_order_blocks(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return DataFrame subset of active (unmitigated & unbroken) order blocks."""
        if df.empty or "bullish_ob" not in df.columns:
            return df.iloc[0:0].copy()

        states = self._get_active_states(df)
        active_indices = [
            ev["event_index"]
            for ev in states
            if not ev["mitigated"] and not ev["broken"]
        ]
        if not active_indices:
            return df.iloc[0:0].copy()
        return df.loc[active_indices].copy()

    def filter_confirmed(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter DataFrame to rows where order block confirmation occurred."""
        if df.empty or "ob_confirmed" not in df.columns:
            return df.iloc[0:0].copy()
        return df[df["ob_confirmed"]].copy()

    # ==================================================
    # FUTURE V5 EXTENSION STUBS
    # ==================================================

    def order_block_retest(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError("order_block_retest is planned for Phase 6.")

    def order_block_quality(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError("order_block_quality is planned for Phase 6.")

    def multi_timeframe_order_block(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError("multi_timeframe_order_block is planned for Phase 6.")

    def institutional_order_block(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError("institutional_order_block is planned for Phase 6.")

    def volume_confirmation(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError("volume_confirmation is planned for Phase 6.")

    def ai_order_block_score(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError("ai_order_block_score is planned for Phase 6.")
