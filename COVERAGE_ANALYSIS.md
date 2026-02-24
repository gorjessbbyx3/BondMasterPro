# BondMasterPro Test Coverage Analysis

**Date**: 2026-02-24
**Overall Coverage**: 44% (291/657 statements)
**Tests**: 32 passing

---

## Current Coverage Summary

| Module | Stmts | Covered | Coverage |
|--------|-------|---------|----------|
| `bondmasterpro/models/bond.py` | 71 | 65 | **92%** |
| `bondmasterpro/models/portfolio.py` | 95 | 61 | **64%** |
| `bondmasterpro/models/trade.py` | 60 | 34 | **57%** |
| `bondmasterpro/services/pricing.py` | 83 | 48 | **58%** |
| `bondmasterpro/services/risk.py` | 117 | 54 | **46%** |
| `bondmasterpro/services/trading.py` | 95 | 20 | **21%** |
| `bondmasterpro/utils/date_utils.py` | 86 | 0 | **0%** |
| `bondmasterpro/utils/validators.py` | 38 | 0 | **0%** |

---

## Critical Gaps and Recommendations

### 1. CRITICAL: `utils/` package has 0% coverage (124 statements)

**Files affected**: `date_utils.py`, `validators.py`

These utility modules are foundational — they are depended on by both models and services. Yet they have **zero tests**.

**What to add**:

- **`test_date_utils.py`**: Test `is_business_day()` for weekends, holidays, and normal business days. Test `next_business_day()` across weekend and holiday boundaries. Test `business_days_between()` for same-day, weekend-spanning, and multi-week ranges. Test `day_count_fraction()` for all four conventions (`30/360`, `ACT/360`, `ACT/365`, `ACT/ACT`). Test `generate_coupon_dates()` for various frequencies (annual, semi-annual, quarterly, monthly) and edge cases like month-end dates. Test `_federal_holidays()` for correctness (e.g., MLK Day lands on the right Monday).

- **`test_validators.py`**: Test `validate_isin()` with valid ISINs, invalid lengths, bad check digits, non-alphanumeric characters, and lowercase input. Test `validate_coupon_rate()` boundary cases (0, 1.0, negative, > 1). Test `validate_price()` with zero, negative, and out-of-bound values. Test `validate_quantity()` with zero, negative, and float inputs. Test `validate_currency_code()` and `sanitize_trade_notes()`.

**Why this matters**: Bugs in date calculations or ISIN validation silently corrupt pricing, accrued interest, and settlement computations across the entire system.

---

### 2. CRITICAL: `services/trading.py` has only 21% coverage (20/95 statements)

The `TradingService` is the core transactional component, yet almost none of its logic is tested.

**Untested functionality**:
- `create_trade()` — trade creation and ID generation
- `execute_trade()` — buy execution, sell execution, fund validation, position updates
- `settle_trade()` — settlement state transitions
- `cancel_trade()` — cancellation and effect reversal
- `get_trade_history()` — filtering by ISIN, type, and status
- `calculate_pnl()` — realized/unrealized P&L computation
- `_validate_trade()` — pre-execution validation
- `_calculate_settlement_date()` — T+N settlement with weekend skipping
- `InsufficientFundsError` and `InsufficientPositionError` exception paths

**What to add**:
- Full buy/sell execution flow tests against a portfolio
- Insufficient funds and insufficient position error cases
- Trade state machine tests (pending → executed → settled, pending → cancelled)
- Cancellation reversal correctness (portfolio restored after cancel)
- P&L calculation with multiple buys and sells
- Settlement date calculation across weekends
- Trade history filtering combinations
- Edge case: executing a trade for a matured bond

**Why this matters**: The trading service directly modifies portfolio positions and cash balances. Bugs here mean incorrect holdings, wrong P&L reporting, or corrupted portfolio state.

---

### 3. HIGH: `services/risk.py` has only 46% coverage (54/117 statements)

**Untested functionality**:
- `macaulay_duration()` with zero yield (the `rate == 0` branch at line 27-30)
- `price_change_estimate()` — duration+convexity approximation
- `value_at_risk()` — parametric VaR calculation, including confidence level validation and the `_erfinv()` helper
- `credit_risk_exposure()` — portfolio-level credit breakdown
- `spread_duration()` — credit spread sensitivity
- `key_rate_durations()` — multi-tenor key rate sensitivities
- `scenario_analysis()` — yield shift scenario runner

**What to add**:
- VaR tests with known portfolio compositions and expected ranges
- VaR with invalid confidence levels (should raise `ValueError`)
- Credit risk exposure distribution tests
- Scenario analysis with parallel yield curve shifts (e.g., ±100bp, ±200bp)
- Price change estimate accuracy verification against actual repricing
- Key rate duration tests with default and custom tenors
- Zero-yield edge case for Macaulay duration

**Why this matters**: Risk metrics are used for portfolio management decisions. Incorrect VaR, duration, or scenario analysis can lead to mispriced risk and poor hedging strategies.

---

### 4. HIGH: `services/pricing.py` has only 58% coverage (48/83 statements)

**Untested functionality**:
- `yield_to_maturity()` Newton-Raphson convergence path (lines 111-131) — the iterative solver is partially tested but the convergence loop internals, the derivative calculation, and the non-convergence `ValueError` path are not fully covered
- `accrued_interest()` — no tests at all (lines 141-152)
- `dirty_price()` — no tests at all (lines 157-158)
- `discount_margin()` — no tests at all (lines 172-190)

**What to add**:
- `accrued_interest()` tests: verify accrued interest at various points in a coupon period (start, middle, end), different frequencies
- `dirty_price()` tests: verify clean + accrued = dirty price
- `discount_margin()` tests for floating-rate bond scenarios
- YTM non-convergence case (craft a scenario where Newton-Raphson fails)
- YTM for deep discount and deep premium bonds
- YTM for zero-coupon bonds

**Why this matters**: Accrued interest and dirty price are essential for trade settlement. Incorrect accrued interest means traders pay the wrong amount. The discount margin calculation is critical for floating-rate note valuation.

---

### 5. MEDIUM: `models/trade.py` has 57% coverage (34/60 statements)

**Untested functionality**:
- `total_cost` property for both BUY and SELL cases
- `net_amount` property
- `execute()`, `settle()`, `cancel()` state transition methods
- Validation: settlement date before trade date, negative commission
- State machine error paths (e.g., executing a non-pending trade, settling a non-executed trade, cancelling a settled trade)

**What to add**:
- Create trades and verify `total_cost` with and without commission for both buy and sell
- Test `net_amount` sign conventions (buy = negative, sell = positive)
- Full state machine test: pending → executed → settled
- Invalid transitions: execute already-executed, settle pending, cancel settled
- Post-init validation edge cases

---

### 6. MEDIUM: `models/portfolio.py` has 64% coverage (61/95 statements)

**Untested functionality**:
- `add_position()` with invalid inputs (zero/negative quantity, zero/negative cost)
- `allocation_by_type()` — asset allocation breakdown
- `allocation_by_rating()` — credit quality breakdown
- `get_maturity_schedule()` — sorted upcoming maturities
- `concentration_risk()` — position limit warnings
- Empty portfolio edge cases for all computed properties

**What to add**:
- `allocation_by_type()` with multiple bond types, verify percentages sum to 1.0
- `allocation_by_rating()` with mixed ratings including unrated bonds
- `get_maturity_schedule()` ordering and exclusion of matured bonds
- `concentration_risk()` with positions exceeding and within limits
- Empty portfolio: `current_yield`, `allocation_by_type()`, `concentration_risk()` all return safe defaults
- `add_position()` validation: negative quantity and negative cost raise `ValueError`

---

### 7. LOW: `models/bond.py` has 92% coverage (65/71 statements)

The bond model is well-tested but has a few gaps:

**Untested**:
- Invalid frequency validation (line 55)
- Callable bond validation (lines 57, 59) — callable bond without call date or call price
- `is_investment_grade()` for non-investment-grade ratings (line 90)
- `is_investment_grade()` for `None` credit rating (line 82)

**What to add**:
- Create a callable bond missing `call_date` → expect `ValueError`
- Create a callable bond missing `call_price` → expect `ValueError`
- Invalid frequency (e.g., 3) → expect `ValueError`
- Bond with `CreditRating.B` → `is_investment_grade()` returns `False`
- Bond with no rating → `is_investment_grade()` returns `False`

---

## Recommended Priority Order

| Priority | Module | Current | Target | Estimated New Tests |
|----------|--------|---------|--------|---------------------|
| **P0** | `utils/validators.py` | 0% | 95%+ | ~15 |
| **P0** | `utils/date_utils.py` | 0% | 90%+ | ~20 |
| **P0** | `services/trading.py` | 21% | 85%+ | ~25 |
| **P1** | `services/risk.py` | 46% | 80%+ | ~15 |
| **P1** | `services/pricing.py` | 58% | 90%+ | ~12 |
| **P2** | `models/trade.py` | 57% | 90%+ | ~10 |
| **P2** | `models/portfolio.py` | 64% | 90%+ | ~12 |
| **P3** | `models/bond.py` | 92% | 98%+ | ~5 |

---

## Structural Recommendations

1. **Add integration tests**: The current tests are all unit-level. There are no tests that exercise the full workflow: create bond → add to portfolio → execute trade → verify P&L. An `tests/test_integration.py` suite should cover end-to-end scenarios.

2. **Add edge case / boundary tests**: Financial calculations are sensitive to edge cases — zero-coupon bonds, bonds at par, bonds near maturity (1 period remaining), very high yields, and negative yield scenarios (relevant for some government bonds). These should be systematically tested.

3. **Add property-based tests**: Consider using `hypothesis` to generate random bond parameters and verify invariants like:
   - `price_bond(bond, ytm)` is always positive
   - `macaulay_duration < years_to_maturity` for coupon-bearing bonds
   - `modified_duration < macaulay_duration`
   - `dirty_price = clean_price + accrued_interest`

4. **Add regression tests**: As bugs are found and fixed, add specific regression tests to prevent recurrence.

5. **Enforce minimum coverage in CI**: Set `fail_under = 80` in `pyproject.toml` once coverage reaches that threshold, to prevent regressions.
