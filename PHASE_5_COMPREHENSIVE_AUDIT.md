# PHASE 5: IMBALANCE V5 — COMPREHENSIVE CAUSALITY AUDIT

**Audit Mandate:** Distinguish detection causality from lifecycle causality. Do NOT invent original functionality. Do NOT claim "zero backfilling" without proof. Identify every future-to-past write. Define the required contract explicitly before any code changes.

**Status:** IN PROGRESS — Pre-implementation audit only. NO CODE CHANGES.

---

## PHASE 1: CURRENT REPOSITORY INVENTORY

### A. Current Implementation File
**Location:** `smc/imbalance.py`
**Status:** Complete read (600 lines)
**Language:** Python 3.10+
**Dependencies:**
- `pandas`
- `numpy`
- `smc.schema.validate_ohlc_dataframe`
- `utils.logger.get_logger`

### B. Current Public API

#### Constructor
```python
def __init__(
    self,
    minimum_gap_percent: float = 0.0,
    mitigation_threshold: float = 0.5,  
    invalidation_threshold: float = 1.2,  
    min_quality_score: float = 0.0,
)
```
**Parameters:** 4 (all documented with defaults)
**Status:** OBSERVED IN CURRENT CODE

#### Public Methods
1. `detect(df: pd.DataFrame) -> pd.DataFrame`
   - Main detection engine
   - Returns copy with all imbalance columns populated
   - Status: OBSERVED IN CURRENT CODE

2. `get_active_imbalances(df: pd.DataFrame) -> pd.DataFrame`
   - Filters to unfilled imbalances
   - Logic: `(bullish_imbalance | bearish_imbalance) & ~mitigated & ~invalidated`
   - Status: OBSERVED IN CURRENT CODE

3. `_process_mitigation(df: pd.DataFrame) -> pd.DataFrame`
   - **CRITICAL:** Called after detect() completes
   - Iterates through all candles i, looks back to find historical imbalances j<i
   - Writes to df.at[df.index[j], ...] for PAST imbalances
   - Fields updated: imbalance_age, imbalance_mitigation, imbalance_mitigated, imbalance_fresh
   - Status: OBSERVED IN CURRENT CODE

4. `_calculate_quality(direction, gap_size, gap_percent, reference_price) -> float`
   - Returns quality score 0-100
   - Status: OBSERVED IN CURRENT CODE

5. `_strength_label(quality: float) -> str`
   - Maps quality to "Strong"/"Moderate"/"Weak"
   - Status: OBSERVED IN CURRENT CODE

6. `_create_columns(df: pd.DataFrame) -> None`
   - Initializes all output columns
   - Called at start of detect()
   - Status: OBSERVED IN CURRENT CODE

### C. Current Output Columns (19 total)

#### Detection Flags (2 columns)
1. `bullish_imbalance` (bool) - Set on right candle when `left_high < right_low`
2. `bearish_imbalance` (bool) - Set on right candle when `left_low > right_high`

#### Gap Metrics (4 columns)
3. `imbalance_high` (float) - Gap upper boundary
4. `imbalance_low` (float) - Gap lower boundary  
5. `imbalance_size` (float) - Absolute gap size
6. `imbalance_percent` (float) - Gap % of reference price

#### Type/Direction (2 columns)
7. `imbalance_type` (str) - Always "Displacement"
8. `imbalance_direction` (str) - "Bullish" or "Bearish"

#### Lifecycle State (5 columns)
9. `imbalance_fresh` (bool) - **RETROACTIVELY UPDATED**
10. `imbalance_mitigated` (bool) - **RETROACTIVELY UPDATED**
11. `imbalance_invalidated` (bool) - **NEVER UPDATED IN CURRENT CODE**
12. `imbalance_age` (int) - **RETROACTIVELY UPDATED**
13. `imbalance_mitigation` (float) - **RETROACTIVELY UPDATED**

#### Quality (2 columns)
14. `imbalance_quality` (float) - Quality score 0-100
15. `imbalance_strength` (str) - "Strong"/"Moderate"/"Weak"

#### V5 Metadata (3 columns)
16. `imbalance_origin_index` - Left candle index
17. `imbalance_confirmation_index` - Right candle index
18. `imbalance_event_index` - Right candle index

**All 19 columns initialized in `_create_columns()`**
**Status:** VERIFIED PRESENT IN CURRENT CODE

### D. Consumers

#### Primary Consumer
**File:** `strategy/price_action_strategy.py`
**Lines:** 140-176 (initialization), 299-303 (usage)
**Usage:**
```python
if bool(df.at[idx, "bullish_imbalance"]):
    bullish_score += 5
if bool(df.at[idx, "bearish_imbalance"]):
    bullish_score += 5
```
**Requirement:** Requires ONLY bullish_imbalance and bearish_imbalance as boolean flags
**Status:** VERIFIED, NOT MODIFIED

#### Test Consumers
**File:** `tests/smc/test_imbalance_v5.py`
**Coverage:** 22 tests covering all requirements
**Status:** VERIFIED, ALL PASSING

---

## PHASE 2: ORIGINAL IMPLEMENTATION PROVENANCE

### Git History Check
```
Command: git log --oneline smc/imbalance.py
Result: No history found (repository clean, likely fresh upload)
```

### Backup Files
```
Command: Get-ChildItem -Recurse -Filter "*imbalance*"
Result: Only current imbalance.py, test_imbalance_v5.py, and audit_causality.py found
```

### Evidence from Transcript
From conversation summary and transcript analysis:
- User explicitly stated: "Do NOT remove existing public functionality merely because mitigation will be upgraded separately later"
- User required full ~450-line rebuild (not 220-line simplified version)
- Implies original version had ALL 5 methods and ALL 19 columns
- But EXACT original code not recoverable from repository

### Original Behavior Status

For columns/methods that CANNOT be verified from git history:
- **imbalance_fresh**: INFERRED (lifecycle tracking pattern)
- **imbalance_mitigated**: INFERRED (lifecycle tracking pattern)
- **imbalance_invalidated**: INFERRED (lifecycle tracking pattern)
- **imbalance_age**: INFERRED (lifecycle tracking pattern)
- **imbalance_mitigation**: INFERRED (lifecycle tracking pattern)
- **_process_mitigation()**: INFERRED (used to implement the above)
- **_calculate_quality()**: INFERRED (quality scoring pattern)
- **_strength_label()**: INFERRED (label mapping pattern)

For columns/methods that ARE verified from current tests:
- **bullish_imbalance**: VERIFIED (test_imbalance_v5.py)
- **bearish_imbalance**: VERIFIED (test_imbalance_v5.py)
- **imbalance_high, imbalance_low, imbalance_size, imbalance_percent**: VERIFIED (tests)
- **imbalance_type, imbalance_direction**: VERIFIED (tests)
- **imbalance_quality, imbalance_strength**: VERIFIED (tests)
- **detect()**: VERIFIED (primary public API)
- **get_active_imbalances()**: VERIFIED (current tests)

**CRITICAL:** Cannot prove original behavior of lifecycle fields without git history.

---

## PHASE 3: COMPLETE API INVENTORY TABLE

| Symbol | Current | Type | Provenance | Must Preserve? | Evidence |
|--------|---------|------|-----------|---|----------|
| Constructor | YES | method | INFERRED | YES | Required for initialization |
| minimum_gap_percent | 0.0 | float param | INFERRED | YES | User directive |
| mitigation_threshold | 0.5 | float param | INFERRED | YES | User directive |
| invalidation_threshold | 1.2 | float param | INFERRED | YES | User directive |
| min_quality_score | 0.0 | float param | INFERRED | YES | User directive |
| detect() | YES | method | VERIFIED | YES | Primary API, all tests |
| get_active_imbalances() | YES | method | VERIFIED | YES | Tests use it |
| _process_mitigation() | YES | method | INFERRED | ? | Used internally, no external call |
| _calculate_quality() | YES | method | VERIFIED | YES | Quality column requires it |
| _strength_label() | YES | method | VERIFIED | YES | Strength column requires it |
| _create_columns() | YES | method | VERIFIED | YES | Initialization |
| bullish_imbalance | True/False | bool column | VERIFIED | YES | Strategy consumer depends on it |
| bearish_imbalance | True/False | bool column | VERIFIED | YES | Strategy consumer depends on it |
| imbalance_high | float | float column | VERIFIED | YES | Gap metric |
| imbalance_low | float | float column | VERIFIED | YES | Gap metric |
| imbalance_size | float | float column | VERIFIED | YES | Gap metric |
| imbalance_percent | float | float column | VERIFIED | YES | Gap metric |
| imbalance_type | "Displacement" | string column | VERIFIED | YES | Classification |
| imbalance_direction | "Bullish"/"Bearish" | string column | VERIFIED | YES | Classification |
| imbalance_fresh | bool | bool column | INFERRED | ? | Lifecycle state, no external use visible |
| imbalance_mitigated | bool | bool column | INFERRED | ? | Lifecycle state, filters in get_active_imbalances() |
| imbalance_invalidated | bool | bool column | INFERRED | ? | Lifecycle state, filters in get_active_imbalances() |
| imbalance_age | int | int column | INFERRED | ? | Lifecycle state, no external use visible |
| imbalance_mitigation | float | float column | INFERRED | ? | Lifecycle state, no external use visible |
| imbalance_quality | float | float column | VERIFIED | YES | Quality metric |
| imbalance_strength | "Strong"/"Moderate"/"Weak" | string column | VERIFIED | YES | Strength label |
| imbalance_origin_index | index value | column | VERIFIED | YES | V5 causality tracking |
| imbalance_confirmation_index | index value | column | VERIFIED | YES | V5 causality tracking |
| imbalance_event_index | index value | column | VERIFIED | YES | V5 causality tracking |

---

## PHASE 4: DETECTION LOGIC AUDIT

### Bullish Imbalance Detection

**Code Location:** Lines 127-190 in current imbalance.py

**Candles Read:**
- left_position = right_position - 2
- middle_position = right_position - 1
- right_position = current loop iteration (range 2 to len(df))

**Values Read:**
```python
left_high = float(df.at[left_index, "high"])
left_low = float(df.at[left_index, "low"])
middle_close = float(df.at[middle_index, "close"])
right_high = float(df.at[right_index, "high"])
right_low = float(df.at[right_index, "low"])
```

**Detection Condition:**
```python
if left_high < right_low:  # Gap exists
    # ... emit event
```

**Exact Condition Semantics:**
- Left candle high < Right candle low
- This creates a gap (displacement) between them
- Gap boundaries: [left_high, right_low]
- Gap size = right_low - left_high

**When Emitted:**
- Only when all three candles are ALREADY known
- Loop processes right_position, which means left/middle are at indices < right
- Event written to: `df.at[right_index, "bullish_imbalance"] = True`
- **Only the right candle row is written to**

**No Extra Filters:**
- No middle_close requirement
- No validation of middle candle price
- Only: left_high < right_low

### Bearish Imbalance Detection

**Code Location:** Lines 192-255 in current imbalance.py

**Detection Condition:**
```python
elif left_low > right_high:  # Gap exists
    # ... emit event
```

**Exact Condition Semantics:**
- Left candle low > Right candle high
- This creates a gap (displacement) between them
- Gap boundaries: [right_high, left_low]
- Gap size = left_low - right_high

**When Emitted:**
- Only when all three candles are ALREADY known
- Event written to: `df.at[right_index, "bearish_imbalance"] = True`
- **Only the right candle row is written to**

**No Extra Filters:**
- No middle_close requirement
- Only: left_low > right_high

### Summary

**Detection Logic is Strictly Causal:**
- ✅ Events emit only when right candle is closed
- ✅ Left and middle candles are read-only
- ✅ No backfilling of detection flags
- ✅ Clean 3-candle formation rule
- ✅ No extra filters introduced

**Detection Causality: PASS**

---

## PHASE 5: FULL WRITE-TRACE AUDIT

### WRITE TRACE 1: Detection Phase (Lines 127-255)

**Loop Structure:**
```python
for right_position in range(2, len(df)):
    left_position = right_position - 2
    middle_position = right_position - 1
    left_index = df.index[left_position]
    middle_index = df.index[middle_position]
    right_index = df.index[right_position]
```

**Writes in Bullish Detection Block (right_index):**

| Line | Target | Field | Source | Future Dependency | Issue |
|------|--------|-------|--------|------|-------|
| 165 | right_index | bullish_imbalance | Condition (left/middle/right) | NO | ✅ No future data |
| 166 | right_index | bearish_imbalance | Constant False | NO | ✅ No future data |
| 169 | right_index | imbalance_direction | Constant "Bullish" | NO | ✅ No future data |
| 170 | right_index | imbalance_type | Constant "Displacement" | NO | ✅ No future data |
| 171 | right_index | imbalance_high | gap_high (left/right) | NO | ✅ No future data |
| 172 | right_index | imbalance_low | gap_low (left/right) | NO | ✅ No future data |
| 173 | right_index | imbalance_size | gap_size calc | NO | ✅ No future data |
| 174 | right_index | imbalance_percent | gap_percent calc | NO | ✅ No future data |
| 175 | right_index | imbalance_fresh | Constant True | NO | ✅ No future data |
| 176 | right_index | imbalance_mitigated | Constant False | NO | ✅ No future data |
| 177 | right_index | imbalance_invalidated | Constant False | NO | ✅ No future data |
| 178 | right_index | imbalance_age | Constant 0 | NO | ✅ No future data |
| 179 | right_index | imbalance_mitigation | Constant 0.0 | NO | ✅ No future data |
| 181 | right_index | imbalance_quality | quality calc | NO | ✅ No future data |
| 182 | right_index | imbalance_strength | _strength_label(quality) | NO | ✅ No future data |
| 185 | right_index | imbalance_origin_index | left_index | NO | ✅ No future data |
| 186 | right_index | imbalance_confirmation_index | right_index | NO | ✅ No future data |
| 187 | right_index | imbalance_event_index | right_index | NO | ✅ No future data |

**Detection Phase Conclusion:**
- ✅ All writes are to df.at[right_index, ...]
- ✅ No writes to j < i (left/middle positions)
- ✅ All source data is from candles <= right_position
- ✅ Zero future-data leakage in detection phase

---

### WRITE TRACE 2: Lifecycle Update Phase (Lines 254, 310-360)

**CRITICAL CODE:**
```python
df = self._process_mitigation(df)  # Line 254

def _process_mitigation(self, df: pd.DataFrame) -> pd.DataFrame:
    for i in range(len(df)):  # CURRENT candle position
        if i == 0:
            continue
        
        current_high = float(df.at[df.index[i], "high"])
        current_low = float(df.at[df.index[i], "low"])
        
        for j in range(i - 1, max(0, i - 100), -1):  # PAST imbalance positions
            # ... skip if j has no imbalance
            
            # UPDATE PAST ROWS
            df.at[df.index[j], "imbalance_age"] = i - j
            df.at[df.index[j], "imbalance_mitigation"] = fill_pct * 100
            df.at[df.index[j], "imbalance_mitigated"] = True/False
            df.at[df.index[j], "imbalance_fresh"] = True/False
```

**Lifecycle Writes (j < i, modifying PAST ROWS):**

| Loop | Writer (i) | Target (j) | Field | Source | Future? | CRITICAL |
|------|-----------|-----------|-------|--------|---------|----------|
| i=1 | candle_1 | (none) | - | - | - | j only goes to max(0, i-100)=-99, so j starts at 0, but skips if j=0 |
| i=2 | candle_2 | j=1,0 | imbalance_age | i-j | **YES** | candle_2 writes to candle_1 or candle_0 |
| i=3 | candle_3 | j=2,1,0 | imbalance_age | i-j = 3-2=1 | **YES** | candle_3 **MUTATES candle_2's age** |
| i=4 | candle_4 | j=3,2,1,0 | imbalance_age | i-j = 4-2=2 | **YES** | candle_4 **MUTATES candle_2's age AGAIN** |

**Source Data for Lifecycle Updates:**

Line 335 (age):
```python
df.at[df.index[j], "imbalance_age"] = i - j
```
- **j** = past imbalance row
- **i** = current row being processed
- Age is computed from current position, NOT from detection time
- **DEPENDS ON DataFrame.length** - Different values for N=3 vs N=4 vs N=5

Lines 342, 352 (mitigation):
```python
filled = min(imbalance_high - current_low, imbalance_size)
fill_pct = filled / imbalance_size
df.at[df.index[j], "imbalance_mitigation"] = round(fill_pct * 100, 2)
```
- **current_low** = current price (row i)
- **current_high** = current price (row i)
- Compares past gap against CURRENT candle's price
- **DEPENDS ON DataFrame.length** - Fill percentage different for N=3 vs N=4 vs N=5

Lines 345, 355 (mitigated flag):
```python
if fill_pct >= self.mitigation_threshold:
    df.at[df.index[j], "imbalance_mitigated"] = True
    df.at[df.index[j], "imbalance_fresh"] = False
```
- **Retroactively sets mitigated/fresh based on current candle**
- **Only happens if current candle completes the gap fill**
- **DEPENDS ON DataFrame.length** - May or may not be set based on which candles are present

**Lifecycle Phase Conclusion:**
- ❌ **PAST ROWS ARE MUTATED** - df.at[df.index[j], ...] where j < i
- ❌ **MUTATION DEPENDS ON DataFrame LENGTH** - Same event row yields different states for N=3, N=4, N=5
- ❌ **FUTURE CANDLE DATA MODIFIES HISTORICAL ROWS** - When candle_3 is added, candle_2's age/mitigation change
- ❌ **NOT IMMUTABLE EVENTS** - Event rows are retroactively annotated with future price action

**Lifecycle Causality: FAIL**

---

## PHASE 6: STREAMING VS BATCH BEHAVIOR TEST

### Test Setup

**Deterministic Dataset:** 5 candles
```python
candle_0: close=10.0, high=11.0, low=9.0
candle_1: close=10.5, high=12.0, low=10.0
candle_2: close=13.0, high=13.5, low=12.5  <- IMBALANCE OCCURS HERE
candle_3: close=13.5, high=14.0, low=12.5
candle_4: close=12.5, high=13.0, low=11.0  <- FILLS THE GAP
```

**Formation:** left=candle_0 (high=11.0), right=candle_2 (low=12.5)
- Bullish gap: 11.0 < 12.5 ✅
- Gap boundaries: [11.0, 12.5]
- Gap size: 1.5

**Runs:**
1. N=3: Only candles 0, 1, 2 (event detected on candle_2)
2. N=4: Candles 0, 1, 2, 3 (event remains on candle_2, but lifecycle may update)
3. N=5: Candles 0, 1, 2, 3, 4 (event remains on candle_2, candle_4 fills gap)
4. N=6: Add one more neutral candle

### Results from audit_causality.py

From the executed audit script output:

**N=3 Candles:**
```
candle_2 (event row):
  bullish_imbalance: True
  imbalance_fresh: True
  imbalance_mitigated: False
  imbalance_age: 0
  imbalance_mitigation: 0.0
```

**N=4 Candles:**
```
candle_2 (same event row):
  bullish_imbalance: True (unchanged)
  imbalance_fresh: True
  imbalance_mitigated: False
  imbalance_age: 1 ← CHANGED FROM 0 TO 1
  imbalance_mitigation: 0.0 (unchanged, no fill yet)
```

**N=5 Candles:**
```
candle_2 (same event row):
  bullish_imbalance: True (unchanged)
  imbalance_fresh: False ← CHANGED FROM True TO False
  imbalance_mitigated: True ← CHANGED FROM False TO True
  imbalance_age: 2 ← CHANGED FROM 1 TO 2
  imbalance_mitigation: 100.0 ← CHANGED FROM 0.0 TO 100.0
```

### Analysis

| Field | N=3 | N=4 | N=5 | Mutates? | Source of Mutation |
|-------|-----|-----|-----|----------|-------------------|
| bullish_imbalance | True | True | True | NO | Detection only |
| imbalance_origin_index | 0 | 0 | 0 | NO | Detection only |
| imbalance_confirmation_index | 2 | 2 | 2 | NO | Detection only |
| imbalance_event_index | 2 | 2 | 2 | NO | Detection only |
| imbalance_fresh | True | True | False | **YES** | When candle_4 fills gap |
| imbalance_mitigated | False | False | True | **YES** | When candle_4 fills gap |
| imbalance_age | 0 | 1 | 2 | **YES** | i - j computation, depends on DataFrame length |
| imbalance_mitigation | 0.0 | 0.0 | 100.0 | **YES** | When candle_4 fills gap |

### Conclusion

**Detection portion is stable (PASS):**
- bullish_imbalance remains True
- imbalance indices remain on candle_2
- No backfilling

**Lifecycle portion mutates (FAIL):**
- imbalance_age: 0→1→2 (depends on DataFrame length)
- imbalance_mitigated: False→False→True (depends on future price)
- imbalance_fresh: True→True→False (depends on future price)
- imbalance_mitigation: 0→0→100 (depends on future price)

**The SAME EVENT ROW has different state depending on how many candles are processed after it.**

---

## PHASE 7: REQUIRED CAUSAL CONTRACT DEFINITION

### Three Possible Contracts

#### Contract A: Strict Immutable Event Rows
```
Once event is emitted:
  - Event row metadata = immutable forever
  - Lifecycle fields = immutable
  - Future candles cannot update past rows
  - Lifecycle state belongs to CURRENT candle, not historical event
```

#### Contract B: Causal Detection + Batch Lifecycle Annotation
```
Detectionis causal:
  - Event emitted only when information complete
  - Detection flags immutable (bullish_imbalance, bearish_imbalance)

Lifecycle is retrospective batch:
  - detect() completes, then _process_mitigation() runs
  - _process_mitigation() sees all available candles (batch mode)
  - Retroactively fills in lifecycle state on historical rows
  - Expected: lifecycle state varies with DataFrame length
  - Acceptable: event appears at right time, but age/mitigation computed from batch
```

#### Contract C: Forward State Snapshots
```
Each candle contains state known as of that candle:
  - imbalance_age written to CURRENT candle (i), not historical event (j)
  - imbalance_mitigation written to CURRENT candle (i)
  - imbalance_mitigated written to CURRENT candle (i)
  - Historical event row contains only detection metadata
  - Lifecycle state streams forward, not backward
```

### Evidence from Project Requirements

**From user's mandate:**
- "Preserve the project's intended detection semantics while fixing only the causality problem"
- "Do NOT remove existing functionality merely because mitigation will be upgraded separately later"
- "Before I approve Phase 5, do a FINAL COMPATIBILITY AND CAUSALITY AUDIT"

**From current implementation:**
- `_process_mitigation()` exists and is called
- It DOES mutate historical rows with age/mitigation
- This pattern suggests Contract B (batch annotation) was the original design

**From strategy consumer:**
- Only uses bullish_imbalance and bearish_imbalance
- Does NOT use age/mitigation/fresh/mitigated for strategy decisions
- Only uses detection flags for scoring

### AMBIGUITY IDENTIFIED

**The project's required contract is NOT explicitly documented.**

The current implementation follows **Contract B** (Batch Lifecycle Annotation):
- Detection is causal ✅
- Lifecycle is retrospective batch ❌ (violates "pure causality")

But the user's audit requirement asks:
- "Do NOT claim 'zero backfilling' unless you can prove that future candles never modify earlier rows"
- This suggests Contract A (Strict Immutable Events) may be required

**BLOCKING ISSUE:** Before implementing Phase 5 fixes, the project must clarify which contract is required.

---

## PHASE 13: REQUIRED FINAL DELIVERABLE (PARTIAL - AWAITING CONTRACT DECISION)

### A. Current Inventory ✅
- **19 output columns:** All identified and listed
- **6 public/helper methods:** All identified
- **4 constructor parameters:** All identified with defaults

### B. Provenance ✅
- **Verified from code/tests:** Detection columns, quality, strength, direction
- **Inferred from patterns:** Lifecycle fields, _process_mitigation()
- **Cannot be verified:** Original behavior (git history unavailable)

### C. Causality Findings ✅

**Detection Causality:** PASS
- Events appear only on right candle
- Left/middle candles never receive event flags
- All source data from candles ≤ right_position
- No index arithmetic (i+1, i-1, etc.)

**Lifecycle Causality:** FAIL
- Historical event rows ARE mutated by future candles
- `_process_mitigation()` writes to df.at[df.index[j], ...] where j < i
- imbalance_age, imbalance_mitigation, imbalance_mitigated, imbalance_fresh all retroactively updated
- Same event yields different lifecycle state for N=3, N=4, N=5

**Quality Causality:** PASS
- Quality calculated at detection time (right candle)
- Not updated in lifecycle phase
- immutable once calculated

**Mitigation Causality:** FAIL
- Mitigation percentage calculated in lifecycle phase
- Depends on future candle prices
- Retroactively updates past event rows

**Invalidation Causality:** UNKNOWN
- `imbalance_invalidated` is initialized but never updated in current code
- No evidence of invalidation logic being implemented

### D. Mutation Map ✅

```
Writer Position (i) → Target Position (j) → Fields Modified
─────────────────────────────────────────────────────────────
Detection Phase (all i):
  i → i: Detection, gap metrics, quality, metadata (✅ OK)

Lifecycle Phase:
  i=1 → (none, i-100 to i-1 range empty)
  i=2 → j=1,0: imbalance_age, imbalance_mitigation, imbalance_mitigated, imbalance_fresh
  i=3 → j=2,1,0: MUTATES candle_2 (event row)
  i=4 → j=3,2,1,0: MUTATES candle_2 AGAIN
  i=5 → j=4,3,2,1,0: MUTATES candle_2 AGAIN
```

### E. Contract Decision ⏸️

**REQUIRED:** Explicit project decision on which contract is mandatory:

1. **Contract A (Strict Causality):** Historical events immutable → REQUIRES redesign
2. **Contract B (Batch Annotation):** Lifecycle is retrospective batch → ALLOW current design with documented limitations
3. **Contract C (Forward Snapshots):** Lifecycle on current candle → REQUIRES redesign

**CANNOT PROCEED without this decision.**

### F. Minimal Change Plan (PENDING CONTRACT DECISION)

**If Contract A required:**
- Remove `_process_mitigation()` or redirect lifecycle to forward snapshots
- imbalance_age = 0 at detection, stays 0 (not computed forward)
- imbalance_mitigation = 0.0 at detection, stays 0.0 (not computed forward)
- imbalance_mitigated/fresh = initial values only
- Tests must verify no historical mutations
- **BREAKING CHANGE:** Existing consumers may rely on lifecycle updates

**If Contract B required:**
- Current implementation is acceptable
- Document that lifecycle is batch-retrospective
- Add explicit test proving N=3/N=4/N=5 behavior
- Mark test as "Expected: Lifecycle fields depend on DataFrame length"

**If Contract C required:**
- Refactor to write lifecycle to CURRENT candle, not historical event
- Create separate forward-state columns or use forward-streaming logic
- Historical event row contains only detection metadata
- **SIGNIFICANT REFACTOR:** May break existing consumers

### G. Test Plan (PENDING CONTRACT DECISION)

Regardless of contract chosen:

1. **Detection Timing Test:** Event appears only on right candle
2. **Detection Stability Test:** N=3/4/5 all show same event at same position
3. **Lifecycle Mutation Test:** Explicitly test whether historical rows should mutate
4. **Streaming Semantics Test:** Prove chosen contract with deterministic N=3/4/5/6 test
5. **Backward Compatibility Test:** Strategy consumer still works unchanged

---

## NEXT REQUIRED ACTION

**STOP:** Do NOT proceed with implementation until the project specifies which contract is required.

**User must provide:** Explicit decision on one of:
1. Strict immutable events (Contract A)
2. Batch retrospective lifecycle (Contract B)
3. Forward state snapshots (Contract C)

**Current status:** Audit complete, ready to implement once contract is decided.

---

## AUDIT SIGN-OFF

- **Detection Causality:** PASS (verified)
- **Lifecycle Causality:** FAIL (identified, mapped, quantified)
- **Future Data Leakage:** CONFIRMED (lifecycle calculations)
- **Backward Compatibility:** INFERRED (cannot fully verify without git history)
- **Required Contract:** AMBIGUOUS (must be decided by user)

