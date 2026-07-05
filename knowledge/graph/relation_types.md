# Clinical Knowledge Graph — Relation Types Reference

## 1. Clinical Support/Weakening Relations

### supports
Indicates that a finding supports (makes more likely) a diagnostic direction.

**Usage:**
- `consolidation --supports--> infection_acute` (weight 4)
- `honeycombing --supports--> uip_fibrotic_disease` (weight 6)
- `reticulation --supports--> nsip` (weight 3)

**Weight Range:** 1-6
- 1-2: Weak support
- 3-4: Moderate support
- 5-6: Strong support

### weakens
Indicates that a finding makes a diagnostic direction less likely (but not impossible).

**Usage:**
- `no_traction_bronchiectasis --weakens--> uip_fibrotic_disease` (weight -3)
- `air_trapping --weakens--> consolidation` (weight -2)

**Weight Range:** -1 to -6
- -1 to -2: Weak weakening
- -3 to -4: Moderate weakening
- -5 to -6: Strong weakening

### excludes
Indicates that a finding definitively rules out a diagnostic direction.

**Usage:**
- `no_honeycombing --excludes--> advanced_uip` (weight -10)

**Weight Range:** -10 (absolute)
- Used for definitive contradictions only

---

## 2. Testing Relations

### tests
A question targets a specific characteristic node.

**Usage:**
- `q_consolidation --tests--> consolidation` (weight 1)
- `q_honeycombing --tests--> honeycombing` (weight 1)

**Weight Range:** 1 (fixed)
- Indicates the question exists and is testable
- No weight variation; relationship is binary

---

## 3. Logical Conflict Relations

### conflicts_with
Two nodes cannot both be true simultaneously (mutually exclusive).

**Usage:**
- `consolidation --conflicts_with--> no_consolidation` (weight -10)
- `bilateral --conflicts_with--> unilateral` (weight -10)

**Weight Range:** -10 (absolute)
- Always symmetric (bidirectional)
- Used to enforce logical consistency

---

## 4. Semantic Relations

### depends_on
A node requires another node to be meaningful or testable.

**Usage:**
- `air_bronchogram --depends_on--> consolidation` (weight 2)
  (Air bronchogram only appears in consolidation)
- `q_air_bronchogram --depends_on--> consolidation` (weight 3)
  (Question about air bronchogram only asked if consolidation known)

**Weight Range:** 1-5
- Indicates strength of dependency
- Higher = harder to test without prerequisite

### localizes
A distribution node specifies where a characteristic appears, refining its meaning.

**Usage:**
- `subpleural --localizes--> traction_bronchiectasis` (weight 3)
  (Subpleural distribution refines meaning of traction bronchiectasis)
- `lower_lobe --localizes--> honeycombing` (weight 4)
  (Lower lobe localization favors UIP pattern of honeycombing)

**Weight Range:** 1-4
- Higher = more diagnostic specificity

### suggests_next
After confirming one node, the system should prioritize testing this node next.

**Usage:**
- `consolidation --suggests_next--> q_air_bronchogram` (weight 3)
  (After consolidation confirmed, ask about air bronchogram)
- `reticulation --suggests_next--> q_traction_bronchiectasis` (weight 4)
  (Reticulation → ask about traction bronchiectasis)
- `traction_bronchiectasis --suggests_next--> q_honeycombing` (weight 4)
  (Traction → ask about honeycombing for UIP confirmation)

**Weight Range:** 2-5
- Higher weight = stronger recommendation to ask next
- Implements clinical diagnostic chains

### refines
A characteristic node specifies or narrows the interpretation of a pattern.

**Usage:**
- `honeycombing --refines--> uip_fibrotic_disease` (weight 5)
  (Honeycombing refines ground_glass toward UIP)
- `air_trapping --refines--> hypersensitivity_pneumonitis` (weight 4)

**Weight Range:** 1-4

### increases_priority
A node adds diagnostic urgency or clinical importance.

**Usage:**
- `fever --increases_priority--> infection_acute` (weight 3)
- `acute_presentation --increases_priority--> organizing_pneumonia` (weight 2)

**Weight Range:** 1-5
- Higher = greater urgency increase

### decreases_priority
A node reduces diagnostic urgency or likelihood.

**Usage:**
- `chronic_presentation --decreases_priority--> infection_acute` (weight -3)
- `elderly_age --decreases_priority--> organizing_pneumonia` (weight -1)

**Weight Range:** -1 to -5
- Lower = stronger priority reduction

---

## Weight Interpretation Table

| Weight | Meaning | Example |
|--------|---------|---------|
| 6 | Strong support | honeycombing→uip |
| 5 | Strong support | air_trapping→hp |
| 4 | Moderate-strong support | consolidation→infection |
| 3 | Moderate support | reticulation→nsip |
| 2 | Weak-moderate support | pleural_effusion→infection |
| 1 | Weak support / binary edge | tests relation |
| 0 | No relation | (not stored) |
| -1 to -2 | Weak weakening | no_consolidation→organizing_pneumonia |
| -3 to -4 | Moderate weakening | no_traction_bronchiectasis→uip |
| -5 to -6 | Strong weakening | air_trapping→uip |
| -10 | Absolute exclusion/conflict | conflicts_with, excludes |

---

## Symmetry Rules

**Symmetric relations** (if A→B then B→A):
- conflicts_with: `A↔B` (bidirectional)

**Asymmetric relations** (A→B does not imply B→A):
- supports: `consolidation→infection` does not imply `infection→consolidation`
- weakens: Only one direction
- depends_on: `air_bronchogram→consolidation` means air bronchogram depends on consolidation
- localizes: Characteristic localizes distribution (one direction)
- suggests_next: Diagnostic chain (one direction: earlier finding → next question)

---

## Usage in Clinical Graph Engine

### Score Calculation
```
direction_score(D) = sum(weight(n→D) for all n in known_nodes)
```

### Candidate Evaluation
```
node_value(N, known_nodes, direction_scores) = 
  sum(weight(N→D) * direction_score(D) for all D in active_directions) +
  bonus_for_high_discriminative_power(N, known_nodes)
```

### Conflict Check
```
if (N in known_nodes) or (conflict_node(N) in known_nodes):
  skip_node(N)
```
