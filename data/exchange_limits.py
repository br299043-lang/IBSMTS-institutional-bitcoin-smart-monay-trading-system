"""Read Binance USD-M futures quantity and leverage-bracket limits."""

from __future__ import annotations

from typing import Any


def get_futures_symbol_limits(client: Any, symbol: str) -> dict[str, Any] | None:
    """Fetch symbol filters and leverage brackets; return None on lookup failure."""
    try:
        info = client.futures_exchange_info()
        symbol_info = next(
            item for item in info.get("symbols", [])
            if item.get("symbol") == symbol
        )
        filters = {item.get("filterType"): item for item in symbol_info.get("filters", [])}
        lot = filters.get("MARKET_LOT_SIZE") or filters.get("LOT_SIZE") or {}
        notional = filters.get("NOTIONAL") or filters.get("MIN_NOTIONAL") or {}
        bracket_response = client.futures_leverage_bracket(symbol=symbol)
        bracket_items = bracket_response[0].get("brackets", []) if bracket_response else []
        return {
            "step_size": float(lot.get("stepSize", 0) or 0),
            "min_qty": float(lot.get("minQty", 0) or 0),
            "max_qty": float(lot.get("maxQty", 0) or 0),
            "min_notional": float(notional.get("minNotional", notional.get("notional", 0)) or 0),
            "max_notional": float(notional.get("maxNotional", 0) or 0),
            "leverage_brackets": [
                {
                    "notional_cap": float(item.get("notionalCap", 0)),
                    "initial_leverage": float(item.get("initialLeverage", 0)),
                }
                for item in bracket_items
            ],
        }
    except Exception:
        return None
