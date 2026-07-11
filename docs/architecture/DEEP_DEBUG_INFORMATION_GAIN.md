# DEEP DEBUG: Information Gain Calculation — CASE 1 Consolidation

**Status:** ROOT CAUSE IDENTIFIED ✅  
**Date:** 2026-07-09  
**Focus:** Why information_gain returns 0.000 despite correct manual calculations

---

## Executive Summary

Information gain calculation is BROKEN due to logic mismatch:

1. **Discriminator Finding** (Line 273-340): Uses GRAPH structure
   - Finds nodes that support top_diagnosis in graph
   - Does NOT require nodes to be active
   - Correctly identifies: `bronchial_wall_thickening` supports OP

2. **Information Gain Calculation** (Line 342-402): Uses ONLY ACTIVE NODES
   - Checks `if node_id in top_hyp["supporting_nodes"]` 
   - supporting_nodes ONLY includes activated nodes
   - Returns 0.0 for discriminators not yet activated

**Result:** Discriminators selected from graph, but gain calculated as if they must be active

---

## CASE 1 Analysis: Consolidation Only

### Input State

```
Finding: "В нижней доле справа определяется консолидация."
Active Nodes: {consolidation, right_lung}
```

### Hypothesis Generation

```
Top:  organizing_pneumonia (OP) score=0.95
Comp: bacterial_pneumonia (CAP) score=0.85
Gap: 0.10 (urgency_factor=1.0)
```

### Graph Structure (From Loading)

```
organizing_pneumonia edges (from GRAPH):
  ← consolidation (supports, weight=0.70)
  ← ground_glass (supports, weight=0.70)
  ← peribronchovascular_distribution (supports, weight=0.85)
  ← bronchial_wall_thickening (supports, weight=0.75) ← DISCRIMINATOR

bacterial_pneumonia edges (from GRAPH):
  ← consolidation (supports, weight=0.65)
  ← air_bronchograms (supports, weight=0.80)
  ← peribronchovascular_distribution (supports, weight=0.75)
  ← cavitation (supports, weight=0.90)
  ← acute_presentation (supports, weight=0.70)
```

### Step 1: Find Discriminating Nodes (Line 273-340)

```python
top_support_nodes = {consolidation, ground_glass, 
                     peribronchovascular_distribution, 
                     bronchial_wall_thickening}

comp_support_nodes = {consolidation, air_bronchograms, 
                      peribronchovascular_distribution,
                      cavitation, acute_presentation}

discriminators = top_support_nodes - comp_support_nodes
              = {bronchial_wall_thickening, ground_glass}
              
missing = discriminators - known_nodes
        = {bronchial_wall_thickening, ground_glass}
```

**Result:** ✅ CORRECT — Both discriminators found from GRAPH

### Step 2: Calculate Information Gain (Line 342-402) — BUG HERE

```python
for each missing_discriminator:
    info_gain = _calculate_information_gain(node_id, top_hyp, comp_hyp, all_active)
```

#### For `bronchial_wall_thickening`:

**Input to _calculate_information_gain():**
```python
node_id = "bronchial_wall_thickening"
top_hyp = {
    "diagnosis_id": "organizing_pneumonia",
    "score": 0.95,
    "supporting_nodes": [consolidation, right_lung],  # ← ONLY ACTIVE NODES
    "opposing_nodes": []
}
comp_hyp = {
    "diagnosis_id": "bacterial_pneumonia",
    "score": 0.85,
    "supporting_nodes": [consolidation],  # ← ONLY ACTIVE NODES
    "opposing_nodes": []
}
```

**Calculation (Line 373-392):**

```python
top_supporting = set(top_hyp.get("supporting_nodes", []))
              = {consolidation, right_lung}

# Check if node_id in supporting_nodes
if node_id in top_supporting:  # bronchial_wall_thickening in {consolidation, right_lung}?
    top_effect = 0.25
else:
    top_effect = 0.0  # ← RETURNS 0.0 BECAUSE NODE NOT ACTIVE!

comp_supporting = set(comp_hyp.get("supporting_nodes", []))
                = {consolidation}

if node_id in comp_supporting:  # bronchial_wall_thickening in {consolidation}?
    comp_effect = -0.25
else:
    comp_effect = 0.0  # ← RETURNS 0.0

gap_change = top_effect - comp_effect
          = 0.0 - 0.0
          = 0.0

final_gain = gap_change * urgency_factor
          = 0.0 * 1.0
          = 0.0  # ← WRONG! Should be 0.25
```

**Result:** ❌ RETURNS 0.0 (WRONG)

---

## Root Cause

### The Mismatch

**Discriminator Finding Logic (Line 307-327):**
```python
# Uses GRAPH structure directly
top_edges = self.diagnosis_edges.get(top_id, [])
for edge in top_edges:
    if edge['relation'] == 'supports':
        top_support_nodes.add(edge['from'])  # Add from GRAPH

# Does not check if node is active
# Returns nodes like bronchial_wall_thickening even if not activated
```

**Information Gain Logic (Line 373-392):**
```python
# Uses ONLY ACTIVE NODES from hypothesis result
top_supporting = set(top_hyp.get("supporting_nodes", []))

# Checks if node in active supporting_nodes
if node_id in top_supporting:
    # Only true if node was activated during propagation
```

### Why This Happens

When hypotheses are generated, `supporting_nodes` field only includes nodes that were **actually activated** during:
1. Activation Mapper
2. Node Activator
3. Propagation Engine

But discriminators can come from graph edges that have never been activated.

### Example Timeline

```
[1] User says: "Consolidation in right lower"
    ↓
[2] Active: {consolidation, right_lung}
    ↓
[3] Hypotheses generated
    supporting_nodes = {consolidation, right_lung}  ← Only these
    ↓
[4] Find discriminators from GRAPH
    Finds: bronchial_wall_thickening (from OP edge in graph)
    ↓
[5] Calculate information_gain
    Checks: is bronchial_wall_thickening in {consolidation, right_lung}?
    Answer: NO → effect = 0.0 → gain = 0.0 ❌
```

---

## Why Manual Calculation Showed 0.25

The manual calculation I did ASSUMED:
- We know bronchial_wall_thickening supports OP from GRAPH
- We know bronchial_wall_thickening does NOT support CAP from GRAPH

So:
- effect_on_OP = +0.25 (from GRAPH knowledge)
- effect_on_CAP = 0.0 (from GRAPH knowledge)
- gain = 0.25

But the CODE doesn't do this — it checks `supporting_nodes` from hypothesis_result, which is incomplete.

---

## The Fix: Use Graph Information

**Current (Wrong):**
```python
# Line 373-392
top_supporting = set(top_hyp.get("supporting_nodes", []))
if node_id in top_supporting:
    top_effect = 0.25
else:
    top_effect = 0.0
```

**Proposed (Correct):**
```python
# Get effect from GRAPH, not from hypothesis supporting_nodes
top_id = top_hyp.get("diagnosis_id", "")
comp_id = competing_hyp.get("diagnosis_id", "")

# Check GRAPH edges to determine if node supports top
top_edges = self.diagnosis_edges.get(top_id, [])
comp_edges = self.diagnosis_edges.get(comp_id, [])

# Does this node have a SUPPORTS edge to top?
top_has_edge = any(e['from'] == node_id and e['relation'] == 'supports' 
                   for e in top_edges)
comp_has_edge = any(e['from'] == node_id and e['relation'] == 'supports' 
                    for e in comp_edges)

# Now calculate effect based on GRAPH, not active nodes
if top_has_edge:
    top_effect = 0.25  # Graph says it supports top
else:
    top_effect = -0.25 if any(e['from'] == node_id and e['relation'] == 'safety' for e in top_edges) else 0.0

if comp_has_edge:
    comp_effect = -0.25  # Would strengthen competitor
else:
    comp_effect = 0.25 if any(e['from'] == node_id and e['relation'] == 'safety' for e in comp_edges) else 0.0

gap_change = top_effect - comp_effect
```

---

## Why This Is The Minimal Fix

**Current code:**
- Finds discriminators from GRAPH ✓
- But calculates gain from ACTIVE NODES ✗
- **Result:** Mismatch

**Proposed fix:**
- Find discriminators from GRAPH ✓
- Calculate gain from GRAPH ✓
- **Result:** Consistency

**Size:** ~20 lines of code added to `_calculate_information_gain()` method

**Risk:** LOW
- Uses GRAPH data that's already loaded
- Doesn't change discriminator finding
- Doesn't change any other logic
- Pure internal calculation fix

---

## Expected Results After Fix

### CASE 1: Consolidation

**Before:**
```
bronchial_wall_thickening: info_gain = 0.000 ❌
ground_glass: info_gain = 0.000 ❌
```

**After:**
```
bronchial_wall_thickening: info_gain = 0.250 ✅ (supports OP, not CAP)
ground_glass: info_gain = 0.250 ✅ (supports OP, not CAP)
```

### CASE 2: Ground Glass

**Before:**
```
bilateral_distribution_symmetric: info_gain = 0.000 ❌
```

**After:**
```
bilateral_distribution_symmetric: info_gain = 0.250 ✅
  (Supports PE with weight 0.95, doesn't support NSIP)
```

### CASE 3: Consolidation + Air Bronchogram

**Before:**
```
bronchial_wall_thickening: info_gain = 0.000 ❌
```

**After:**
```
bronchial_wall_thickening: info_gain = 0.250 ✅
```

---

## Summary

**ROOT CAUSE:** `_calculate_information_gain()` uses `hypothesis_result["supporting_nodes"]` (only active nodes) instead of graph edges (all potential support).

**LOCATION:** `src/core/cognitive_core/question_selection_engine.py`, line 373-392

**FIX:** Add graph-based effect calculation that checks edge structure instead of active node set

**SIZE:** ~20 lines

**RISK:** LOW (internal calculation consistency fix)

**VALIDATION:** Re-run CASE 1, 2, 3 on minimal graph; verify information_gain > 0

