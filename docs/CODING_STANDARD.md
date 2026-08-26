# IBSMTS Coding Standards

**Standard**: PEP 8 + Institutional Type Safety  
**Version**: 5.0  

---

## 1. Code Style & Formatting

- **Python Version**: Python 3.10+ (Fully compatible with Python 3.13+).
- **Style Standard**: Strict PEP 8 compliance with 4-space indentation.
- **Line Length**: Max 100 characters per line for high readability.

---

## 2. Header & Docstring Convention

Every source file must begin with the standard IBSMTS header:

```python
"""
=========================================================
IBSMTS - [Module Title]
Version: 5.0
=========================================================
"""
```

Classes and functions must include descriptive Google / NumPy format docstrings explaining:
- Purpose
- Parameters (`Parameters` section with types and descriptions)
- Return value (`Returns` section)
- Notes / Causal invariants

---

## 3. Type Annotations

All public methods, signatures, and functions must be fully type annotated:

```python
def calculate_risk(
    account_balance: float,
    entry_price: float,
    stop_loss: float,
    risk_percentage: float = 1.0,
) -> dict[str, float]:
    ...
```

---

## 4. Naming Conventions

| Identifier | Convention | Example |
| :--- | :--- | :--- |
| **Classes** | PascalCase | `OrderBlockDetector`, `BinanceClient`, `SwingDetector` |
| **Functions & Methods** | snake_case | `detect()`, `get_klines()`, `calculate_strength()` |
| **Variables** | snake_case | `swing_high_price`, `bullish_count`, `active_obs` |
| **Constants** | UPPER_CASE | `SYMBOL`, `TIMEFRAME`, `MAX_RETRIES`, `OHLC_COLUMNS` |
| **Private Helpers** | leading underscore | `_create_columns()`, `_on_message()`, `_save_to_cache()` |

---

## 5. Testing & Quality Assurance

- **100% Determinism**: All test assertions must pass without network flakiness (using mocks or synthetic data).
- **Test Discovery**: `pytest` must discover all tests automatically via `pytest.ini`.
