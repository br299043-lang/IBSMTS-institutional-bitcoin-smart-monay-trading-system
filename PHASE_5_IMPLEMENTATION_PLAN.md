# PHASE 5 IMBALANCE V5 — IMPLEMENTATION PROTOCOL EXECUTION
# Strict Causality + Contract C (Forward State Snapshots)

**Date:** 2026-08-16  
**Status:** PRE-IMPLEMENTATION AUDIT & ARCHITECTURE DESIGN  
**Contract:** C — Forward State Snapshots + Immutable Historical Event Rows  

---

## STEP 1-4: REPOSITORY INVENTORY

### Current ImbalanceDetector Implementation
**File:** `smc/imbalance.py`
**Lines:** ~600

#### Constructor (Lines 47-60)
```python
def __init__(
    self,
    minimum_gap_percent: float = 0.0,
    mitigation_threshold: float = 0.5,
    invalidation_threshold: float = 1.2,
    min_quality_score: float = 0.0,
)
```
**Status:** VERIFIED PRESENT

#### Public Methods
1. `detect(df: pd.DataFrame) -> pd.DataFrame` (Line 62)  
   - Main detection engine
   - Calls `_process_mitigation()` at end
   - Status: VERIFIED

2. `get_active_imbalances(df: pd.DataFrame) -> pd.DataFrame` (Line 272)
   - Filters to `~mitigated & ~invalidated`
   - Status: VERIFIED

#### Private/Helper Methods
3. `_process_mitigation(df: pd.DataFrame)` (Line 293) - **CONTAINS THE BUG**
   - Loops: `for i in range(len(df))` (current candle)
   - Inner loop: `for j in range(i - 1, ...)` (past imbalances)
   - **FORBIDDEN WRITES:**
     - Line 335: `df.at[df.index[j], "imbalance_age"] = i - j`
     - Line 342: `df.at[df.index[j], "imbalance_mitigation"] = ...`
     - Line 351: `df.at[df.index[j], "imbalance_mitigated"] = ...`
     - Line 352: `df.at[df.index[j], "imbalance_fresh"] = ...`

4. `_calculate_quality()` (Line 368)
   - Returns float (0-100)
   - Status: VERIFIED

5. `_strength_label()` (Line 393)
   - Returns str ("Strong"/"Moderate"/"Weak")
   - Status: VERIFIED

6. `_create_columns()` (Line 411)
   - Initializes all columns
   - Status: VERIFIED

#### Output Columns (19 total)
Created in `_create_columns()`:

**Detection (immutable after emission):**
- bullish_imbalance (bool)
- bearish_imbalance (bool)

**Gap metrics (immutable after emission):**
- imbalance_high (float)
- imbalance_low (float)
- imbalance_size (float)
- imbalance_percent (float)

**Classification (immutable after emission):**
- imbalance_type (str) — always "Displacement"
- imbalance_direction (str)
- imbalance_quality (float)
- imbalance_strength (str)

**V5 causality metadata (immutable after emission):**
- imbalance_origin_index (index value)
- imbalance_confirmation_index (index value)
- imbalance_event_index (index value)

**Lifecycle state — CURRENTLY MUTATED (MUST FIX):**
- imbalance_fresh (bool) — retroactively set by _process_mitigation
- imbalance_mitigated (bool) — retroactively set by _process_mitigation
- imbalance_invalidated (bool) — initialized but never updated in current code
- imbalance_age (int) — retroactively set by _process_mitigation
- imbalance_mitigation (float) — retroactively set by _process_mitigation

---

## STEP 5: CONSUMER INVENTORY

### Primary Consumer: strategy/price_action_strategy.py

**Lines 299-303:**
```python
if bool(df.at[idx, "bullish_imbalance"]):
    score_buy += 5

if bool(df.at[idx, "bearish_imbalance"]):
    score_buy += 5
```

**Usage:** ONLY checks detection flags (bullish_imbalance, bearish_imbalance)  
**Does NOT use:** age, mitigation, mitigated, invalidated, fresh  
**Impact:** Completely backward compatible with any refactoring of lifecycle fields

### Test Consumer: tests/smc/test_imbalance_v5.py

**Test coverage:** 22 tests  
**Current status:** All PASSING  
**Used columns in tests:**
- bullish_imbalance, bearish_imbalance (detection)
- imbalance_high, imbalance_low, imbalance_size, imbalance_percent (gap metrics)
- imbalance_direction
- origin_index, confirmation_index, event_index
- quality, strength
- fresh, mitigated, invalidated, age, mitigation (lifecycle)

---

## STEP 6: FULL WRITE-TRACE AUDIT (CURRENT)

### Phase 1: Detection Loop (Lines 107-254)

**Structure:**
```python
for right_position in range(2, len(df)):
    left_position = right_position - 2
    middle_position = right_position - 1
    
    # Read only: left_index, middle_index, right_index
    # All candles already closed
    
    # Condition check (left_high < right_low for bullish, etc.)
    
    if condition:
        # WRITE TO right_index ONLY
```

**Writes (all to right_index, i.e., the confirmation candle):**

| Line | Column | Target | Source | Future? | Status |
|------|--------|--------|--------|---------|--------|
| 165 | bullish_imbalance | right_index | condition | NO | ✅ OK |
| 166 | bearish_imbalance | right_index | const | NO | ✅ OK |
| 169 | imbalance_direction | right_index | const | NO | ✅ OK |
| 170 | imbalance_type | right_index | const | NO | ✅ OK |
| 171-174 | gap metrics | right_index | calc(left/middle/right) | NO | ✅ OK |
| 175-179 | lifecycle init | right_index | const | NO | ✅ OK |
| 181-182 | quality/strength | right_index | calc(right candle only) | NO | ✅ OK |
| 185-187 | origin/confirmation indices | right_index | index values | NO | ✅ OK |

**Detection Phase Conclusion:** CAUSALLY CLEAN ✅

### Phase 2: Lifecycle Update Loop (Lines 254, 310-360) — **THE BUG**

**Structure:**
```python
df = self._process_mitigation(df)

for i in range(len(df)):  # CURRENT candle (i >= 0)
    for j in range(i - 1, max(0, i - 100), -1):  # PAST imbalances (j < i)
        # READ from j
        # WRITE to j ← FORBIDDEN!
```

**Forbidden Writes (all target j < i):**

| Line | Column | Target | Source | Future? | Status |
|------|--------|--------|--------|---------|--------|
| 335 | imbalance_age | df.index[j] | i - j | **YES** | ❌ FORBIDDEN |
| 342 | imbalance_mitigation | df.index[j] | current_low (i) | **YES** | ❌ FORBIDDEN |
| 351 | imbalance_mitigated | df.index[j] | fill_pct (i) | **YES** | ❌ FORBIDDEN |
| 352 | imbalance_fresh | df.index[j] | mitigated (i) | **YES** | ❌ FORBIDDEN |

**Lifecycle Phase Conclusion:** CAUSALLY BROKEN ❌

---

## STEP 7: CAUSALITY VIOLATIONS

### Violation 1: imbalance_age

**Current code:**
```python
df.at[df.index[j], "imbalance_age"] = i - j
```

**Problem:**
- j = historical event row
- i = current processing row (future relative to j)
- Age computed from DataFrame position, not event time
- Changes when DataFrame length changes (N=3 vs N=5)

**Example:**
```
N=3: candle_2 age = 0 (initialized)
N=4: candle_2 age = 1 (because i=3 processes and sets j=2: 3-2=1)
N=5: candle_2 age = 2 (because i=4 processes and sets j=2: 4-2=2)
```

**This is forbidden under strict causality.**

### Violation 2: imbalance_mitigation

**Current code:**
```python
filled = min(imbalance_high - current_low, imbalance_size)
fill_pct = filled / imbalance_size
df.at[df.index[j], "imbalance_mitigation"] = round(fill_pct * 100, 2)
```

**Problem:**
- current_low = price from candle i (future relative to j)
- Computation depends on which future candles are present
- Historical event row mutated based on future price action

**This is forbidden under strict causality.**

### Violation 3: imbalance_mitigated & imbalance_fresh

**Current code:**
```python
if fill_pct >= self.mitigation_threshold:
    df.at[df.index[j], "imbalance_mitigated"] = True
    df.at[df.index[j], "imbalance_fresh"] = False
```

**Problem:**
- State depends on future candles meeting fill threshold
- Historical event row state changes based on future price action
- Same event can be mitigated=False at N=3 but mitigated=True at N=5

**This is forbidden under strict causality.**

### Violation 4: imbalance_invalidated (Not Currently Implemented)

**Current code:**
- Initialized to False
- Never updated

**Status:** IMPLEMENTATION GAP - Column exists but has no update path

---

## STEP 8: ARCHITECTURAL FIX — FORWARD STATE MODEL

### The Problem
Lifecycle fields cannot live on the event row if they depend on future candles.

### The Solution: Contract C Architecture

```
Event Row (immutable after emission):
├── bullish_imbalance (bool)
├── bearish_imbalance (bool)
├── imbalance_high (float)
├── imbalance_low (float)
├── imbalance_size (float)
├── imbalance_percent (float)
├── imbalance_type (str)
├── imbalance_direction (str)
├── imbalance_quality (float)
├── imbalance_strength (str)
├── imbalance_origin_index
├── imbalance_confirmation_index
├── imbalance_event_index
└── [NO LIFECYCLE MUTATIONS AFTER THIS POINT]

Forward State (current/future candles):
├── imbalance_age (at candle i: age = i - event_row)
├── imbalance_mitigation (at candle i: fill % based on i's price)
├── imbalance_mitigated (at candle i: whether threshold met)
├── imbalance_fresh (at candle i: whether recently detected, decays over age)
└── imbalance_invalidated (at candle i: whether invalidation occurred)
```

### Implementation Strategy

#### Option A: Same Columns, Forward Semantics (CHOSEN)
Keep all 19 columns in their current locations.
Change their semantics so they represent **current forward state**, not historical event state.

**Advantages:**
- No API changes (same column names)
- Backward compatible with existing consumers
- Consumer (strategy) doesn't use lifecycle anyway
- Tests can verify forward state at each row

**Disadvantage:**
- Semantics change: columns now represent "state at current candle" not "event properties"
- Must clearly document this

#### How It Works

At detection time (right_index):
```python
df.at[right_index, "imbalance_fresh"] = True
df.at[right_index, "imbalance_mitigated"] = False
df.at[right_index, "imbalance_invalidated"] = False
df.at[right_index, "imbalance_age"] = 0
df.at[right_index, "imbalance_mitigation"] = 0.0
```

At forward candles (i > event_index):
```python
for i in range(event_index + 1, len(df)):
    # Only write to CURRENT row i, never to past
    df.at[df.index[i], "imbalance_age"] = i - event_index
    df.at[df.index[i], "imbalance_mitigation"] = compute_fill_at_candle_i(...)
    df.at[df.index[i], "imbalance_mitigated"] = fill_pct >= threshold
    df.at[df.index[i], "imbalance_fresh"] = age < freshness_window
    df.at[df.index[i], "imbalance_invalidated"] = check_invalidation(...)
    
    # Copy event metadata (these never change)
    df.at[df.index[i], "bullish_imbalance"] = df.at[df.index[event_index], "bullish_imbalance"]
    df.at[df.index[i], "bearish_imbalance"] = df.at[df.index[event_index], "bearish_imbalance"]
    df.at[df.index[i], "imbalance_high"] = df.at[df.index[event_index], "imbalance_high"]
    # ... copy all event metadata
```

---

## STEP 9: PROPOSED CHANGES (High Level)

### File: smc/imbalance.py

**Change 1: Refactor _process_mitigation()**
- Remove the backward loop that mutates historical rows
- Replace with forward-streaming logic
- Write lifecycle state only to current row i

**Change 2: Preserve Detection Phase**
- Keep detection logic exactly as-is
- Event emission on right_index only
- Quality, strength, metadata all preserved

**Change 3: Preserve Constructor & Public API**
- All 4 constructor parameters unchanged
- All 6 public methods unchanged
- All 19 output columns unchanged

**Change 4: Update Documentation**
- Document that lifecycle fields represent current/forward state
- Document immutability of detection metadata
- Add explicit streaming invariant statement

### Files: tests/smc/test_imbalance_v5.py

**Change 1: Add Streaming Invariant Test**
- Prove row doesn't change across N=3/4/5/6

**Change 2: Add Forward Lifecycle Test**
- Prove lifecycle appears on CURRENT row, not historical

**Change 3: Keep Existing Detection Tests**
- All current tests still run
- May need assertion updates for lifecycle semantics

---

## STEP 10-11: IMPLEMENTATION READINESS

**Status:** Ready to implement

**Next steps:**
1. Implement forward-state _process_mitigation()
2. Add streaming invariant tests
3. Run full regression
4. Perform post-implementation write-trace audit

**Acceptance criteria:**
- ✅ Detection causality PASS
- ✅ Event immutability PASS
- ✅ Forward lifecycle PASS
- ✅ Streaming invariant PASS
- ✅ Backward compatibility PASS
- ✅ Full regression PASS

---

