# AYRA Evidence Theory Design

**Status:** Architectural Specification (Not Implemented)  
**Version:** 1.0  
**Date:** 2026-07-05  
**Authority:** Chief Architect  

---

## Core Principle

**An observation is not a diagnosis. An observation becomes evidence only in the context of a diagnostic direction.**

Clinical reasoning in AYRA is evidence-based, not probability-based. The system thinks in terms of:
- What observations support this direction?
- What observations contradict this direction?
- What observations would best discriminate between active directions?

---

## Conceptual Model

### Current Architecture (V2.2)

```
Observation → Morphologic Pattern → Radiologic Syndrome → Diagnostic Direction → Question
```

### Proposed Architecture (V3.0 - Future)

```
Observation
    ↓
Evidence Statement
    ↓
Morphologic Pattern
    ↓
Radiologic Syndrome
    ↓
Diagnostic Direction
    ↓
Required Evidence
    ↓
Evidence Gap
    ↓
Question
```

**Key Change:** Explicit Evidence layer between Observation and Pattern.

---

## Core Concepts

### 1. Observation

**Definition:** What the radiologist sees on imaging.

**Examples:**
- honeycombing (present or absent)
- consolidation (present or absent)
- ground_glass (present or absent)
- air_trapping (present or absent)

**Nature:** Objective, verifiable findings independent of diagnosis.

**In Graph:** Nodes of type `characteristic` or `morphologic_pattern`.

```json
{
  "id": "honeycombing",
  "type": "characteristic",
  "label_ru": "сотовая перестройка",
  "observation_type": "finding"
}
```

---

### 2. Evidence Statement

**Definition:** The relationship between an observation and a diagnostic direction.

An evidence statement captures:
- WHAT observation
- FOR WHICH diagnosis
- WHAT EFFECT (supports / weakens / excludes / neutral)
- WHAT STRENGTH (1-10)
- WHAT CLINICAL IMPLICATION

**Not a node in the graph (yet).** Rather, it's the semantic interpretation of an edge.

**Structure:**

```
observation → diagnostic_direction edge

Interpreted as:

Evidence Statement:
  observation: "honeycombing"
  direction: "uip_fibrotic_disease"
  if_present:
    effect: "strongly_supports"
    strength: 10
    clinical_implication: "Diagnostic hallmark of UIP. Makes UIP very likely."
  if_absent:
    effect: "weakens"
    strength: 7
    clinical_implication: "Absence lowers confidence in typical UIP. Suggests NSIP or fibrotic HP."
```

**Example: Honeycombing Evidence**

For UIP:
- **If present:** Strongly supports (strength 10)
  - Clinical: "Honeycombing is the diagnostic hallmark of UIP."
  
- **If absent:** Weakens (strength 7)
  - Clinical: "Absence doesn't exclude UIP but makes typical UIP less likely. Opens NSIP, fibrotic HP."

For OP:
- **If present:** Negative evidence (strength -8)
  - Clinical: "Honeycombing is against OP. OP does not produce honeycombing."
  
- **If absent:** Neutral (strength 1)
  - Clinical: "Absence is expected in OP. No additional information."

For Infection:
- **If present:** Very negative evidence (strength -10)
  - Clinical: "Honeycombing excludes acute viral infection. This is chronic fibrosis."
  
- **If absent:** Neutral (strength 1)
  - Clinical: "Expected in acute infection. No discriminative value."

**This is the fundamental insight:** The same observation (honeycombing) has DIFFERENT evidence significance depending on which diagnosis we're evaluating.

---

### 3. Required Evidence

**Definition:** Observations required to adequately evaluate a diagnostic direction.

Every diagnostic direction has a set of Required Evidence:

**UIP Fibrotic Disease:**
- Primary evidence (mandatory for confidence):
  - honeycombing
  - traction_bronchiectasis
  - subpleural_basal_distribution
  
- Secondary evidence (helpful but not mandatory):
  - reticulation
  - architectural_distortion
  - lower_lobe_predominance

**OP (Organizing Pneumonia):**
- Primary evidence:
  - consolidation
  - air_bronchogram
  - migration (consolidation moving over time)
  
- Secondary evidence:
  - peribronchovascular_distribution
  - upper_lobe_involvement

**HP (Hypersensitivity Pneumonitis):**
- Primary evidence:
  - air_trapping
  - centrilobular_nodules
  - mosaic_attenuation
  
- Secondary evidence:
  - ground_glass
  - small_airway_disease

**Infection (Acute):**
- Primary evidence:
  - consolidation
  - tree_in_bud
  - air_bronchogram
  
- Secondary evidence:
  - pleural_effusion
  - bronchial_wall_thickening

**Clinical Role:** "To diagnose UIP, we must see/rule out these findings."

---

### 4. Evidence Gap

**Definition:** A piece of Required Evidence that is currently unknown.

If UIP is an active diagnostic direction and we haven't yet asked about honeycombing, then:

```
Evidence Gap:
  direction: "uip_fibrotic_disease"
  required_evidence: "honeycombing"
  status: "UNKNOWN"
  clinical_impact_if_positive: +10 (would strongly support UIP)
  clinical_impact_if_negative: -7 (would weaken UIP)
  expected_discriminative_value: HIGH (helps distinguish UIP from NSIP/HP)
```

**Selection Logic:** Radiologist should be asked about evidence gaps in order of:
1. Clinical impact (strong positive or negative outcome)
2. Discriminative value (best distinguishes active directions)
3. Dependency (prerequisites first; dependent questions later)

---

### 5. Question

**Definition:** The radiologist prompt to resolve an Evidence Gap.

Each evidence gap corresponds to a question:

```
Evidence Gap (unknown honeycombing)
    ↓ [ask]
Question: "Видна ли сотовая перестройка?" (Is honeycombing present?)
    ↓ [answer: YES/NO]
Observation: honeycombing / no_honeycombing
    ↓ [becomes]
Evidence: honeycombing supports UIP (strength 10)
```

---

## Why Evidence Strength, Not Probability?

### The Problem with Probability

Probability models (Bayesian, logistic regression) require:
1. **Prior:** What's the base rate of UIP in a focal ground glass patient? (Unknown in radiology)
2. **Likelihood:** P(honeycombing | UIP)? (Varies by population)
3. **Combination:** Requires explicit independence assumptions

These are fragile in clinical practice:
- Base rates change by geography, referral pattern
- Independence assumptions break down (fibrosis findings co-occur)
- Radiologists don't naturally think in probabilities

### Why Evidence Strength Works

Evidence strength is fundamentally **clinical**, not statistical:

```
Strength 10: Diagnostic hallmark
           (honeycombing for UIP)

Strength 8:  Highly supportive
           (traction bronchiectasis for UIP)

Strength 5:  Moderately supportive
           (reticulation for ILD)

Strength 1:  Weak / minimal support
           (pleural effusion for infection)

Strength -5: Weakly contradictory
           (absence of consolidation weakens OP)

Strength -10: Diagnostic exclusion
            (honeycombing excludes acute infection)
```

**Advantage:** Clinicians assign these weights directly. No statistical modeling needed.

**Combination:** Sum edge weights from known observations to each direction. Direction with highest score is most likely given current evidence.

---

## Question Selection: Evidence-Based Algorithm

### Current Algorithm (V2.2)

1. Identify active diagnostic directions (scored > some threshold)
2. Find untested characteristics that discriminate between them
3. Select the one with highest value_score = clinical_weight × direction_uncertainty

### Proposed Algorithm (V3.0)

1. Identify active diagnostic directions
2. For each direction, compute Required Evidence coverage:
   ```
   coverage = (number of known primary evidence) / (total primary evidence for this direction)
   ```

3. For each Evidence Gap, compute Expected Clinical Impact:
   ```
   expected_impact = 
     P(positive_answer) × clinical_impact_if_positive +
     P(negative_answer) × clinical_impact_if_negative
   ```

4. Compute Discriminative Value:
   ```
   How much would knowing this evidence distinguish between active directions?
   Example: Honeycombing strongly supports UIP but excludes OP
   Discriminative value = |weight_to_direction_A - weight_to_direction_B|
   ```

5. **Select Next Question:** The evidence gap with highest:
   ```
   priority = expected_clinical_impact × discriminative_value × dependency_order
   ```

---

## Evidence Examples by Direction

### UIP Fibrotic Disease

**Required Primary Evidence:**
1. honeycombing (priority 10)
2. traction_bronchiectasis (priority 9)
3. subpleural_basal_distribution (priority 9)

**Honeycombing Evidence:**

**If Present:**
- Effect: STRONGLY SUPPORTS
- Strength: 10
- Clinical Implication: "Honeycombing is the diagnostic hallmark of UIP. This is a strong finding supporting typical UIP pattern."
- Impact on other directions: Excludes OP, excludes acute infection, weakens HP

**If Absent:**
- Effect: WEAKENS
- Strength: 7
- Clinical Implication: "Absence doesn't exclude UIP but makes typical UIP less likely. Consider NSIP, fibrotic HP, or early UIP."
- Impact on other directions: OP becomes slightly more possible, HP becomes possible

---

### OP (Organizing Pneumonia)

**Required Primary Evidence:**
1. consolidation (priority 8)
2. air_bronchogram (priority 7)
3. migration (priority 6 - if serial imaging)

**Consolidation Evidence:**

**If Present:**
- Effect: SUPPORTS
- Strength: 8
- Clinical Implication: "Consolidation is expected in OP. Look for air bronchogram and peribronchovascular distribution."
- Impact on other directions: Supports infection, supports ILD if not transient

**If Absent:**
- Effect: WEAKENS
- Strength: 6
- Clinical Implication: "OP typically includes consolidation. Absence makes OP less likely. Shift focus to HP, NSIP, or other ILD."
- Impact on other directions: Supports ILD without acute component

---

### HP (Hypersensitivity Pneumonitis)

**Required Primary Evidence:**
1. air_trapping (priority 9)
2. centrilobular_nodules (priority 8)
3. mosaic_attenuation (priority 8)

**Air Trapping Evidence:**

**If Present:**
- Effect: STRONGLY SUPPORTS
- Strength: 9
- Clinical Implication: "Air trapping is the hallmark of small airway disease and HP. This strongly suggests HP in the right clinical context."
- Impact on other directions: Weakens UIP, weakens OP, weakens infection

**If Absent:**
- Effect: WEAKENS
- Strength: 8
- Clinical Implication: "Absence of air trapping weakens HP diagnosis. Consider acute OP, ILD without small airway component, or infection."
- Impact on other directions: Supports UIP or NSIP, supports OP, supports infection

---

### Infection (Acute)

**Required Primary Evidence:**
1. consolidation (priority 8)
2. tree_in_bud (priority 9)
3. bronchial_wall_thickening (priority 6)

**Consolidation Evidence:**

**If Present:**
- Effect: SUPPORTS
- Strength: 8
- Clinical Implication: "Consolidation is consistent with infection (bacterial pneumonia). Look for air bronchogram, pleural effusion, and airway findings."
- Impact on other directions: Supports OP, weakens UIP

**If Absent:**
- Effect: WEAKENS
- Strength: 6
- Clinical Implication: "Consolidation is expected in bacterial pneumonia. Absence shifts thinking toward viral bronchiolitis, atypical infection, or non-infectious ILD."
- Impact on other directions: Supports ILD, weakens OP, supports HP

---

## Future JSON Representation

### Evidence Statement Node (Proposed V3.0)

```json
{
  "id": "ev_honeycombing_for_uip",
  "type": "evidence_statement",
  "observation": "honeycombing",
  "direction": "uip_fibrotic_disease",
  
  "if_present": {
    "effect": "strongly_supports",
    "strength": 10,
    "clinical_note": "Honeycombing is the diagnostic hallmark of UIP. This is a strong finding."
  },
  
  "if_absent": {
    "effect": "weakens",
    "strength": 7,
    "clinical_note": "Absence doesn't exclude UIP but makes typical UIP less likely."
  },
  
  "impact_on_other_directions": [
    { "direction": "organizing_pneumonia", "effect": "excludes", "strength": -10 },
    { "direction": "infection_acute", "effect": "excludes", "strength": -10 },
    { "direction": "hypersensitivity_pneumonitis", "effect": "weakens", "strength": -8 }
  ],
  
  "required_for": ["uip_fibrosis_confirmation"],
  "question_id": "q_honeycombing",
  "layer": 2.5,
  "audit_status": "validated"
}
```

### Required Evidence Node (Proposed V3.0)

```json
{
  "id": "req_ev_uip_honeycombing",
  "type": "required_evidence",
  "direction": "uip_fibrotic_disease",
  "evidence_target": "honeycombing",
  
  "priority": "primary",
  "clinical_priority_score": 10,
  
  "assessment_depth": {
    "must_know": true,
    "helps_discriminate": ["nsip", "fibrotic_hp"],
    "expected_impact_if_positive": 10,
    "expected_impact_if_negative": -7
  },
  
  "dependencies": [],
  "sequence_order": 1,
  
  "audit_status": "validated"
}
```

### Evidence Gap (Computed at Runtime)

```json
{
  "evidence_gap_id": "gap_honeycombing_uip",
  "direction": "uip_fibrotic_disease",
  "required_evidence": "honeycombing",
  "status": "UNKNOWN",
  
  "clinical_impact": {
    "if_positive": { "effect": "strongly_supports", "strength": 10 },
    "if_negative": { "effect": "weakens", "strength": 7 }
  },
  
  "discriminative_value": {
    "distinguishes_from": ["nsip", "fibrotic_hp"],
    "value_score": 8.5
  },
  
  "priority": 1,
  "associated_question": "q_honeycombing"
}
```

---

## Migration Plan

### Phase A: Current State (V2.2 - Deployed)

**Status:** Required Observation Layer implemented.

**Architecture:**
- Observation → Morphologic Pattern → Radiologic Syndrome → Diagnostic Direction
- Required Observation nodes link directions to prerequisite observations
- ClinicalGraphEngine chooses next question based on direction scores and node values

**Behavior:**
- Question selection balances: clinical weight + edge impact + direction uncertainty
- No explicit "evidence" terminology

**Files:**
- `knowledge/graph/clinical_knowledge_graph.json` (61 nodes, 80 edges)
- `ayra/core/clinical_graph_engine.py` (unchanged)

---

### Phase B: Add Evidence Statement Layer (Proposed V3.0)

**Timeline:** 1-2 weeks

**Changes:**
1. Add `evidence_statement` node type to clinical_knowledge_graph.json
2. Create 40-60 evidence statement nodes (one per observation-direction pair with strong relationship)
3. Add edges: observation → evidence_statement → direction
4. Annotate each with: if_present, if_absent, effect, strength, clinical_implication
5. Update schema.md to document evidence statements
6. Update README.md to describe evidence-based reasoning

**No Code Changes:** ClinicalGraphEngine reads graph as-is, edges work unchanged.

**Files Modified:**
- `knowledge/graph/clinical_knowledge_graph.json` (+40-60 nodes, +100-150 edges)
- `knowledge/graph/clinical_knowledge_graph.schema.md` (+50 lines)
- `knowledge/graph/README.md` (+20 lines)

**Tests:** Run self-tests to confirm graph structure, edges, and scoring.

---

### Phase C: ClinicalGraphEngine - Evidence Gap Selection (Proposed V3.1)

**Timeline:** 2-3 weeks

**Changes:**
1. Add `get_active_required_evidence()` method to ClinicalGraphEngine
   - Returns required evidence nodes for active directions
   - Filters out already-known evidence
   - Sorts by clinical_priority_score

2. Add `compute_evidence_gap_priority()` method
   - Takes unknown evidence node
   - Computes: expected_clinical_impact × discriminative_value
   - Returns priority score

3. Update `choose_next_question()` to prefer evidence gaps
   - Rank evidence gaps by priority
   - Fallback to current algorithm if no evidence gaps exist (legacy mode)
   - Return with field: `selection_basis: "evidence_gap" | "node_value"`

4. Add `explain_evidence_gap()` for transparency
   - Why is this evidence gap important for active directions?
   - What clinical impact would positive/negative answer have?

**No Graph Changes:** Evidence statements already in graph from Phase B.

**Files Modified:**
- `ayra/core/clinical_graph_engine.py` (+100-200 lines)
- `tests/unit/test_evidence_gaps.py` (new, 50-100 test cases)

**Backward Compatibility:** ConversationEngine and CLI unchanged. Question selection just changes priority algorithm.

**Tests:**
- Evidence gap ranking correct
- Discriminative value calculation correct
- Clinical impact assessment accurate
- Backward compatibility with legacy mode

---

### Phase D: RequiredObservation → RequiredEvidence Unification (Proposed V3.2)

**Timeline:** 3-4 weeks (after Phase C stability)

**Changes:**
1. Recognize that RequiredObservation (V2.2) and RequiredEvidence (V3.0) are the same concept
2. Migrate required_observation nodes to required_evidence nodes
3. Consolidate edges: requires_observation → requires_evidence
4. Update semantic model: Required Evidence captures direction-specific prerequisite

**Result:**
- Single, unified Required Evidence layer
- evidence_statement nodes provide interpretation
- required_evidence nodes mark what's essential per direction
- ClinicalGraphEngine treats both phases uniformly

**Backward Compatibility:** RequiredObservation nodes deprecated but still functional (aliased to RequiredEvidence).

---

## Implementation Not Included Here

The following are **architectural concepts** only. Code implementation is FUTURE WORK:

1. ❌ Changes to ClinicalGraphEngine
2. ❌ Changes to ConversationEngine
3. ❌ Changes to CLI
4. ❌ Changes to graph structure (Phase A/B/C/D not implemented)

**Current State (V2.2):** 
- Graph: Ready with Required Observation Layer
- Engine: Chooses questions by node value (current algorithm)
- CLI: Accepts findings, outputs next question

**What This Document Provides:**
- Conceptual framework (Observation → Evidence Statement → ... → Question)
- Clinical language for evidence-based reasoning
- Roadmap for future enhancements (Phases A-D)
- JSON schemas for future implementation

---

## Conclusion

AYRA's Evidence Theory transforms diagnostic reasoning from:
- "What question haven't we asked yet?" (checklist behavior)

to:
- "What evidence is required to evaluate each active diagnosis?" (goal-directed reasoning)
- "Which evidence gap would best discriminate between directions?" (maximum clinical impact)

This framework keeps AYRA aligned with how experienced radiologists think: evidence-first, not algorithm-first.

**Next Steps:**
1. Stakeholder review of this document
2. Phase B implementation (if approved)
3. Clinical validation testing
4. Phase C/D only after Phase B stabilizes

---

**Document Author:** Chief Architect  
**Status:** Ready for Review  
**Authority:** Architectural Specification
