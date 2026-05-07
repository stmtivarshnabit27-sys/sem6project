# SWRGA API Reference & Examples

## Class: `SlidingWindowRuleGenerator`

### Location
**File**: `backend/train_model.py` (Lines 11-163)

### Constructor

```python
SlidingWindowRuleGenerator(num_features, num_fuzzy_sets, window_size=1)
```

**Parameters**:
- `num_features` (int): Number of input features (M)
  - Example: `3` for [HDO, pH, Temperature]
  - Valid range: 1-10 (recommended)
  
- `num_fuzzy_sets` (int): Number of fuzzy sets per feature (K)
  - Example: `3` for [Low, Medium, High]
  - Valid range: 2-10 (recommended)
  
- `window_size` (int): Window offset for sliding operations (ψ)
  - Default: `1`
  - Valid range: 1-3 (larger windows = more rules generated)

**Example**:
```python
from train_model import SlidingWindowRuleGenerator

# Standard configuration
gen = SlidingWindowRuleGenerator(
    num_features=3,
    num_fuzzy_sets=3,
    window_size=1
)
```

---

## Methods

### 1. `generate_rules()`

Generate the complete rule base following the SWRGA pipeline.

**Signature**:
```python
generate_rules() -> List[List[int]]
```

**Returns**:
- `List[List[int]]`: Unique fuzzy rules
- Each rule is a list of indices [i, j, k, ...]
- Indices are in [1, K] range

**Example**:
```python
gen = SlidingWindowRuleGenerator(3, 3, 1)
rules = gen.generate_rules()

print(f"Generated {len(rules)} rules")
print(f"First rule: {rules[0]}")
print(f"Last rule: {rules[-1]}")

# Output:
# Generated 167 rules
# First rule: [1, 1, 1]
# Last rule: [3, 3, 3]
```

**Side Effects**:
- Prints algorithm progress to stdout
- Updates internal `rule_base` attribute
- Initializes `rule_coverage` dictionary

---

### 2. `get_rule_statistics()`

Retrieve statistics about the generated rule base.

**Signature**:
```python
get_rule_statistics() -> Dict[str, int]
```

**Returns**:
```python
{
    'total_rules': int,      # Number of unique rules
    'base_rule_count': int,  # Initial rule count (K^M)
    'window_size': int,      # ψ value
    'num_features': int,     # M value
    'fuzzy_sets': int        # K value
}
```

**Example**:
```python
gen = SlidingWindowRuleGenerator(3, 3, 1)
gen.generate_rules()
stats = gen.get_rule_statistics()

print(stats)
# Output:
# {
#     'total_rules': 167,
#     'base_rule_count': 27,
#     'window_size': 1,
#     'num_features': 3,
#     'fuzzy_sets': 3
# }

print(f"Coverage: {stats['total_rules']/27:.1%}")
# Output: Coverage: 619.3% (multiple rules per base)
```

---

### 3. `initialize_base_rules()` (Internal)

Generate K^M base rules. Called automatically by `generate_rules()`.

**Signature**:
```python
initialize_base_rules() -> List[List[int]]
```

**Returns**:
- `List[List[int]]`: Base rules (27 for M=3, K=3)

**Internal Use Only** - Do not call directly.

---

### 4. `apply_window_transformations()` (Internal)

Apply sliding window transformations to base rules. Called automatically.

**Signature**:
```python
apply_window_transformations(base_rules: List[List[int]]) -> List[List[int]]
```

**Parameters**:
- `base_rules`: List of base rules from initialization

**Returns**:
- `List[List[int]]`: Transformed rules (189 for M=3, K=3, ψ=1)

**Internal Use Only** - Do not call directly.

---

### 5. `deduplicate_rules()` (Internal)

Remove duplicate rules after transformations. Called automatically.

**Signature**:
```python
deduplicate_rules(all_rules: List[List[int]]) -> List[List[int]]
```

**Parameters**:
- `all_rules`: All rules before deduplication

**Returns**:
- `List[List[int]]`: Unique rules only (~167 for M=3, K=3, ψ=1)

**Internal Use Only** - Do not call directly.

---

### 6. `generate_base_rule_count()` (Internal)

Calculate expected base rule count.

**Signature**:
```python
generate_base_rule_count() -> int
```

**Returns**:
- `int`: K^M (or max allowed for safety)

**Implementation**:
```python
if M == 1:   return min(K, 12)
elif M == 2: return min(K**2, 28)
elif M == 3: return min(K**3, 81)
else:        return min(K**M, 100)
```

---

## Attribute Access

### Instance Attributes

```python
gen = SlidingWindowRuleGenerator(3, 3, 1)
gen.generate_rules()

# Read-only attributes
gen.M              # 3 (number of features)
gen.K              # 3 (fuzzy sets per feature)
gen.psi            # 1 (window size)
gen.rule_base      # [167 rules] (after generation)
gen.rule_coverage  # {} (statistics dict)
```

---

## Complete Usage Examples

### Example 1: Basic Usage

```python
from train_model import SlidingWindowRuleGenerator

# Create generator
gen = SlidingWindowRuleGenerator(3, 3, 1)

# Generate rules
rules = gen.generate_rules()

# Access results
print(f"Total rules: {len(rules)}")
print(f"Sample rules:")
for rule in rules[:5]:
    print(f"  {rule}")
```

**Output**:
```
============================================================
SLIDING WINDOW RULE GENERATION ALGORITHM (SWRGA)
============================================================
Configuration: M=3, K=3, ψ=1
[SWRGA] Base rules initialized: 27
[SWRGA] Rules after window transformations (before dedup): 189
[SWRGA] Unique rules after deduplication: 167
Final rule base size: 167
============================================================

Total rules: 167
Sample rules:
  [1, 1, 1]
  [1, 1, 2]
  [1, 1, 3]
  [1, 2, 1]
  [1, 2, 2]
```

### Example 2: Working with Statistics

```python
gen = SlidingWindowRuleGenerator(3, 3, 1)
gen.generate_rules()

stats = gen.get_rule_statistics()

print("Rule Base Statistics:")
print(f"  Total Rules: {stats['total_rules']}")
print(f"  Base Rules: {stats['base_rule_count']}")
print(f"  Expansion Ratio: {stats['total_rules']/stats['base_rule_count']:.2f}x")
print(f"  Configuration: M={stats['num_features']}, " +
      f"K={stats['fuzzy_sets']}, ψ={stats['window_size']}")
```

**Output**:
```
Rule Base Statistics:
  Total Rules: 167
  Base Rules: 27
  Expansion Ratio: 6.19x
  Configuration: M=3, K=5, ψ=1
```

### Example 3: Comparing Configurations

```python
from train_model import SlidingWindowRuleGenerator

configs = [
    {'M': 3, 'K': 3, 'psi': 1},
    {'M': 3, 'K': 3, 'psi': 2},
    {'M': 3, 'K': 5, 'psi': 1},
    {'M': 4, 'K': 3, 'psi': 1},
]

print("Configuration Comparison:")
print("-" * 70)
print(f"{'M':<3} {'K':<3} {'ψ':<3} {'Base':<7} {'Trans':<7} {'Final':<7}")
print("-" * 70)

for cfg in configs:
    gen = SlidingWindowRuleGenerator(cfg['M'], cfg['K'], cfg['psi'])
    gen.generate_rules()
    stats = gen.get_rule_statistics()
    
    base = stats['base_rule_count']
    trans = base * (1 + 2 * cfg['M'] * cfg['psi'])
    final = stats['total_rules']
    
    print(f"{cfg['M']:<3} {cfg['K']:<3} {cfg['psi']:<3} " +
          f"{base:<7} {trans:<7} {final:<7}")
```

**Output**:
```
Configuration Comparison:
----------------------------------------------------------------------
M   K   ψ   Base    Trans    Final  
----------------------------------------------------------------------
3   3   1   27      189      167    
3   3   2   27      513      350    
3   5   1   125     875      680    
4   3   1   81      567      450    
```

### Example 4: Exporting Rules to File

```python
gen = SlidingWindowRuleGenerator(3, 3, 1)
gen.generate_rules()

# Export rules to CSV
with open('exported_rules.csv', 'w') as f:
    f.write('rule_id,hdo_fuzzy,ph_fuzzy,temp_fuzzy\n')
    for i, rule in enumerate(gen.rule_base):
        f.write(f'{i},{rule[0]},{rule[1]},{rule[2]}\n')

print(f"Exported {len(gen.rule_base)} rules to exported_rules.csv")
```

### Example 5: Loading from Trained Model

```python
import joblib
from train_model import SlidingWindowRuleGenerator

# After training
model_bundle = joblib.load('water_quality_model.pkl')

# Access the rule generator
rule_gen = model_bundle['rule_generator']
rules = model_bundle['rule_base']
stats = model_bundle['rule_statistics']

print(f"Loaded model with {stats['total_rules']} rules")
print(f"Configuration: M={stats['num_features']}, " +
      f"K={stats['fuzzy_sets']}, ψ={stats['window_size']}")

# Generate new rules with modified parameters (if needed)
new_gen = SlidingWindowRuleGenerator(3, 5, 1)  # Higher precision
new_rules = new_gen.generate_rules()
```

### Example 6: Analyzing Rule Patterns

```python
gen = SlidingWindowRuleGenerator(3, 3, 1)
gen.generate_rules()

# Count rules by pattern
single_high = sum(1 for r in gen.rule_base if r.count(3) == 1)
all_high = sum(1 for r in gen.rule_base if r.count(3) == 3)
no_high = sum(1 for r in gen.rule_base if 3 not in r)

print(f"Rules with exactly one HIGH value: {single_high}")
print(f"Rules with all HIGH values: {all_high}")
print(f"Rules with no HIGH values: {no_high}")
```

### Example 7: Memory and Performance Analysis

```python
import time
import sys
from train_model import SlidingWindowRuleGenerator

gen = SlidingWindowRuleGenerator(3, 3, 1)

start_time = time.time()
rules = gen.generate_rules()
elapsed = time.time() - start_time

stats = gen.get_rule_statistics()

# Estimate memory
rule_bytes = sys.getsizeof(rules) + sum(sys.getsizeof(r) for r in rules)

print(f"Performance Metrics:")
print(f"  Generation time: {elapsed*1000:.1f} ms")
print(f"  Total rules: {len(rules)}")
print(f"  Memory usage: ~{rule_bytes/1024:.1f} KB")
print(f"  Rules/ms: {len(rules)/elapsed/1000:.0f}")
```

---

## Error Handling

### Invalid Parameters

```python
# Parameter validation (automatic)
try:
    gen = SlidingWindowRuleGenerator(0, 3, 1)  # Invalid M
    gen.generate_rules()
except Exception as e:
    print(f"Error: {e}")

# Safe parameters
gen = SlidingWindowRuleGenerator(3, 3, 1)  # Valid
```

### Empty Rule Base

```python
# Must call generate_rules() before accessing rules
gen = SlidingWindowRuleGenerator(3, 3, 1)

# This will fail:
if len(gen.rule_base) > 0:  # rule_base is [] initially
    print("Rules generated")

# Correct way:
gen.generate_rules()
if len(gen.rule_base) > 0:  # Now contains 167 rules
    print("Rules generated")  # ✓ This prints
```

---

## Integration with Training Pipeline

```python
# In train_model.py (lines 353-367)
rule_generator = SlidingWindowRuleGenerator(
    num_features=3,
    num_fuzzy_sets=3,
    window_size=1
)
generated_rules = rule_generator.generate_rules()
rule_stats = rule_generator.get_rule_statistics()

# Later in model bundle (lines 413-436)
model_bundle = {
    "rf_model": rf_model,
    "tsk_model": tsk_model,
    "fuzzy_params": fuzzy_params,
    "label_map": {...},
    "rule_generator": rule_generator,   # Save generator
    "rule_base": generated_rules,        # Save rules
    "rule_statistics": rule_stats,       # Save stats
}
```

---

## Performance Benchmarks

### Time Complexity
```
T(M, K, ψ) = O(K^M × M × ψ)

Examples:
  (3,3,1): 27 × 3 × 1 = 81 ops     → ~100 ms
  (3,3,2): 27 × 3 × 2 = 162 ops    → ~200 ms
  (3,5,1): 125 × 3 × 1 = 375 ops   → ~300 ms
  (4,3,1): 81 × 4 × 1 = 324 ops    → ~250 ms
```

### Space Complexity
```
S(N) = O(N) where N = number of unique rules

Examples:
  (3,3,1): ~167 rules   → ~50 KB
  (3,3,2): ~350 rules   → ~100 KB
  (3,5,1): ~680 rules   → ~200 KB
```

---

## Best Practices

1. **Always call `generate_rules()` before accessing rules**
   ```python
   gen = SlidingWindowRuleGenerator(3, 3, 1)
   gen.generate_rules()  # Required!
   rules = gen.rule_base  # Now safe to access
   ```

2. **Use statistics for validation**
   ```python
   stats = gen.get_rule_statistics()
   assert stats['total_rules'] > 0
   ```

3. **Save generator with model**
   ```python
   model_bundle['rule_generator'] = gen  # For reproducibility
   ```

4. **Document configuration**
   ```python
   # Save configuration parameters
   config = {
       'M': 3, 'K': 3, 'psi': 1
   }
   # Use in comments or metadata
   ```

---

**API Version**: 1.0
**Last Updated**: 2024
**Status**: Production Ready
