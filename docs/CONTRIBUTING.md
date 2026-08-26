# IBSMTS Contribution Guidelines

Thank you for contributing to the Institutional Bitcoin Smart Money Trading System (IBSMTS).

---

## 1. Development Workflow

1. **Check the Roadmap**: Review `docs/Roadmap.md` before picking up a task.
2. **Adhere to Rules**: Review `docs/PROJECT_RULES.md` and `docs/CODING_STANDARD.md`.
3. **Write Tests First**: Every new feature or bug fix must include deterministic unit tests in `tests/`.
4. **Zero Lookahead Rule**: SMC detectors must only use causal information available at candle $i$.
5. **Run Full Test Suite**:
   ```powershell
   pytest
   ```
   Ensure all 236+ tests pass with zero warnings or errors.

---

## 2. Pull Request Checklist

- [ ] All functions have docstrings and type hints.
- [ ] No silent exceptions (`try...except` must log with `logger.exception()`).
- [ ] No direct Binance calls inside `smc/` or `engine/`.
- [ ] 100% test pass rate on `pytest`.
- [ ] `docs/ChangeLog.md` updated with feature notes.
