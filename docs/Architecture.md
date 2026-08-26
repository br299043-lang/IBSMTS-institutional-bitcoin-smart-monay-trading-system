# IBSMTS - Institutional System Architecture

**Project**: Institutional Bitcoin Smart Money Trading System  
**Architecture Version**: 5.0 (Institutional Production Grade)  
**Target Asset**: Bitcoin (`BTCUSDT`) & Multi-Asset Extension  

---

## 1. Executive Summary

IBSMTS is an institutional-grade, modular, causal algorithmic trading framework engineered for Bitcoin and crypto derivatives. The system architecture enforces a strict separation of concerns across Data Ingestion, Smart Money Analysis, Price Action Geometry, Confluence & Signal Generation, Risk Management, Execution, and Performance Analytics.

---

## 2. Layered Architecture

```mermaid
graph TD
    A[Exchange Layer / Binance API] --> B[Data Layer]
    B --> C[SMC Analysis Layer]
    B --> D[Price Action Layer]
    C --> E[Engine Layer: Confluence & Brain]
    D --> E
    E --> F[Trading & Execution Layer]
    F --> A
    E --> G[Reports & Analytics Layer]
```

### Layer Responsibilities

| Layer | Directory | Purpose | Strict Isolation Rule |
| :--- | :--- | :--- | :--- |
| **Config** | `config/` | Centralized system parameters & constants | No business logic |
| **Utils** | `utils/` | Shared logging, time, math, validators | No trading or stateful logic |
| **Data** | `data/` | REST polling, WebSockets, historical datasets | Pure market data — no signals |
| **SMC** | `smc/` | Pure Smart Money Concepts detection | Analysis ONLY — never emits BUY/SELL |
| **Price Action**| `price_action/`| Candlesticks & chart pattern geometry | Pattern detection ONLY — no trade orders |
| **Engine** | `engine/` | Confluence, Signals, Risk, Confirmation | Brain ONLY — does not call Binance directly |
| **Trading** | `trading/` | Binance execution, order lifecycle, balances| Execution ONLY — does not analyze charts |
| **Reports** | `reports/` | Trade analytics, win-rate, drawdown | Post-trade analysis & audit |
| **Tests** | `tests/` | Unit, integration, and causality tests | 100% independent verification |

---

## 3. Data Flow Pipeline

```
Binance Exchange (REST / WebSockets)
        ¦
        ?
   Data Layer (MarketData / WebSocketClient / HistoricalData)
        ¦
        +-----------------------------+
        ?                             ?
SMC Analysis Layer            Price Action Layer
(Swings, BOS, CHoCH, OB,     (7 Candlestick Patterns,
 FVG, Liquidity, Sweeps)      8 Chart Patterns)
        ¦                             ¦
        +-----------------------------+
                       ?
            Engine Layer (Confluence)
                       ¦
                       ?
             Signal Generator Engine
                       ¦
                       ?
             Institutional Risk Engine
                       ¦
                       ?
            Execution & Order Engine
                       ¦
                       ?
                Binance Orders
                       ¦
                       ?
             Performance & Reports
```

---

## 4. Causal & Anti-Lookahead Invariants (V5 Standard)

1. **Confirmation Candle Emission**: Every event (BOS, CHoCH, Order Block, FVG, Liquidity Sweep) is written strictly on the confirmation candle $i$, never backfilled onto historical candle rows.
2. **Historical Immutability**: Prior candle metadata remains immutable across rolling updates.
3. **Forward Lifecycle**: Mitigation, age, and zone invalidation progress strictly forward from confirmation time.
4. **Index Determinism**: Schema validation ensures monotonic time sequence for numeric and Datetime indices.
