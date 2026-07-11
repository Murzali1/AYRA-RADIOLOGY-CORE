# Concept Scoring Validation Audit (Phase 3A)

**Date:** 2026-07-11  
**Phase:** 3A (Validation & Semantic Correctness)  
**Status:** 🔴 ROOT CAUSE IDENTIFIED

---

## Problem Statement

Demo Scenario:
```
TREE_IN_BUD_PATTERN = ACTIVE (0.93)
CENTRILOBULAR_NODULE_PATTERN = INACTIVE (not activated)
airway_centered_distribution = PRESENT (0.8)
bronchial_wall_thickening = PRESENT (0.6)
```

Expected Outcome:
```
AIRWAY_CENTERED_PROCESS = ACTIVE or at least PROBABLE
```

Actual Outcome:
```
AIRWAY_CENTERED_PROCESS = INSUFFICIENT_DATA (0.68 activation)
```

**Verdict:** ❌ INCORRECT — Active pattern should produce concept confidence, not insufficient data.

---

## Root Cause Analysis

### Current AIRWAY_CENTERED_PROCESS Definition

```python
required_evidence = (
    ConceptEvidenceRequirement(
        source_id="tree_in_bud",
        source_type="PATTERN",
        weight=0.6,
        minimum_activation=0.5,
        critical=True,
    ),
    ConceptEvidenceRequirement(
        source_id="centrilobular_nodules",
        source_type="PATTERN",
        weight=0.6,
        minimum_activation=0.5,
        critical=True,
    ),
)
```

### Current Scoring Formula

```
required_score = matched_weight / total_weight
               = 0.6 / (0.6 + 0.6)
               = 0.6 / 1.2
               = 0.5

required_ratio = 0.5
minimum_required_ratio = 0.80
```

### Current Status Determination

```python
status = INSUFFICIENT_DATA  # because:
  critical_missing = ["centrilobular_nodules"]
  required_ratio (0.5) < minimum_required_ratio (0.80)
```

### The Problem

The definition uses natural language "OR":

> "Centrilobular nodules with branching opacities OR small airway disease"

But the model treats it as "AND":

> Both TREE_IN_BUD AND CENTRILOBULAR required simultaneously

**This is wrong.** The medical semantics are:

```
AIRWAY_CENTERED_PROCESS exists if:
  (TREE_IN_BUD_PATTERN is active) OR
  (CENTRILOBULAR_NODULE_PATTERN is active)
```

With only TREE_IN_BUD active, the concept should activate because ONE of the required alternatives is met, not BOTH.

---

## Missing Abstraction: Evidence Groups

Current model: Flat list of evidence requirements

Needed model: Hierarchical groups with logic operators

```python
class EvidenceGroupMode(Enum):
    ALL = "all"      # ALL evidence required
    ANY = "any"      # At least ONE evidence required
    AT_LEAST = "at_least"  # At least N evidence required
```

### Why This Matters

Example 1: AIRWAY_CENTERED_PROCESS (ANY group)
```
Required (mode=ANY):
  - TREE_IN_BUD_PATTERN
  - CENTRILOBULAR_NODULE_PATTERN

If either is ACTIVE → requirement met
If both are ACTIVE → requirement met
If neither is ACTIVE → requirement unmet
```

Example 2: ACUTE_DIFFUSE_LUNG_INJURY (ALL group)
```
Required (mode=ALL):
  - bilateral_distribution
  - acute_temporal_context

Both must be present
```

Example 3: FIBROSING_INTERSTITIAL_PROCESS (hybrid)
```
Required (mode=ANY):
  Group A (UIP_PATTERN as single)
  Group B (ALL: reticulation, architectural_distortion)

Either Group A OR Group B must be satisfied
```

---

## Scoring Impact

### Current (Wrong) Calculation

```
matched = 1 (tree_in_bud)
total = 2 (tree_in_bud + centrilobular_nodules)
required_score = 1/2 = 0.5

required_ratio = 1/2 = 0.5
minimum_required_ratio = 0.80
0.5 < 0.80 → INSUFFICIENT_DATA
```

### Corrected Calculation (ANY Group)

```
Group mode = ANY
Matched groups = 1 (TREE_IN_BUD_PATTERN matched)
Total groups in mode = 2
Minimum for ANY = 1 (need at least 1)

1 matched >= 1 minimum → Group satisfied
required_ratio = 1.0 (group is satisfied)

Now with required_score from matched evidence:
  matched_score = 0.6 / 1.2 = 0.5 (from matched pattern)
  
activation = 0.55 × 0.5 + 0.30 × 0.x + 0.20 × 1.0
           = 0.275 + 0.3x + 0.2
           ≈ 0.55 + 0.3x

With supporting evidence (airway_centered_distribution 0.8):
  supporting_score ≈ 0.6
  
activation = 0.55 × 0.5 + 0.30 × 0.6 + 0.20 × 1.0
           = 0.275 + 0.18 + 0.2
           = 0.655

With 0.655 activation ≥ 0.55 (probable threshold) → PROBABLE
```

---

## PatternStatus Contribution Problem

Current model: All pattern activations used directly

Issue: Pattern status not considered

```
TREE_IN_BUD_PATTERN:
  status = ACTIVE
  activation = 0.93

Conceptual contribution:
  ACTIVE pattern (status) → full contribution weight
  0.93 × 1.0 = 0.93 contribution to required score
```

But current code just uses activation:
```python
activation = pattern_evals["tree_in_bud"].activation  # 0.93 raw
```

Without considering:
- ACTIVE (0.93) ≠ PROBABLE (0.7) ≠ PARTIAL (0.4)

**Proposal:** Introduce pattern_status_multipliers

```python
pattern_status_multipliers = {
    PatternStatus.ACTIVE: 1.0,
    PatternStatus.PROBABLE: 0.8,
    PatternStatus.PARTIAL: 0.4,
    PatternStatus.CONFLICTED: 0.0,
    PatternStatus.INSUFFICIENT_DATA: 0.0,
    PatternStatus.INACTIVE: 0.0,
}

effective_contribution = activation × multiplier
```

With this:
```
TREE_IN_BUD_PATTERN ACTIVE: 0.93 × 1.0 = 0.93
```

vs

```
TREE_IN_BUD_PATTERN PROBABLE: 0.93 × 0.8 = 0.744
```

---

## INSUFFICIENT_DATA Semantics Problem

Current logic:
```python
if critical_missing and required_ratio < minimum_required_ratio:
    return INSUFFICIENT_DATA
```

This triggers for:
- Missing evidence that user could provide but hasn't
- Insufficient evidence due to pattern selection logic

**Wrong usage:** INSUFFICIENT_DATA for "we're missing one of two options"

**Correct usage:** INSUFFICIENT_DATA for "we can't evaluate this because fundamental context is missing"

### Corrected Logic

```
INSUFFICIENT_DATA only if:
  - Critical required evidence is UNKNOWN (not found in any source)
  - AND concept cannot be evaluated without it
  - AND it's not just "one of several options is missing"

For ANY groups:
  - If ANY alternative is present → don't use INSUFFICIENT_DATA
  - Use PARTIAL if only supporting evidence
  - Use PROBABLE if one alternative + supporting evidence
  - Use ACTIVE if complete alternative or all evidence
```

---

## ABSENT vs UNKNOWN Normalization

Current:
```python
def _check_polarity_match(self, evidence_req, activation):
    if evidence_req.polarity == EvidencePolarity.PRESENT:
        return activation > 0.0
    elif evidence_req.polarity == EvidencePolarity.ABSENT:
        return activation < 0.1  # Treat < 0.1 as absent
    else:  # UNKNOWN
        return True
```

Problems:
1. ABSENT threshold (0.1) is hardcoded
2. UNKNOWN means "anything goes" — indistinguishable from unknown vs "not checked"

**Better model:**

```
PRESENT: evidence explicitly activated (activation > threshold)
ABSENT: evidence explicitly NOT present (activation < min_threshold, confirmed)
UNKNOWN: evidence not retrieved or status unclear
```

The key: ABSENT is explicit negation, not just "low activation"

Example:
```
no_pleural_effusion (feature not present)
  polarity = ABSENT
  activation = 0.0

If pleuraThing not in node_states at all:
  Treat as UNKNOWN, not ABSENT
```

---

## Required Ratio for Groups

### For ANY Group

```
If mode = ANY and minimum_matches = 1:
  required_ratio = 1.0  (fully satisfied if ANY option matches)
  
If 0 matches:
  required_ratio = 0.0  (not satisfied)
```

### For ALL Group

```
If mode = ALL:
  required_ratio = matched / total
  
If 2/2 matched:
  required_ratio = 1.0
  
If 1/2 matched:
  required_ratio = 0.5
```

### For AT_LEAST Group

```
If mode = AT_LEAST and minimum_matches = 2:
  required_ratio = min(matched / minimum_matches, 1.0)
  
If 2/3 matched (minimum=2):
  required_ratio = min(2/2, 1.0) = 1.0
  
If 1/3 matched (minimum=2):
  required_ratio = min(1/2, 0.5) = 0.5
```

---

## Activation & Confidence Distinction

Current: Treated as related but not clearly separated

Correct:
```
activation: strength of evidence currently supporting concept
  Range: [0, 1]
  Derived from: pattern activations + feature activations + context

confidence: reliability/completeness of available evidence
  Range: [0, 1]
  Derived from: how many of expected evidence sources are present
```

Example:

Scenario A:
```
TREE_IN_BUD_PATTERN: ACTIVE (0.93)
airway_centered_distribution: PRESENT (0.8)
bronchial_wall_thickening: ABSENT (not found)

activation = 0.7 (high, two features support it)
confidence = 0.67 (2 of 3 expected evidence sources present)
```

Scenario B:
```
TREE_IN_BUD_PATTERN: ACTIVE (0.93)
No other evidence checked

activation = 0.5 (only one source)
confidence = 0.33 (only 1 of 3 expected)
```

---

## Corrected Demo Calculation

Scenario:
```
TREE_IN_BUD_PATTERN = ACTIVE 0.93
airway_centered_distribution = PRESENT 0.8
bronchial_wall_thickening = PRESENT 0.6

CENTRILOBULAR_NODULE_PATTERN = INACTIVE 0
bronchial_wall_thickening = PRESENT 0.6 (already counted)
mucus_impaction = UNKNOWN
```

With Corrected Model:

```
Required Group (mode=ANY):
  Option 1: TREE_IN_BUD_PATTERN → ACTIVE (0.93) ✓
  Option 2: CENTRILOBULAR_NODULE_PATTERN → INACTIVE (0) ✗
  
  Group satisfied: YES (at least one option active)
  required_ratio = 1.0

Supporting Evidence:
  airway_centered_distribution = 0.8 ✓
  bronchial_wall_thickening = 0.6 ✓
  mucus_impaction = UNKNOWN ✗
  
  supporting_score = (0.7 + 0.5) / (0.7 + 0.5 + 0.4)
                   = 1.2 / 1.6
                   = 0.75

Required Score:
  0.93 (from TREE_IN_BUD ACTIVE)

Context Score:
  1.0 (no adverse context)

Activation:
  = 0.55 × 0.93 + 0.30 × 0.75 + 0.20 × 1.0
  = 0.512 + 0.225 + 0.20
  = 0.937

Status:
  0.937 >= 0.75 (minimum_active_score) → ACTIVE ✓
```

---

## Summary of Issues

| Issue | Current | Corrected | Impact |
|-------|---------|-----------|--------|
| OR semantics | Flat list | Evidence Groups | AIRWAY_CENTERED now ACTIVE not INSUFFICIENT |
| required_ratio | 0.5 (1/2) | 1.0 (ANY group met) | Groups satisfy naturally |
| PatternStatus | Not considered | Status multipliers | PROBABLE pattern != ACTIVE |
| INSUFFICIENT_DATA | Over-used | Only for truly unknown | Semantic precision |
| ABSENT vs UNKNOWN | Conflated | Explicit distinction | Negative evidence clear |

---

## Recommendations

1. ✅ Implement EvidenceGroup abstraction
2. ✅ Audit all 10 concept definitions for group modes
3. ✅ Add pattern_status_multipliers to config
4. ✅ Rewrite status determination with group logic
5. ✅ Add 10+ new tests for group behavior
6. ✅ Fix demo to show ACTIVE status
7. ✅ Verify GraphState immutability maintained

---

**Next:** Implement Phase 3A fixes and revalidate all scenarios.
