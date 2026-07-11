# Hypothesis Engine — Network Scoring Architecture

**Status:** SPECIFICATION (No Code Yet)  
**Scope:** Complete redesign of Hypothesis Engine from pattern-lookup to network-scoring  
**Principle:** Hypotheses emerge from competing signals in an activation network

---

## Problem with Current Approach

**Current (Wrong):**
```
IF uip_pattern in propagated_nodes:
    RETURN uip_hypothesis
ELIF fibrotic_ild_pattern in propagated_nodes:
    RETURN fibrotic_ild_hypothesis
ELSE:
    RETURN []
```

**Issues:**
- Hardcoded pattern → hypothesis mapping
- Doesn't scale (need new rule for each pattern)
- Ignores rich information from active_nodes
- Doesn't handle competing hypotheses naturally
- Treats pattern nodes as absolute truth

---

## Correct Approach: Network Scoring

**Principle:** Hypotheses are competing network nodes that receive signals from:
1. Propagated pattern nodes (strongest signals)
2. Active clinical finding nodes (supporting evidence)
3. Opposing nodes (negative signals)

**Process:**
```
active_nodes + propagated_nodes
  ↓
for each hypothesis in all_possible_hypotheses:
  calculate_network_score(hypothesis, active_nodes, propagated_nodes)
  ↓
generate_competing_hypotheses(scored_hypotheses, threshold)
```

---

## Core Concept: Hypothesis Support Graph

Each hypothesis has a **support signature** — a graph of which nodes strengthen or weaken it.

### Support Graph Structure

```python
hypothesis_support_signature = {
    "hypothesis_id": "uip_pattern_hypothesis",
    
    # Direct strong support (pattern nodes + key findings)
    "strong_support_nodes": [
        "uip_pattern",              # Pattern node (weight: 3.0)
        "fibrotic_ild_pattern",     # Related pattern (weight: 2.5)
        "reticulation",             # Core finding (weight: 2.0)
        "honeycombing",             # Core finding (weight: 2.0)
        "traction_bronchiectasis"   # Key diagnostic (weight: 2.5)
    ],
    
    # Weak supporting evidence
    "weak_support_nodes": [
        "subpleural_distribution",  # Location hint (weight: 1.0)
        "bilateral_lower_lobes",    # Distribution (weight: 1.0)
        "architectural_distortion"  # Secondary sign (weight: 1.5)
    ],
    
    # Nodes that actively argue against this hypothesis
    "opposing_nodes": [
        "cavitation",               # Argues for TB (weight: -2.0)
        "consolidation",            # Argues for CAP (weight: -1.5)
        "emphysema"                 # Argues for COPD (weight: -2.5)
    ],
    
    # Nodes that MUST NOT be present (stronger than opposing)
    "required_absent_nodes": [
        "bullae",                   # Strongly contradicts UIP
        "cavitation"                # Strongly suggests TB
    ],
    
    # Nodes that discriminate from competing hypotheses
    "discriminating_nodes": [
        "traction_bronchiectasis",  # UIP vs NSIP
        "architectural_distortion", # UIP vs fibrotic
        "subpleural_sparing"        # UIP vs NSIP
    ]
}
```

### Why This Structure

| Field | Purpose | Example |
|-------|---------|---------|
| **strong_support** | Core diagnostic nodes that define this hypothesis | uip_pattern + honeycombing |
| **weak_support** | Contextual evidence that refines diagnosis | subpleural location |
| **opposing_nodes** | Findings that argue for competing diagnoses | cavitation argues for TB |
| **required_absent** | Findings whose presence blocks this hypothesis | bullae blocks UIP |
| **discriminating** | Questions that would differentiate from competitors | traction_bronchiectasis: UIP vs NSIP |

---

## Network Scoring Algorithm

### Step 1: Calculate Base Score

For each hypothesis, sum signals from active nodes:

```
base_score = 0

for each node in active_nodes:
    if node in hypothesis.strong_support_nodes:
        base_score += weight_strong * node.activation
    
    elif node in hypothesis.weak_support_nodes:
        base_score += weight_weak * node.activation
    
    elif node in hypothesis.opposing_nodes:
        base_score -= weight_opposing * node.activation
    
    # required_absent_nodes block the hypothesis (handled in Step 2)

return base_score
```

**Weight constants:**
- `weight_strong = 2.0` (pattern nodes are strong evidence)
- `weight_weak = 0.5` (contextual evidence)
- `weight_opposing = 1.5` (evidence for other diagnoses)

### Step 2: Apply Penalties

Reduce score if required conditions are violated:

```
final_score = base_score

# Penalty 1: Required strong support missing
if uip_pattern NOT in active_nodes AND not in propagated_nodes:
    final_score *= 0.7  # 30% penalty for missing primary evidence

# Penalty 2: Required absent nodes present
if any(node in active_nodes for node in required_absent_nodes):
    final_score *= 0.2  # 80% penalty if contradiction present

# Penalty 3: Activation too weak
if final_score < 0.1:
    final_score = 0.0  # Hypothesis rejected if score too low

return final_score
```

### Step 3: Normalize and Generate Competing Hypotheses

```
# Find maximum score
max_score = max(all_hypothesis_scores)

# Normalize scores relative to max
normalized_scores = {
    hypothesis_id: score / max_score
    for hypothesis_id, score in all_hypothesis_scores.items()
}

# Filter competing hypotheses
competing_hypotheses = [
    hypothesis
    for hypothesis_id, score in normalized_scores.items()
    if score >= threshold  # e.g., threshold = 0.3
]

# Sort by score (descending)
competing_hypotheses.sort(by='score', reverse=True)

return competing_hypotheses
```

---

## Example: Network Scoring in Action

### Scenario 1: Clear UIP Diagnosis

**Active nodes:**
```
{
    reticulation: 1.0,
    honeycombing: 1.0,
    traction_bronchiectasis: 1.0,
    bilateral_lower_lobes: 1.0,
    subpleural_distribution: 1.0
}
```

**Propagated nodes:**
```
{
    fibrotic_ild_pattern: 0.9,
    uip_pattern: 0.85
}
```

**Scoring UIP hypothesis:**

```
base_score = 0

# Strong support signals
+ uip_pattern (2.0 × 0.85)           = +1.7
+ fibrotic_ild_pattern (2.0 × 0.9)   = +1.8
+ reticulation (2.0 × 1.0)           = +2.0
+ honeycombing (2.0 × 1.0)           = +2.0
+ traction_bronchiectasis (2.5 × 1.0)= +2.5

# Weak support signals
+ subpleural_distribution (1.0 × 1.0) = +1.0
+ bilateral_lower_lobes (1.0 × 1.0)   = +1.0

# No opposing nodes present
- (none)                               = 0.0

base_score = 1.7 + 1.8 + 2.0 + 2.0 + 2.5 + 1.0 + 1.0 = 12.0

# Penalties
- uip_pattern present? YES → no penalty
- required_absent present? NO → no penalty
- score < 0.1? NO → no penalty

final_score = 12.0
normalized_score = 12.0 / 12.0 = 1.0

Result: ✅ UIP hypothesis STRONG (score 1.0)
```

### Scenario 2: Competing Hypotheses

**Active nodes:**
```
{
    ground_glass: 1.0,
    reticulation: 1.0,
    bilateral_lower_lobes: 1.0
}
```

**Propagated nodes:**
```
{
    fibrotic_ild_pattern: 0.75,  # No uip_pattern (missing traction)
    nsip_pattern: 0.7
}
```

**Scoring UIP hypothesis:**

```
base_score =
+ fibrotic_ild_pattern (2.0 × 0.75)  = +1.5
+ reticulation (2.0 × 1.0)           = +2.0
+ bilateral_lower_lobes (1.0 × 1.0)  = +1.0
- (no opposing nodes)                 = 0.0
= 4.5

# Penalties:
- uip_pattern MISSING → penalty 0.7
- traction_bronchiectasis MISSING → implicit in missing uip_pattern
- required_absent present? NO

final_score = 4.5 × 0.7 = 3.15
```

**Scoring NSIP hypothesis:**

```
base_score =
+ nsip_pattern (2.0 × 0.7)           = +1.4
+ ground_glass (2.0 × 1.0)           = +2.0
+ reticulation (2.0 × 1.0)           = +2.0
+ bilateral_lower_lobes (1.0 × 1.0)  = +1.0
- (no opposing nodes)                 = 0.0
= 6.4

# Penalties:
- nsip_pattern present? YES → no penalty
- required_absent present? NO → no penalty
- honeycombing PRESENT? → but not in NSIP's opposing list yet
# Actually: if honeycombing NOT present, that's good for NSIP

final_score = 6.4
```

**Normalization:**

```
max_score = max(3.15, 6.4) = 6.4

uip_score_normalized = 3.15 / 6.4 = 0.49
nsip_score_normalized = 6.4 / 6.4 = 1.0

Threshold = 0.3

Result: ✅ NSIP hypothesis LEADING (1.0)
        ✅ UIP hypothesis COMPETING (0.49)
```

**Question Selection Implication:**

Question Selection Engine would now ask discriminating questions to:
- Confirm NSIP (ask about subpleural_sparing)
- Or rule out UIP (ask about traction_bronchiectasis)

---

## Integration with Question Selection Engine

### How Competing Hypotheses Drive Questions

```
Competing hypotheses: [NSIP (1.0), UIP (0.49)]

Discriminating nodes for NSIP:
- traction_bronchiectasis: UIP has it, NSIP doesn't
- subpleural_sparing: NSIP has it, UIP doesn't

Discriminating nodes for UIP:
- traction_bronchiectasis: UIP-specific

Question Selection Engine:
  for node in [traction_bronchiectasis, subpleural_sparing]:
    if node NOT in active:
      information_gain = max_discriminating_power
  
  → Highest information_gain = traction_bronchiectasis
  → "Есть ли тракционные бронхоэктазы?"
```

---

## Propagated Nodes as Signals (Not Rules)

### Key Principle: Propagation Enhances, Not Determines

```
WITHOUT propagated_nodes:

active_nodes: {reticulation, honeycombing, traction_bronchiectasis, ...}
UIP score: calculates from active_nodes alone
→ score = 3.5 (moderate confidence)

WITH propagated_nodes:

active_nodes: {...same...}
propagated_nodes: {uip_pattern (0.85)}
UIP score: receives signal from uip_pattern
→ score = 3.5 + (uip_pattern signal)
→ score = 6.2 (high confidence)
```

**Not:**
```
❌ WRONG: if uip_pattern present → return uip_hypothesis
✅ RIGHT: if uip_pattern present → boost uip_hypothesis score
```

---

## Handling Multiple Pattern Nodes

### Case: Multiple Patterns Activated

```
propagated_nodes: {
    fibrotic_ild_pattern (0.75),
    uip_pattern (0.85),
    pleural_pathology_pattern (0.75)
}
```

**Scoring:**

```
UIP hypothesis receives signals from:
- uip_pattern (strong)
- fibrotic_ild_pattern (strong)
- pleural_pathology_pattern (not in its support graph)
  → no direct signal, but...

pleural_pathology_hypothesis receives signals from:
- pleural_pathology_pattern (strong)
- May be secondary to UIP
```

**Result:**
```
UIP (0.92) — leading
pleural_pathology (0.65) — secondary (UIP with complication)
```

This naturally models "UIP with pleural involvement" without explicit rule.

---

## Why This Architecture Scales

| Aspect | Old (Lookup) | New (Network) |
|--------|--------------|---------------|
| **Adding new hypothesis** | Write new if/elif | Add support_signature entry |
| **Adding new finding type** | Modify rules | Nodes naturally activate |
| **Competing hypotheses** | Can't handle well | Natural from scoring |
| **Evidence weighting** | Hidden in code | Explicit in support graph |
| **Explaining a diagnosis** | "Because I have a rule" | "Because of these signals + their weights" |

---

## Key Constraints for Implementation

1. **No hardcoded pattern → hypothesis mapping**
   - Only data-driven support graphs
   - Patterns are signals, not keys

2. **Competing hypotheses must coexist**
   - Multiple hypotheses can be active
   - Scored relative to each other
   - Question Selection Engine uses competition to choose discriminators

3. **Propagated nodes strengthen but don't determine**
   - A finding with no propagated pattern can still generate hypothesis
   - A finding with pattern node gets boosted score
   - Active nodes alone could generate hypotheses (e.g., pure CAP without cap_pattern)

4. **Support graphs are data, not code**
   - Define in HYPOTHESIS_SUPPORT_SIGNATURES dict
   - Scoring algorithm is generic
   - Zero pattern-specific logic in Hypothesis Engine

---

## Implementation Checklist

### Phase 1: Knowledge Base
- [ ] Define HYPOTHESIS_SUPPORT_SIGNATURES for all 11 hypotheses
- [ ] Set weight constants (weight_strong, weight_weak, weight_opposing)
- [ ] Define threshold for "competing hypothesis" inclusion

### Phase 2: Scoring Algorithm
- [ ] Implement calculate_base_score(hypothesis, active_nodes, propagated_nodes)
- [ ] Implement apply_penalties(base_score, hypothesis, active_nodes)
- [ ] Implement normalize_and_filter(all_scores, threshold)

### Phase 3: Testing
- [ ] Test clear diagnosis (Scenario 1: UIP)
- [ ] Test competing hypotheses (Scenario 2: NSIP vs UIP)
- [ ] Test no propagated nodes (active_nodes only)
- [ ] Test opposing nodes (suppress wrong hypotheses)

---

## Philosophical Alignment

This architecture achieves:

✅ **Network-based**: Hypotheses emerge from signal patterns, not lookup tables  
✅ **Scalable**: New hypotheses need only data entry, not code modification  
✅ **Explainable**: Score components (strong/weak/opposing) map to clinical reasoning  
✅ **Competitive**: Multiple hypotheses naturally coexist and compete  
✅ **Integrated**: Works seamlessly with Question Selection Engine's information-gain scoring

---

## Summary

The Hypothesis Engine transforms from a pattern-lookup table into a **network scoring system** where:

1. Each hypothesis has a support signature (strong/weak/opposing nodes)
2. Score is calculated as sum of signals from active + propagated nodes
3. Competing hypotheses emerge from thresholded normalized scores
4. Propagated nodes boost scores but don't solely determine hypotheses
5. Question Selection Engine uses competing hypotheses to select discriminating questions

This embodies the Cognitive Core principle: **knowledge emerges from network dynamics, not external rules.**
