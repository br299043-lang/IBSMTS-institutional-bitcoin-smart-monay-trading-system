# IBSMTS Module Breakdown

**Project**: Institutional Bitcoin Smart Money Trading System  
**Architecture Version**: 5.0  

---

## 1. Config Layer (`config/`)
- `config.py` / `settings.py`: Centralized environment configurations, API keys, leverage, default symbols (`BTCUSDT`), timeframes (`15m`), testnet flags.

---

## 2. Data Layer (`data/`)
- `binance_client.py`: Thread-safe Binance REST API connectivity, ping, account info, ticker pricing.
- `market_data.py`: Multi-timeframe OHLCV klines fetcher with type conversion, schema compliance, and datetime indexing.
- `websocket.py`: High-frequency real-time WebSocket listener with auto-reconnect, kline buffering, and callbacks.
- `historical_data.py`: Batch downloader for extended date ranges with automated CSV and Parquet caching.

---

## 3. Smart Money Concepts Layer (`smc/`)
- `schema.py`: OHLC schema contract validator enforcing finite bounds, numeric integrity, and sorted chronology.
- `swing.py`: `SwingDetector` identifying fractal swing highs and swing lows with lookback verification.
- `market_structure.py`: `MarketStructure` tracking higher highs (HH), higher lows (HL), lower highs (LH), lower lows (LL), and trend state.
- `bos.py`: `BreakOfStructure` identifying structural breaks with volume and displacement confirmation.
- `choch.py`: `ChangeOfCharacter` detecting structural trend shifts.
- `order_block.py`: `OrderBlockDetector` identifying institutional supply/demand order blocks and forward lifecycle tracking.
- `breaker_block.py`: `BreakerBlockDetector` identifying failed order blocks that flip polarity.
- `fair_value_gap.py`: `FairValueGapDetector` identifying 3-candle imbalance gaps.
- `imbalance.py`: `ImbalanceDetector` tracking volume imbalances across candle sequences.
- `liquidity.py`: `LiquidityDetector` mapping Buy-Side (BSL) and Sell-Side (SSL) pools.
- `liquidity_sweep.py`: `LiquiditySweepDetector` identifying stop hunts and wick rejections.
- `equal_levels.py`: `EqualLevelsDetector` identifying Equal Highs (EQH) and Equal Lows (EQL).
- `premium_discount.py`: `PremiumDiscountDetector` calculating 50% equilibrium dealing ranges.
- `mitigation.py`: `MitigationDetector` tracking zone penetration and mitigation.

---

## 4. Price Action Layer (`price_action/`)
- `candlestick/`: Pin Bar, Doji, Hammer, Hanging Man, Marubozu, Shooting Star, Spinning Top detectors.
- `chart_patterns/`: Double Top, Double Bottom, Head & Shoulders, Inverse Head & Shoulders, Triangle, Wedge, Flag, Pennant detectors.
- `utils/pattren_scanner.py`: Central registry and multi-pattern scanner.

---

## 5. Engine Layer (`engine/`) *(Phase 2 Pipeline)*
- `confluence.py`: SMC + Price Action confluence weighting engine.
- `signal_generator.py`: Generates institutional trade setups with strict scoring thresholds.
- `risk_manager.py`: Position sizing, maximum drawdown protection, R:R calculation.
- `confirmation_engine.py`: Multi-timeframe validation before trade commitment.
- `entry_engine.py`: Limit / market entry logic.
- `exit_engine.py`: Take-profit and stop-loss logic.

---

## 6. Trading Layer (`trading/`) *(Phase 3 Pipeline)*
- `binance_executor.py`: Order dispatch to Binance Spot & Futures.
- `order_manager.py`: Order lifecycle tracking, fills, modifications, cancellations.
- `wallet_manager.py`: Balance tracking, margin checks, collateral allocation.

---

## 7. Reports Layer (`reports/`) *(Phase 4 Pipeline)*
- `trade_report.py`: Trade logs and execution summaries.
- `statistics.py`: Win rate, profit factor, Sharpe ratio, max drawdown analytics.
