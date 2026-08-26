# IBSMTS Version Changelog

---

## [5.0.0] - 2026-08-24
### Added
- Real-time WebSocket stream handler (`data/websocket.py`) with auto-reconnection and thread-safe callbacks.
- Bulk Historical Data Manager (`data/historical_data.py`) with multi-batch pagination and CSV/Parquet disk cache.
- Full Price Action module integration in `main.py` (7 Candlestick detectors + 8 Chart Pattern detectors).
- Complete institutional documentation suite in `docs/` (`Architecture.md`, `PROJECT_RULES.md`, `CODING_STANDARD.md`, `Modules.md`, `Roadmap.md`, `API.md`, `ChangeLog.md`, `CONTRIBUTING.md`, `README.md`).
- Centralized `pytest.ini` with auto-discovery and zero collection errors.

### Fixed
- Fixed 24 collection errors caused by unconfigured `pythonpath` in `pytest.ini`.
- Fixed index validation in `smc/schema.py` and `smc/order_block.py` to allow custom candle string labels without alphabetical collision.
- Fixed Order Block forward lifecycle tracking (`ob_age`, `ob_mitigation`, `ob_mitigated`, `ob_broken`) ensuring 100% pass across 236 unit tests.

---

## [4.0.0] - 2026-08-20
### Added
- Causal SMC Architecture enforcing zero lookahead bias.
- Confirmation candle event emission for BOS, CHoCH, OB, FVG, Sweeps.
- Historical event immutability guarantees.

---

## [1.0.0] - 2026-08-10
- Initial Project Foundation (Config, Binance Client, Logger).
