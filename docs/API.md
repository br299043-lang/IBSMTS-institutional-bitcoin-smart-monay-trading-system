# IBSMTS API Reference Manual

**Version**: 5.0  

---

## 1. Data Layer API

### `MarketData` (`data.market_data.MarketData`)
```python
class MarketData:
    def __init__(self, client: Optional[BinanceClient] = None) -> None: ...
    
    def get_klines(
        self,
        symbol: str = "BTCUSDT",
        interval: str = "15m",
        limit: int = 500,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        set_datetime_index: bool = False,
    ) -> pd.DataFrame: ...

    def get_latest_price(self, symbol: str = "BTCUSDT") -> Optional[float]: ...
```

### `WebSocketClient` (`data.websocket.WebSocketClient`)
```python
class WebSocketClient:
    def __init__(
        self,
        symbol: str = "BTCUSDT",
        interval: str = "15m",
        use_testnet: bool = False,
        auto_reconnect: bool = True,
        reconnect_delay: float = 5.0,
    ) -> None: ...

    def start(self) -> None: ...
    def stop(self) -> None: ...
    def add_kline_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None: ...
    def get_latest_kline(self) -> Dict[str, Any]: ...
```

### `HistoricalData` (`data.historical_data.HistoricalData`)
```python
class HistoricalData:
    def __init__(self, cache_dir: Optional[Union[str, Path]] = None, market_data: Optional[MarketData] = None) -> None: ...
    
    def download_range(
        self,
        symbol: str = "BTCUSDT",
        interval: str = "15m",
        start_date: Union[str, datetime, int] = "2024-01-01",
        end_date: Optional[Union[str, datetime, int]] = None,
        batch_limit: int = 1000,
        use_cache: bool = True,
        save_format: str = "csv",
    ) -> pd.DataFrame: ...
```

---

## 2. SMC Layer API

All SMC detectors inherit the unified causal detection signature:
```python
def detect(self, df: pd.DataFrame) -> pd.DataFrame: ...
```

- **`SwingDetector(lookback: int = 2)`**
  Output columns: `swing_high`, `swing_low`, `swing_high_price`, `swing_low_price`
- **`MarketStructure()`**
  Output columns: `structure`, `trend`, `structure_label`, `swing_high_origin_index`
- **`BreakOfStructure(min_break_percent: float = 0.0, close_confirmation: bool = True)`**
  Output columns: `bos`, `bos_direction`, `bos_price`, `bos_level`, `bos_confirmed`
- **`ChangeOfCharacter(require_close_confirmation: bool = True)`**
  Output columns: `choch`, `choch_direction`, `choch_price`, `choch_level`
- **`OrderBlockDetector(min_body_ratio: float = 0.50, min_strength: float = 0.0)`**
  Output columns: `bullish_ob`, `bearish_ob`, `ob_type`, `ob_high`, `ob_low`, `ob_fresh`, `ob_age`, `ob_mitigated`, `ob_broken`
- **`FairValueGapDetector(minimum_gap_percent: float = 0.0)`**
  Output columns: `bullish_fvg`, `bearish_fvg`, `fvg_high`, `fvg_low`, `fvg_active`
- **`LiquidityDetector(sweep_buffer: float = 0.0005)`**
  Output columns: `buy_side_liquidity`, `sell_side_liquidity`, `liquidity_price`
- **`LiquiditySweepDetector(tolerance: float = 0.001)`**
  Output columns: `liquidity_sweep`, `buy_side_sweep`, `sell_side_sweep`, `sweep_price`
- **`EqualLevelsDetector(tolerance: float = 0.001)`**
  Output columns: `equal_high`, `equal_low`, `equal_high_price`, `equal_low_price`
- **`PremiumDiscountDetector(lookback: int = 50)`**
  Output columns: `range_high`, `range_low`, `equilibrium`, `premium_zone`, `discount_zone`

---

## 3. Price Action Layer API

All Price Action pattern detectors share the signature:
```python
def detect(self, candles: Sequence[Mapping[str, Any]]) -> dict[str, Any]: ...
```
Return Schema:
```json
{
  "detected": true,
  "pattern": "Bullish Pin Bar",
  "direction": "BULLISH",
  "strength": 82.5,
  "candle_index": -1
}
```
