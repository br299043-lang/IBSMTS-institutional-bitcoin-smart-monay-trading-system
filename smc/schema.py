"""
=========================================================
IBSMTS - SMC DataFrame Schema Contract
Version: 5.0
=========================================================
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd


OHLC_COLUMNS = ("open", "high", "low", "close")


@dataclass(frozen=True)
class DataFrameValidationResult:
    """Result of a non-mutating SMC DataFrame validation."""

    valid: bool
    errors: tuple[str, ...] = ()


def validate_ohlc_dataframe(
    df: pd.DataFrame,
    required_columns: Iterable[str] = OHLC_COLUMNS,
) -> DataFrameValidationResult:
    """
    Validate the shared SMC market-data contract without changing ``df``.

    The index must be unique and increasing so positional candle processing has
    deterministic chronological meaning.  Whenever all OHLC columns are
    available, the function also verifies finite numeric values and candle
    bounds (``low <= open/close <= high``).
    """

    if not isinstance(df, pd.DataFrame):
        return DataFrameValidationResult(
            valid=False,
            errors=("Input must be a pandas DataFrame.",),
        )

    required = tuple(required_columns)
    missing = tuple(column for column in required if column not in df.columns)
    if missing:
        return DataFrameValidationResult(
            valid=False,
            errors=(f"Missing required columns: {', '.join(missing)}.",),
        )

    if not df.index.is_unique:
        return DataFrameValidationResult(
            valid=False,
            errors=("DataFrame index must be unique.",),
        )

    if pd.api.types.is_numeric_dtype(df.index.dtype) or pd.api.types.is_datetime64_any_dtype(df.index.dtype):
        if not df.index.is_monotonic_increasing:
            return DataFrameValidationResult(
                valid=False,
                errors=("DataFrame index must be sorted in increasing order.",),
            )

    numeric_columns = tuple(
        column for column in required if column in df.columns
    )
    if all(column in df.columns for column in OHLC_COLUMNS):
        numeric_columns = tuple(
            dict.fromkeys((*numeric_columns, *OHLC_COLUMNS))
        )

    numeric = df.loc[:, numeric_columns].apply(
        pd.to_numeric,
        errors="coerce",
    )
    values = numeric.to_numpy(dtype=float)
    if not np.isfinite(values).all():
        return DataFrameValidationResult(
            valid=False,
            errors=("Required price columns must contain finite numeric values.",),
        )

    if all(column in numeric.columns for column in OHLC_COLUMNS):
        high = numeric["high"]
        low = numeric["low"]
        open_price = numeric["open"]
        close = numeric["close"]

        invalid_bounds = (
            (high < low)
            | (high < open_price)
            | (high < close)
            | (low > open_price)
            | (low > close)
        )

        if invalid_bounds.any():
            return DataFrameValidationResult(
                valid=False,
                errors=(
                    "Invalid OHLC bounds: expected low <= open/close <= high.",
                ),
            )

    return DataFrameValidationResult(valid=True)
