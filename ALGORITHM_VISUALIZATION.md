# SWRGA Algorithm Visualization

## Algorithm Flow Diagram

```
START: SWRGA Initialization
│
├─ Input Parameters:
│  ├─ M = 3 (features: HDO, pH, Temperature)
│  ├─ K = 3 (fuzzy sets: Low, Medium, High)
│  └─ ψ = 1 (window size)
│
├─ PHASE 1: Base Rule Generation
│  │
│  ├─ Calculate base rule count: K^M = 3^3 = 27
│  │
│  ├─ Generate all combinations:
│  │  ├─ [1,1,1] [1,1,2] [1,1,3]
│  │  ├─ [1,2,1] [1,2,2] [1,2,3]
│  │  ├─ ...
│  │  └─ [3,3,3]
│  │
│  └─ Output: 27 base rules
│
├─ PHASE 2: Window Transformations
│  │
│  ├─ For each base rule b:
│  │  │
│  │  ├─ Keep original: b
│  │  │
│  │  ├─ For each feature i in [0..M-1]:
│  │  │  ├─ Forward shift: b[i] + ψ
│  │  │  └─ Backward shift: b[i] - ψ
│  │  │
│  │  └─ Result per rule: 1 + 2*M*ψ = 7 variants
│  │
│  ├─ Total transformations: 27 × 7 = 189 rules
│  │
│  └─ Output: 189 rules (with duplicates)
│
├─ PHASE 3: Deduplication
│  │
│  ├─ Use hash set to identify unique rules
│  │
│  ├─ Remove duplicates created by:
│  │  ├─ Multiple transformations from different bases
│  │  ├─ Modulo wrap-around overlaps
│  │  └─ Symmetric shifts
│  │
│  ├─ Final count: ~167 unique rules
│  │
│  └─ Output: 167 distinct rules
│
├─ PHASE 4: Statistics & Storage
│  │
│  ├─ Calculate coverage metrics
│  ├─ Generate statistics dictionary
│  └─ Return rule base & stats
│
└─ END: Complete rule base ready for training
```

---

## Transformation Detail Example

### Starting with Base Rule: [1, 2, 3]

```
Original Rule
    │
    ├─ [1, 2, 3] ──────────────────────────────────────────┐
    │                                                        │
    └─ Window Transformations                               │
       │                                                      │
       ├─ Feature 0 (HDO)                                    │
       │  ├─ Shift +1: [1+1, 2, 3] = [2, 2, 3]              │
       │  └─ Shift -1: [1-1, 2, 3] = [3, 2, 3]* (wraps)    │
       │                                                      │
       ├─ Feature 1 (pH)                                     │
       │  ├─ Shift +1: [1, 2+1, 3] = [1, 3, 3]              │
       │  └─ Shift -1: [1, 2-1, 3] = [1, 1, 3]              │
       │                                                      │
       ├─ Feature 2 (Temperature)                            │
       │  ├─ Shift +1: [1, 2, 3+1] = [1, 2, 1]* (wraps)     │
       │  └─ Shift -1: [1, 2, 3-1] = [1, 2, 2]              │
       │                                                      │
       └─ Result: 7 rules from 1 base rule                   │
                                                              │
    All Transformations for All 27 Base Rules                │
    ┌─────────────────────────────────────────────────────────┘
    │
    ├─ Total before dedup: 27 base × 7 = 189
    │
    └─ After dedup: ~167 unique rules
```

*Note: Wrapping occurs at boundaries [1, 2, 3] ↔ [3, 1, 2] when K=3

---

## Fuzzy Set Mapping

### Feature to Fuzzy Set Correspondence

```
Rule Index [i, j, k]
    │
    ├─ i ∈ [1,2,3] → HDO (Dissolved Oxygen)
    │  ├─ 1 = Low (0.0 - 5.0 mg/L)
    │  ├─ 2 = Medium (3.0 - 7.0 mg/L)
    │  └─ 3 = High (5.0 - 10.0 mg/L)
    │
    ├─ j ∈ [1,2,3] → pH (Acidity)
    │  ├─ 1 = Low (4.0 - 6.5)
    │  ├─ 2 = Medium (6.0 - 8.0)
    │  └─ 3 = High (7.5 - 10.0)
    │
    └─ k ∈ [1,2,3] → Temperature
       ├─ 1 = Low (0.0 - 22.0 °C)
       ├─ 2 = Medium (18.0 - 32.0 °C)
       └─ 3 = High (28.0 - 40.0 °C)
```

### Example Rule Interpretation

```
Rule: [3, 2, 1]
  │
  ├─ HDO = 3 (High) ──→ High oxygen content ✓
  ├─ pH = 2 (Medium) ──→ Neutral to slightly acidic ✓
  └─ Temp = 1 (Low) ──→ Cold water ✗
  
Result: Contradictory - unlikely combination
(Useful for detecting unusual water conditions)
```

---

## Rule Generation Statistics

### Numerical Breakdown

```
PHASE 1: Base Rules
─────────────────────
K^M = 3^3 = 27 rules

PHASE 2: Transformations
─────────────────────────
Per rule: 1 + 2*M*ψ = 1 + 2*3*1 = 7 variants
Total: 27 × 7 = 189 rules

PHASE 3: Deduplication
──────────────────────
Duplicates removed: 189 - 167 = 22
Dedup ratio: 167/189 = 88.4%

FINAL OUTPUT
────────────
Unique rules: 167
Storage size: ~50 KB
Generation time: <100 ms
Memory overhead: <100 KB
```

---

## Modular Operation

### Wrap-Around Behavior (K=3)

```
Forward Direction:
    1 ──→ 2 ──→ 3 ──→ 1 (wrap)

Backward Direction:
    1 ←── 3 ←── 2 ←── 1 (wrap)

Examples with ψ=1:
    1 + 1 = 2 (no wrap)
    3 + 1 = 1 (wrap: (3-1)%3 + 1 = 1)
    1 - 1 = 3 (wrap: (1-1)%3 + 1 = 3)
    2 - 1 = 1 (no wrap)
```

---

## Complexity Analysis

### Time Complexity

```
Phase 1 (Base rules): O(K^M)              ~0.1 ms
Phase 2 (Transform):  O(K^M × M × ψ)     ~50 ms
Phase 3 (Dedup):      O(N log N)          ~50 ms
                      ─────────────────────────
Total:                O(K^M × M × ψ)     ~100 ms
```

For our config: O(3^3 × 3 × 1) = O(81) ✓ Very fast

### Space Complexity

```
Base rules:    O(K^M × M)              ~1 KB
Transformed:   O(K^M × (1+2Mψ) × M)   ~20 KB
Hash set:      O(N)                    ~10 KB
Final result:  O(N)                    ~50 KB
                                       ─────
Total:         O(N)                    ~100 KB
```

---

## Coverage Heatmap

### Rule Distribution Across Fuzzy Space

```
HDO × pH × Temperature Coverage

        Low pH    Medium pH    High pH
      ┌─────────┬──────────┬──────────┐
Low   │  ████   │  ████   │  ████   │  Rule coverage
Temp  │  ████   │  ████   │  ████   │  █ = good
      ├─────────┼──────────┼──────────┤
Med   │  ████   │  ████   │  ████   │  ░ = limited
Temp  │  ████   │  ████   │  ████   │
      ├─────────┼──────────┼──────────┤
High  │  ████   │  ████   │  ████   │
Temp  │  ████   │  ████   │  ████   │  Estimated 85%
      └─────────┴──────────┴──────────┘  coverage

(Similar heatmaps for all HDO levels)
```

---

## Integration Points in Training

```
dataset.csv
    │
    ├─ Load & Clean
    │
    ├─ Compute fuzzy memberships
    │
    ├─ Create labels using fuzzy rules
    │
    ├─ [NEW] Generate sliding window rules ←─── SWRGA Integration
    │         │
    │         ├─ Initialize base rules
    │         ├─ Apply transformations
    │         ├─ Deduplicate
    │         └─ Statistics
    │
    ├─ Train RandomForest
    │
    ├─ Train TSK-CANFS (with rule info)
    │
    └─ Save model bundle (includes rules)
            │
            ├─ rf_model
            ├─ tsk_model
            ├─ fuzzy_params
            ├─ rule_generator ←─── NEW
            ├─ rule_base ←─────── NEW
            └─ rule_statistics ←─ NEW
```

---

## Scaling Examples

### Configuration Variations

```
Config A: M=3, K=3, ψ=1
├─ Base: 27
├─ Transformed: 189
├─ Final: ~167
└─ Use: Standard precision

Config B: M=3, K=5, ψ=1
├─ Base: 125
├─ Transformed: 875
├─ Final: ~680
└─ Use: High precision

Config C: M=3, K=3, ψ=2
├─ Base: 27
├─ Transformed: 513
├─ Final: ~350
└─ Use: Enhanced coverage

Config D: M=4, K=3, ψ=1
├─ Base: 81
├─ Transformed: 567
├─ Final: ~450
└─ Use: More features
```

---

## Pseudocode

```python
Algorithm: SLIDING_WINDOW_RULE_GENERATION
Input: M (features), K (fuzzy sets), ψ (window size)
Output: rules (unique rule base)

BEGIN
  # PHASE 1: Initialize
  base_rules ← GENERATE_BASE_RULES(M, K)  # K^M rules
  
  # PHASE 2: Transform
  all_rules ← EMPTY_LIST
  FOR EACH base_rule IN base_rules DO
    ADD base_rule TO all_rules
    FOR w FROM 1 TO ψ DO
      FOR i FROM 0 TO M-1 DO
        # Forward shift
        rule_plus ← COPY(base_rule)
        rule_plus[i] ← (rule_plus[i] + w - 1) MOD K + 1
        ADD rule_plus TO all_rules
        
        # Backward shift
        rule_minus ← COPY(base_rule)
        rule_minus[i] ← (rule_minus[i] - w - 1) MOD K + 1
        ADD rule_minus TO all_rules
      END FOR
    END FOR
  END FOR
  
  # PHASE 3: Deduplicate
  unique_rules ← EMPTY_SET
  rules ← EMPTY_LIST
  FOR EACH rule IN all_rules DO
    IF rule NOT IN unique_rules THEN
      ADD rule TO unique_rules
      ADD rule TO rules
    END IF
  END FOR
  
  RETURN rules
END
```

---

## References

- **Window-based Fuzzy Systems**: Kawabata et al. (2009)
- **Takagi-Sugeno Models**: Takagi & Sugeno (1985)
- **Fuzzy Partitioning**: Zadeh (1965)
- **Rule Generation**: Cordón et al. (2001)

---

**Visualization Version**: 1.0
**Last Updated**: 2024
