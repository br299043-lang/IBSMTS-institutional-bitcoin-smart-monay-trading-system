# IBSMTS Development & System Rules

**Project**: Institutional Bitcoin Smart Money Trading System  
**Standard**: Institutional Grade Software Engineering  
**Version**: 5.0  

---

## 1. Core Engineering Principles

1. **Architecture Before Implementation**: No code is written without prior architectural specification and approval.
2. **Single Responsibility Principle (SRP)**: Each file, class, and method has exactly one well-defined responsibility.
3. **Module Isolation**: No module accesses internals of unrelated layers (e.g. Risk Manager never writes entry logic; SMC never executes orders).
4. **Zero Lookahead Bias**: Every analytical computation is strictly causal and reproducible in real-time streaming.

---

## 2. Layer-Specific Constraints

### SMC Layer (`smc/`)
- **Analysis Only**: Emits structural facts (BOS, CHoCH, OBs, Sweeps, FVGs).
- **Zero Signal Generation**: SMC modules must never output `BUY`, `SELL`, or position instructions.

### Engine Layer (`engine/`)
- **Decision Brain**: Combines SMC and Price Action confluences, evaluates risk, and determines entry/exit parameters.
- **No Direct Exchange Calls**: Engine passes validated decisions to the `trading/` layer; it never calls `binance` APIs directly.

### Trading Layer (`trading/`)
- **Exchange Interaction**: Manages order dispatch, order cancellations, fills, and wallet balances.
- **No Chart Analysis**: Trading layer operates purely on instructions passed from the Engine.

### Data Layer (`data/`)
- **Data Ingestion**: Provides clean, typed, finite OHLCV DataFrames via REST and WebSockets.
- **No Strategy Logic**: Pure ingestion, validation, and storage.

---

## 3. Error Handling & Reliability Rules

1. **No Silent Failures**: Every public function must catch exceptions, log the stack trace with `logger.exception()`, and return safe fallback values (e.g. empty DataFrame, `None`, or default struct).
2. **Standardized Logging**: All modules must instantiate a named logger via `get_logger("MODULE_NAME")` and emit `INFO`, `WARNING`, `ERROR`, or `CRITICAL` entries.
3. **Immutability of Historical Events**: Detection algorithms must not alter event data generated on past timestamps.
