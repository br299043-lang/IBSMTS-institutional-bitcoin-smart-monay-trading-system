"""Persist per-environment order candle IDs for duplicate protection."""

from __future__ import annotations

import json
import os
from pathlib import Path

STATE_FILE = Path(__file__).resolve().parents[1] / "data" / "live_state.json"


def _state_path(mode: str, path: Path) -> Path:
    if mode not in {"demo", "live"}:
        raise ValueError("state mode must be demo or live")
    return path.with_name(f"{path.stem}_{mode}{path.suffix}")


def was_processed(candle_id: str, path: Path = STATE_FILE, mode: str = "live") -> bool:
    state_path = _state_path(mode, path)
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        return data.get("last_processed_candle_id") == str(candle_id)
    except FileNotFoundError:
        return False
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError("Live deduplication state is unreadable; refusing to place another order") from error


def mark_processed(candle_id: str, path: Path = STATE_FILE, mode: str = "live") -> None:
    state_path = _state_path(mode, path)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = state_path.with_suffix(state_path.suffix + ".tmp")
    temporary.write_text(
        json.dumps({"last_processed_candle_id": str(candle_id)}, indent=2),
        encoding="utf-8",
    )
    os.replace(temporary, state_path)
